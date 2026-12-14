"""TRACE-AND-SNAP layout fit (2026-12-13, goal: line match -> 100 %). The drawn front lines are smooth curves (drawn_smooth.py),
so each one is taken as a whole: every traced drawn line (connected component, thin rows) is assigned to ONE model line
(valley k, side +/-) by majority vote of its points' nearest line, then every point of it pulls that rib edge onto itself.
Per-rib, per-5 mm cells (no averaging across ribs), centre update = mean of both edges, groove width update = difference.
Steps are kept if the line match improves and the line count does not fall by more than CNT_TOL.
usage: python snap_fit.py START.json OUT.json"""
import os, sys, json, time, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='', ICP_DRAWN='ridge',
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
# AXIS RULE (axis_check.py): drawn points within AX_BAND mm of the axis count AX_W times; score = match + AX_S * axis hit (<= 0.5 mm)
AX_W = int(os.environ.get('SNAP_AXW', 1)); AX_S = float(os.environ.get('SNAP_AXS', 0.0)); AX_BAND = float(os.environ.get('AXIS_BAND', 3.0))
_mid = np.array([0.5 * (np.nonzero(D['mask'][r])[0].min() + np.nonzero(D['mask'][r])[0].max()) if D['mask'][r].any() else np.nan for r in range(D['mask'].shape[0])])
AXP = np.abs(PC - _mid[PR]) * V['mm_per_px'] <= AX_BAND                       # drawn points in the axis band
# OPTION 1 (user 2026-12-14): smoothness relaxed only towards the bottom / top: SNAP_END='z_lo,z_hi,wfac,smaxfac'
END = tuple(float(x) for x in os.environ['SNAP_END'].split(',')) if os.environ.get('SNAP_END') else None
BANDS = [tuple(float(x) for x in b.split(',')) for b in os.environ.get('SNAP_BANDS', '').split(';') if b]
CNT_TOL = float(os.environ.get('SNAP_CNT_TOL', 2.0)); ITS = int(os.environ.get('SNAP_IT', 12)); MAXR = float(os.environ.get('SNAP_MAXR', 0.45))


MERGE = os.environ.get('SNAP_MERGE', '0') == '1'      # step 1: a drawn line on the valley CENTRE = both groove edges merged


