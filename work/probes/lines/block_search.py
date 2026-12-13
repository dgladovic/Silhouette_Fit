"""Block shift search, M15b version (2026-12-13). Local half-rib aliasing at the bottom / top: per block of 4 ribs x 20 mm
with many missed drawn lines, try shifts {drift-map suggestion, -0.25, +0.25, +0.5} rib (tapered at the block edges).
Judged FIRST on the front line gate: line count (rows within +-1) and line match (drawn line centres with a model line
<= 0.7 mm); a shift is kept only if neither drops (count -1, match -0.3 tolerance) and
    J = 2 * match + count_ok + front F1 + 0.3 * 3/4 F1   improves,
and the layout stays smooth (rib bend max <= 0.035, tooth width 0.7 .. 1.32 x M14). Pen rule 1.46 mm, smooth tooth, cubic field.
ICP_HOLD=1: everything is scored on the fitted blocks only (checkerboard 4 ribs x 20 mm), held-out blocks reported at the end.
usage: python block_search.py SRC DST [DRIFT_MAP.npz]"""
import os, sys, json, time, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.46').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD, line_count as LC, smoothfield as SF
HOLD = IF.HOLD


def stats(F):
    return SF.stats(IF.teeth(F, 0.0), IF.Z, IF.A0)


def gate_parts(Rr, part):
    """match (and F1) restricted to fitted / held-out blocks via the surface coordinate of the drawn line centres."""
    V, D, th = IF.views()['front']; K = RD.K; H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); sb = Rr['sbuf']
    hit = tot = 0
    for r in range(0, H, 3):
        if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
        cc = np.nonzero(D['mask'][r])[0]
        if len(cc) < 24: continue
        a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
        def cen(row):
            idx = np.nonzero(row)[0]
            if not len(idx): return np.zeros(0)
            br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
        d, m = lo + cen(D['dark'][r, lo:hi]), lo + cen(np.asarray(Rr['inner_img'])[r, lo:hi])
        if not len(d): continue
        s = sb[r * K, np.clip(np.round(d * K).astype(int), 0, sb.shape[1] - 1)].astype(float)
        h = IF.held(np.nan_to_num(s), np.full(len(d), zr[r])); sel = h if part == 'held' else ~h
        sel &= np.isfinite(s)
        if not sel.any(): continue
        ok = (np.min(np.abs(d[sel][:, None] - m[None, :]), 1) * V['mm_per_px'] <= 0.7) if len(m) else np.zeros(sel.sum(), bool)
        hit += ok.sum(); tot += sel.sum()
    return hit / max(tot, 1) * 100


def evaluate(F, GW, g, d34, with34=True):
    Rf, mf = IF.run_view('front', F, g, 0.0, GW); V, D, _ = IF.views()['front']
    match = gate_parts(Rf, 'fit') if HOLD else LC.match(Rf, D, V)['total']
    f1 = mf['f1']
    if HOLD:
        from flip_search import fit_f1
        f1 = fit_f1(Rf)
    m3 = IF.run_view('v34', F, g, d34, GW)[1]['f1'] if with34 else np.nan
    return dict(count=mf['count']['within1'], match=match, f1=f1, v34=m3, Rf=Rf, cseg=[s[3] for s in mf['count']['seg']])


def J(e): return 2 * e['match'] + e['count'] + e['f1'] + 0.3 * e['v34']


def bump(F, u0, z0, d):
    F = F.copy(); nu = len(IF.UK)
    for i in range(int(u0 / IF.DU) - 1, int((u0 + 4) / IF.DU) + 1):
        wu = 1.0 if u0 <= IF.UK[i % nu] < u0 + 4 else 0.5
        for j, z in enumerate(IF.ZK):
            wz = 1.0 if z0 <= z <= z0 + 20 else (0.5 if z0 - 10 <= z <= z0 + 30 else 0.0)
            F[i % nu, j] += d * wu * wz
    return F


CTX = {}


def job(args):
    F, u0, z0, d = args; c = CTX
    st = stats(F)
    if st['bend_max'] > 0.035 or st['width_min'] < 0.7 or st['width_max'] > 1.32: return u0, z0, d, None
    e = evaluate(F, c['GW'], c['g'], c['d34'], with34=False); e.pop('Rf'); return u0, z0, d, e


