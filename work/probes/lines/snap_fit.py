"""TRACE-AND-SNAP layout fit (2026-12-13, goal: line match -> 100 %). The drawn front lines are smooth curves (drawn_smooth.py),
so each one is taken as a whole: every traced drawn line (connected component, thin rows) is assigned to ONE model line
(valley k, side +/-) by majority vote of its points' nearest line, then every point of it pulls that rib edge onto itself.
Per-rib, per-5 mm cells (no averaging across ribs), centre update = mean of both edges, groove width update = difference.
Steps are kept if the line match improves and the line count does not fall by more than CNT_TOL.
usage: python snap_fit.py START.json OUT.json"""
import os, sys, json, time, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2',
                 ICP_FACING='0.6', ICP_DU='1', ICP_DZ='5', ICP_WMATCH='1').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD, line_count as LC
V, D, TH = IF.views()['front']; K = RD.K; DP = D['points']; PR, PC = DP[:, 1].astype(int), DP[:, 0].astype(int)
def track_lines(dark, max_jump=2.5, min_rows=15):
    """row-by-row multi-line tracker: runs of dark pixels per row (thin, <= 7 px) are linked to the track whose predicted
    position (last x + local slope) is nearest within max_jump px; returns a track id image (0 = none)."""
    H, W = dark.shape; TID = np.zeros((H, W), np.int32); tracks = {}; nxt = 1; active = []
    for r in range(H):
        idx = np.nonzero(dark[r])[0]
        if len(idx):
            br = np.nonzero(np.diff(idx) > 1)[0]; st_, en_ = np.r_[idx[0], idx[br + 1]], np.r_[idx[br], idx[-1]]
        else:
            st_, en_ = np.zeros(0, int), np.zeros(0, int)
        cen = 0.5 * (st_ + en_); thin = (en_ - st_) <= 7
        pred = [(t, tracks[t]['x'] + tracks[t]['dx']) for t in active]
        used = set(); new_active = []
        pairs = sorted(((abs(p - c), t, j) for t, p in pred for j, c in enumerate(cen) if thin[j] and abs(p - c) <= max_jump))
        taken = set()
        for d, t, j in pairs:
            if t in used or j in taken: continue
            used.add(t); taken.add(j); tr = tracks[t]
            tr['dx'] = 0.7 * tr['dx'] + 0.3 * (cen[j] - tr['x']); tr['x'] = cen[j]; tr['rows'] += 1
            TID[r, st_[j]:en_[j] + 1] = t; new_active.append(t)
        for j in range(len(cen)):
            if j in taken or not thin[j]: continue
            tracks[nxt] = dict(x=cen[j], dx=0.0, rows=1); TID[r, st_[j]:en_[j] + 1] = nxt; new_active.append(nxt); nxt += 1
        active = new_active
    short = [t for t, tr in tracks.items() if tr['rows'] < min_rows]
    if short: TID[np.isin(TID, short)] = 0
    return TID


TID = track_lines(D['dark'].astype(bool))
COMP = TID[PR, PC]                                                             # traced line id of every drawn point (0 = none)
ZP = V['z_of_row'](PR)
import smoothfield as SF
SREG = tuple(float(x) for x in os.environ['SNAP_REG'].split(',')) if os.environ.get('SNAP_REG') else None   # 'lz,lu,smax'
CNT_TOL = float(os.environ.get('SNAP_CNT_TOL', 2.0)); ITS = int(os.environ.get('SNAP_IT', 12)); MAXR = float(os.environ.get('SNAP_MAXR', 0.45))