def assign(Rr, GW):
    """per drawn point: residual (ribs) to the model line its whole traced line is assigned to, its kind (-1 / +1 groove edge,
    0 = merged valley, only with SNAP_MERGE) and, for kind 0, the groove-width residual that closes the groove below the pen width."""
    rr = np.clip(PR * K, 0, Rr['sbuf'].shape[0] - 1); cc = np.clip(PC * K, 0, Rr['sbuf'].shape[1] - 1)
    sb = Rr['sbuf']; s = sb[rr, cc].astype(float); ok = np.isfinite(s) & np.isfinite(ZP)
    gl = np.clip(IF.field_at(GW, np.nan_to_num(s), np.nan_to_num(ZP)), *IF.GWLIM)
    v = np.round(s); cand = [v - gl / 2, v + gl / 2, v - 1 + gl / 2, v + 1 - gl / 2]; side = [-1, 1, 1, -1]; valley = [v, v, v - 1, v + 1]
    if MERGE: cand += [v]; side += [0]; valley += [v]
    cand = np.stack(cand, 1); side = np.array(side); valley = np.stack(valley, 1)
    d = np.abs(cand - s[:, None]); j = np.argmin(d, 1); idx = np.arange(len(s))
    line_id = (valley[idx, j].astype(int) % IF.R) * 3 + (side[j] + 1)          # 0 = -edge, 1 = merged, 2 = +edge
    best = {}                                                                  # majority line per traced component
    for comp in np.unique(COMP[ok & (COMP > 0)]):
        m = ok & (COMP == comp)
        ids, cnt = np.unique(line_id[m], return_counts=True)
        best[comp] = ids[np.argmax(cnt)] if cnt.max() >= 0.5 * m.sum() else -1
    tgt = np.array([best.get(c, -1) for c in COMP]); use = ok & (tgt >= 0)
    vk = (tgt // 3).astype(float); sd = (tgt % 3 - 1).astype(float)
    vk = vk + np.round((s - vk) / IF.R) * IF.R                                   # unwrap next to s
    res = np.where(use, s - (vk + sd * gl / 2), np.nan); use &= np.abs(res) < MAXR
    # merged: groove width target = 0.7 x the width at which the pen merges the pair (image scale at this point)
    dsdx = np.abs(sb[rr, np.clip(cc + K, 0, sb.shape[1] - 1)] - sb[rr, np.clip(cc - K, 0, sb.shape[1] - 1)]) / 2.0
    gl_t = np.clip(0.7 * IF.PEN_MM / V['mm_per_px'] * np.where(np.abs(dsdx) > 2, np.nan, dsdx), *IF.GWLIM)
    wres = np.where(sd == 0, np.minimum(np.nan_to_num(gl_t - gl, nan=0.0), 0.0), 0.0)   # only ever closes
    rep = np.where(AXP[use], AX_W, 1)                                          # axis points repeated (weight)
    R_ = lambda a: np.repeat(a[use], rep)
    return R_(s), R_(ZP), R_(res), R_(sd), R_(wres)


CLOSE = float(os.environ.get('SNAP_CLOSE', 0))        # weight of 'extra model line -> close its groove' (count fix)
CS = float(os.environ.get('SNAP_CS', 0))              # score += CS * line count within1


def close_extras(Rr, GW):
    """model line pixels (central 70 %) with no drawn line within 0.6 mm: width residual that closes their groove below the
    pen-merge width (the pair then draws as one line)."""
    import cv2
    M = np.asarray(Rr['inner_img'], np.uint8); H, W = M.shape; mpp = V['mm_per_px']
    dtd = cv2.distanceTransform(1 - np.asarray(D['dark'], np.uint8), cv2.DIST_L2, 5) * mpp
    rows, cols = np.nonzero(M & D['mask']); keep = np.zeros(len(rows), bool)
    lo = np.full(H, 1e9); hi = np.full(H, -1e9)
    for r in np.unique(rows):
        c = np.nonzero(D['mask'][r])[0]; a, b = c.min() + LC.MARGIN, c.max() - LC.MARGIN; mid, hw = 0.5 * (a + b), 0.5 * (b - a)
        lo[r], hi[r] = mid - LC.CENTRAL * hw, mid + LC.CENTRAL * hw
    Md = cv2.dilate(M, np.ones((1, 3), np.uint8)) > 0; extra = np.zeros(H, bool)          # rows where the model has >= 2 lines too many
    for r in np.unique(rows):
        a_, b_ = int(lo[r]), int(hi[r]); extra[r] = LC.runs(Md[r, a_:b_ + 1]) - LC.runs(np.asarray(D['dark'])[r, a_:b_ + 1]) >= 2
    keep = (cols >= lo[rows]) & (cols <= hi[rows]) & (dtd[rows, cols] > 0.6) & extra[rows]
    r, c = rows[keep], cols[keep]; sb = Rr['sbuf']; rr, cc = np.clip(r * K, 0, sb.shape[0] - 1), np.clip(c * K, 0, sb.shape[1] - 1)
    s_ = sb[rr, cc].astype(float); z_ = V['z_of_row'](r); ok = np.isfinite(s_) & np.isfinite(z_)
    s_, z_, rr, cc = s_[ok], z_[ok], rr[ok], cc[ok]
    gl = np.clip(IF.field_at(GW, s_, z_), *IF.GWLIM)
    dsdx = np.abs(sb[rr, np.clip(cc + K, 0, sb.shape[1] - 1)] - sb[rr, np.clip(cc - K, 0, sb.shape[1] - 1)]) / 2.0
    gl_t = np.clip(0.7 * IF.PEN_MM / V['mm_per_px'] * np.where(dsdx > 2, np.nan, dsdx), *IF.GWLIM)
    w = np.minimum(np.nan_to_num(gl_t - gl, nan=0.0), 0.0); m = w < 0
    return s_[m], z_[m], w[m]


def updates(s, z, res, kind, wres):
    f = np.isfinite(res); Mc, Wc = IF.cells(s[f], z[f], res[f])                # centre: every assigned line moves the valley
    pl, mi, me = kind > 0, kind < 0, kind == 0
    Mp, Wp = IF.cells(s[pl], z[pl], res[pl]); Mm, Wm = IF.cells(s[mi], z[mi], res[mi])
    Wb = np.minimum(Wp, Wm); Mg = np.where(Wb > 0, Mp - Mm, 0.0)
    if me.any():                                                               # merged valleys: close the groove
        M0, W0 = IF.cells(s[me], z[me], wres[me]); Mg = (Wb * Mg + W0 * M0) / np.maximum(Wb + W0, 1e-9); Wb = Wb + W0
    Sc, Wcs = IF.smooth(Mc, Wc, 0.3); Sg, Wgs = IF.smooth(Mg, Wb, 0.3)
    return Sc, Sg


def axis_hit(Rr):
    import axis_check as AC
    dm, _ = AC.axis_pairs(Rr, D, V); return dict(total=float(np.mean(dm[:, 1] <= 0.5) * 100),
        seg=[float(np.mean(dm[(dm[:, 0] // 10) == k, 1] <= 0.5) * 100) if np.any((dm[:, 0] // 10) == k) else float('nan') for k in range(19)])


score = lambda m: m['match']['total'] + AX_S * m['axis']['total'] + CS * m['count']['within1']


if __name__ == '__main__':
    t0 = time.time(); e = json.load(open(sys.argv[1])); g, d34 = e['g'], e['d34']
    UKe, ZKe = np.array(e['UK']), np.array(e['ZK'])
    import smoothfield as SF                                                   # resample the start fields onto 1 rib x 5 mm knots
    Fe = SF.fine(np.array(e['F']), UKe, ZKe, IF.R); Ge = SF.fine(np.array(e['GW']), UKe, ZKe, IF.R)
    F = np.array([[SF.at(Fe, u, z, IF.R) for z in IF.ZK] for u in IF.UK]); GW = np.array([[SF.at(Ge, u, z, IF.R) for z in IF.ZK] for u in IF.UK])
    Rf, mf = IF.run_view('front', F, g, 0.0, GW); mf['axis'] = axis_hit(Rf)
    best = (mf['match']['total'], mf['count']['within1'])
    print(f"start: MATCH {best[0]:.1f} %  COUNT ok {best[1]:.0f} %  AXIS {mf['axis']['total']:.1f} %  front F1 {mf['f1']:.1f}", flush=True)
    lam = 1.0
    for it in range(ITS):
        s, z, res, kind, wres = assign(Rf, GW)
        if CLOSE > 0:                                        # extra model lines: treat like merged valleys (width only)
            sx, zx, wx = close_extras(Rf, GW); n = int(CLOSE)
            s = np.r_[s, np.repeat(sx, n)]; z = np.r_[z, np.repeat(zx, n)]; res = np.r_[res, np.full(len(sx) * n, np.nan)]
            kind = np.r_[kind, np.full(len(sx) * n, 0.0)]; wres = np.r_[wres, np.repeat(wx, n)]
        Sc, Sg = updates(s, z, res, kind, wres)
        Fn = F + lam * Sc; GWn = np.clip(GW + lam * Sg, *IF.GWLIM)
        if SREG:                                             # smoothness: z-bend penalty + tooth-width limit (per rib), groove width smooth
            Wr, sm = None, SREG[2]
            if END:                                          # relaxed ends: data weight wfac x and tooth-width limit smaxfac x at z 0 / 190
                ramp = np.clip(np.maximum((END[0] - IF.ZK) / max(END[0], 1e-9), (IF.ZK - END[1]) / max(190 - END[1], 1e-9)), 0, 1)
                Wr = np.broadcast_to(1 + (END[2] - 1) * ramp, Fn.shape).copy(); sm = SREG[2] * (1 + (END[3] - 1) * ramp)
            for bd in BANDS:                                 # step 2: relaxed mid-height bands (soft 10 mm edges)
                rb = np.clip(1 - np.maximum(bd[0] - IF.ZK, IF.ZK - bd[1]) / 10.0, 0, 1)
                Wr = (np.ones(Fn.shape) if Wr is None else Wr) * (1 + (bd[2] - 1) * rb)[None, :]
                sm = np.asarray(sm if np.ndim(sm) else np.full(len(IF.ZK), sm), float) * (1 + (bd[3] - 1) * rb)
            Fn = SF.regularize(Fn, SREG[0], SREG[1], sm, du=IF.DU, W=Wr); GWn = np.clip(SF.regularize(GWn, SREG[0], SREG[1], None, du=IF.DU, W=Wr), *IF.GWLIM)
        Rn, mn = IF.run_view('front', Fn, g, 0.0, GWn); mn['axis'] = axis_hit(Rn)
        ok = score(mn) > score(mf) and mn['count']['within1'] >= best[1] - CNT_TOL
        print(f" it {it:2d} lam {lam:.2f}: MATCH {mn['match']['total']:.1f} %  COUNT ok {mn['count']['within1']:.0f} %  AXIS {mn['axis']['total']:.1f} %  front F1 {mn['f1']:.1f}  "
              f"points used {len(s)}  |upd| {np.abs(Sc).mean():.3f}  {'kept' if ok else 'rejected'}  ({time.time()-t0:.0f} s)", flush=True)
        if ok: F, GW, Rf, mf = Fn, GWn, Rn, mn; best = (mn['match']['total'], mn['count']['within1'])
        else:
            lam *= 0.5
            if lam < 0.1: break
    R3, m3 = IF.run_view('v34', F, g, d34, GW)
    import axis_check as AC; V3, D3, _ = IF.views()['v34']; a3, _ = AC.axis_pairs(R3, D3, V3); m3['axis'] = float(np.mean(a3[:, 1] <= 0.5) * 100)
    print(f"AXIS 3/4 {m3['axis']:.1f} %")
    print(f"END: MATCH {mf['match']['total']:.1f} %  COUNT ok {mf['count']['within1']:.0f} %  front F1 {mf['f1']:.1f}  3/4 F1 {m3['f1']:.1f}")
    print("match %/seg: " + ' '.join(f"{v:.0f}" for v in mf['match']['seg']))
    print(f"AXIS front {mf['axis']['total']:.1f} %/seg: " + ' '.join('--' if np.isnan(v) else f"{v:.0f}" for v in mf['axis']['seg']))
    print("count ok/seg: " + ' '.join(f"{s_[3]:.0f}" for s_ in mf['count']['seg']))
    st = SF.stats(IF.teeth(F, 0.0), IF.Z, IF.A0)
    print(f"smoothness: rib bend p99/max {st['bend_p99']:.3f}/{st['bend_max']:.3f}  tooth width {st['width_min']:.2f}..{st['width_max']:.2f}  apex max {st['apex_max']:.2f}")
    json.dump(dict(stats=st, UK=list(map(float, IF.UK)), ZK=list(map(float, IF.ZK)), F=F.tolist(), GW=GW.tolist(), g=g, d34=d34, interp='cubic',
                   match=mf['match'], count=mf['count'], axis=mf['axis'], env={k: v for k, v in os.environ.items() if k.startswith(('SNAP', 'AXIS', 'ICP'))}, front_f1=mf['f1'], v34_f1=m3['f1'], v34_axis=m3['axis']), open(sys.argv[2], 'w'))