def init(GW, g, d34):
    CTX.update(GW=GW, g=g, d34=d34)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); SRC, DST = sys.argv[1], sys.argv[2]; MAP = sys.argv[3] if len(sys.argv) > 3 else None
    e0 = json.load(open(SRC)); F = np.array(e0['F']); GW = np.array(e0['GW']); g, d34 = e0['g'], e0['d34']
    sugg = None
    if MAP:
        dm = np.load(MAP); Q = dm['Md'] / dm['Mm']; sugg = np.where(np.isfinite(Q) & (dm['R'] >= 0.45), np.angle(Q) / (2 * np.pi), np.nan)
    base = evaluate(F, GW, g, d34); st = stats(F)
    print(f"start: COUNT ok {base['count']:.0f} %  MATCH {base['match']:.1f} %  front F1 {base['f1']:.1f}  3/4 {base['v34']:.1f}  bend max {st['bend_max']:.3f}  width {st['width_min']:.2f}..{st['width_max']:.2f}", flush=True)
    for rnd in range(int(os.environ.get('BS_ROUNDS', 2))):
        V, D, th = IF.views()['front']; Rf = base['Rf']; K = RD.K; dp = D['points']
        rr = np.clip((dp[:, 1] * K).astype(int), 0, Rf['sbuf'].shape[0] - 1); cc = np.clip((dp[:, 0] * K).astype(int), 0, Rf['sbuf'].shape[1] - 1)
        s = Rf['sbuf'][rr, cc].astype(float); z = V['z_of_row'](dp[:, 1].astype(int))
        dt = cv2.distanceTransform(1 - Rf['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
        miss = dt[dp[:, 1].astype(int), dp[:, 0].astype(int)] > 0.5; ok = np.isfinite(s)
        cands = []
        for u0 in range(0, IF.R, 4):
            for z0 in range(0, 180, 10):
                m = ok & (s >= u0) & (s < u0 + 4) & (z >= z0) & (z < z0 + 20)
                if HOLD: m &= ~IF.held(np.nan_to_num(s), z)
                if m.sum() > 150 and miss[m].mean() > 0.3:
                    ds = [-0.25, 0.25, 0.5]
                    if sugg is not None:
                        zb = slice(z0 // 10, min(z0 // 10 + 2, 19)); v = sugg[zb, :]
                        v = v[np.isfinite(v)]
                        if len(v): ds.append(float(np.round(np.angle(np.mean(np.exp(2j * np.pi * v))) / (2 * np.pi) * 8) / 8))
                    for d in sorted(set(ds)):
                        if abs(d) > 0.01: cands.append((u0, z0, d))
        print(f"round {rnd}: {len(cands)} candidate shifts", flush=True)
        with ProcessPoolExecutor(4, initializer=init, initargs=(GW, g, d34)) as ex:
            res = list(ex.map(job, [(bump(F, u0, z0, d), u0, z0, d) for u0, z0, d in cands]))
        bj = 2 * base['match'] + base['count'] + base['f1']
        gains = sorted([(2 * e['match'] + e['count'] + e['f1'] - bj, u0, z0, d) for u0, z0, d, e in res
                        if e is not None and e['count'] >= base['count'] - 1 and e['match'] >= base['match'] - 0.3], reverse=True)
        gains = [x for x in gains if x[0] > 0.1]; used = []
        for gain, u0, z0, d in gains:
            if any(abs(u0 - a) < 6 and abs(z0 - b) < 30 for a, b in used): continue
            Fn = bump(F, u0, z0, d); st = stats(Fn)
            if st['bend_max'] > 0.035 or st['width_min'] < 0.7 or st['width_max'] > 1.32: continue
            en = evaluate(Fn, GW, g, d34)
            if en['count'] >= base['count'] - 1 and en['match'] >= base['match'] - 0.3 and J(en) > J(base) and en['v34'] >= base['v34'] - 0.5:
                F, base = Fn, en; used.append((u0, z0))
                print(f"   u {u0:2d}-{u0+4:2d} z {z0:3d}-{z0+20:3d} shift {d:+.3f}: COUNT {en['count']:.0f}  MATCH {en['match']:.1f}  F1 {en['f1']:.1f}  3/4 {en['v34']:.1f}  ({time.time()-t0:.0f} s)", flush=True)
        if not used: break
    st = stats(F)
    print(f"END: COUNT ok {base['count']:.0f} %  MATCH {base['match']:.1f} %  front F1 {base['f1']:.1f}  3/4 {base['v34']:.1f}  bend max {st['bend_max']:.3f}  width {st['width_min']:.2f}..{st['width_max']:.2f}")
    print("count ok/seg: " + ' '.join(f"{v:.0f}" for v in base['cseg']))
    if HOLD:
        from flip_search import fit_f1
        print(f"HELD-OUT blocks: MATCH {gate_parts(base['Rf'], 'held'):.1f} %  F1 {fit_f1(base['Rf'], 'held'):.1f}   (fitted: MATCH {base['match']:.1f}  F1 {base['f1']:.1f})")
    out = dict(e0); out['F'] = F.tolist(); out['block_search'] = dict(src=SRC, map=MAP, hold=HOLD); json.dump(out, open(DST, 'w'))
    print(f"done in {time.time()-t0:.0f} s")