def assign(Rr, GW):
    """per drawn point: residual (ribs) to the model line its whole traced line is assigned to, and which side (+1 / -1)."""
    rr = np.clip(PR * K, 0, Rr['sbuf'].shape[0] - 1); cc = np.clip(PC * K, 0, Rr['sbuf'].shape[1] - 1)
    s = Rr['sbuf'][rr, cc].astype(float); ok = np.isfinite(s) & np.isfinite(ZP)
    gl = np.clip(IF.field_at(GW, np.nan_to_num(s), np.nan_to_num(ZP)), *IF.GWLIM)
    v = np.round(s); cand = np.stack([v - gl / 2, v + gl / 2, v - 1 + gl / 2, v + 1 - gl / 2], 1)     # nearby lines (valley +- g/2)
    side = np.array([-1, 1, 1, -1]); valley = np.stack([v, v, v - 1, v + 1], 1)
    d = np.abs(cand - s[:, None]); j = np.argmin(d, 1); idx = np.arange(len(s))
    line_id = (valley[idx, j].astype(int) % IF.R) * 2 + (side[j] > 0)
    # majority line per traced component
    best = {}
    for comp in np.unique(COMP[ok & (COMP > 0)]):
        m = ok & (COMP == comp)
        ids, cnt = np.unique(line_id[m], return_counts=True)
        best[comp] = ids[np.argmax(cnt)] if cnt.max() >= 0.5 * m.sum() else -1
    tgt = np.array([best.get(c, -1) for c in COMP]); use = ok & (tgt >= 0)
    vk = (tgt // 2).astype(float); sd = np.where(tgt % 2 == 1, 1.0, -1.0)
    vk = vk + np.round((s - vk) / IF.R) * IF.R                                   # unwrap next to s
    target_line = vk + sd * gl / 2
    res = np.where(use, s - target_line, np.nan); use &= np.abs(res) < MAXR
    return s[use], ZP[use], res[use], sd[use] > 0


def updates(s, z, res, plus):
    Mc, Wc = IF.cells(s, z, res)                                               # centre: both edges move the valley
    Mp, Wp = IF.cells(s[plus], z[plus], res[plus]); Mm, Wm = IF.cells(s[~plus], z[~plus], res[~plus])
    Wb = np.minimum(Wp, Wm); Mg = np.where(Wb > 0, Mp - Mm, 0.0)
    Sc, Wcs = IF.smooth(Mc, Wc, 0.3); Sg, Wgs = IF.smooth(Mg, Wb, 0.3)
    return Sc, Sg


if __name__ == '__main__':
    t0 = time.time(); e = json.load(open(sys.argv[1])); g, d34 = e['g'], e['d34']
    UKe, ZKe = np.array(e['UK']), np.array(e['ZK'])
    import smoothfield as SF                                                   # resample the start fields onto 1 rib x 5 mm knots
    Fe = SF.fine(np.array(e['F']), UKe, ZKe, IF.R); Ge = SF.fine(np.array(e['GW']), UKe, ZKe, IF.R)
    F = np.array([[SF.at(Fe, u, z, IF.R) for z in IF.ZK] for u in IF.UK]); GW = np.array([[SF.at(Ge, u, z, IF.R) for z in IF.ZK] for u in IF.UK])
    Rf, mf = IF.run_view('front', F, g, 0.0, GW)
    best = (mf['match']['total'], mf['count']['within1'])
    print(f"start: MATCH {best[0]:.1f} %  COUNT ok {best[1]:.0f} %  front F1 {mf['f1']:.1f}", flush=True)
    lam = 1.0
    for it in range(ITS):
        s, z, res, plus = assign(Rf, GW); Sc, Sg = updates(s, z, res, plus)
        Fn = F + lam * Sc; GWn = np.clip(GW + lam * Sg, *IF.GWLIM)
        if SREG:                                             # smoothness: z-bend penalty + tooth-width limit (per rib), groove width smooth
            Fn = SF.regularize(Fn, SREG[0], SREG[1], SREG[2], du=IF.DU); GWn = np.clip(SF.regularize(GWn, SREG[0], SREG[1], None, du=IF.DU), *IF.GWLIM)
        Rn, mn = IF.run_view('front', Fn, g, 0.0, GWn)
        ok = mn['match']['total'] > best[0] and mn['count']['within1'] >= best[1] - CNT_TOL
        print(f" it {it:2d} lam {lam:.2f}: MATCH {mn['match']['total']:.1f} %  COUNT ok {mn['count']['within1']:.0f} %  front F1 {mn['f1']:.1f}  "
              f"points used {len(s)}  |upd| {np.abs(Sc).mean():.3f}  {'kept' if ok else 'rejected'}  ({time.time()-t0:.0f} s)", flush=True)
        if ok: F, GW, Rf, mf = Fn, GWn, Rn, mn; best = (mn['match']['total'], mn['count']['within1'])
        else:
            lam *= 0.5
            if lam < 0.1: break
    m3 = IF.run_view('v34', F, g, d34, GW)[1]
    print(f"END: MATCH {mf['match']['total']:.1f} %  COUNT ok {mf['count']['within1']:.0f} %  front F1 {mf['f1']:.1f}  3/4 F1 {m3['f1']:.1f}")
    print("match %/seg: " + ' '.join(f"{v:.0f}" for v in mf['match']['seg']))
    print("count ok/seg: " + ' '.join(f"{s_[3]:.0f}" for s_ in mf['count']['seg']))
    st = SF.stats(IF.teeth(F, 0.0), IF.Z, IF.A0)
    print(f"smoothness: rib bend p99/max {st['bend_p99']:.3f}/{st['bend_max']:.3f}  tooth width {st['width_min']:.2f}..{st['width_max']:.2f}  apex max {st['apex_max']:.2f}")
    json.dump(dict(stats=st, UK=list(map(float, IF.UK)), ZK=list(map(float, IF.ZK)), F=F.tolist(), GW=GW.tolist(), g=g, d34=d34, interp='cubic',
                   match=mf['match'], count=mf['count'], front_f1=mf['f1'], v34_f1=m3['f1']), open(sys.argv[2], 'w'))
