"""Front-first rib layout field (2026-12-13).
Every rib may shift along the section by delta(u, z) (u = rib position around the lamp in M14 rib units, z height), a smooth
field on knots every 2 ribs x 10 mm. Lines = groove PAIR at t = +-g/2 around each valley (sharp M14 surface for visibility).
Fit = ICP in surface coordinates: map drawn points onto the model, residual to the nearest pair line, smoothed cell medians
-> field update. FRONT drives the field; the 3/4 fills cells the front does not see (weight 1/5) and sets one 3/4-only
offset d34. A step is kept only if front F1 + 0.3 * 3/4 F1 improves (else the step is halved).
Start = pair_fit.json (per-quarter phases + drift)."""
import os, sys, json, time, warnings, numpy as np, cv2
from scipy.ndimage import gaussian_filter
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, rounded as RD, geometry as G, drift_test as DT
from scan_rounded import SH, ST, cam, views as _views0
_DRAWN_DONE = []


def peak_lines(D):
    """drawn line image from the contrast peaks (D['points'], prominence 25), 3 px wide: keeps the faint grey lines at the top
    of the front drawing that the dark threshold (img < 128) drops (2026-12-14, docs/06 'S19')."""
    Lm = np.zeros(D['mask'].shape, np.uint8); P = D['points'].astype(int); Lm[P[:, 1], P[:, 0]] = 1
    return (cv2.dilate(Lm, np.ones((1, 3), np.uint8)) > 0) & D['mask']


def ridge_lines(V, D, k=None, prom=None, height=None):
    """drawn lines from LINE STRENGTH = grey closing (k px disc) - image: thin dark lines (black or faint grey) stay, wide soft
    shading bands (rendered groove-wall tone, 8+ px) drop out (2026-12-14, docs/06 'S13-S17'). Peaks per row on the strength."""
    from scipy.signal import find_peaks
    k = int(os.environ.get('ICP_RIDGE_K', 7)) if k is None else k
    prom = float(os.environ.get('ICP_RIDGE_PROM', 40)) if prom is None else prom
    height = float(os.environ.get('ICP_RIDGE_H', 40)) if height is None else height
    img = np.asarray(V['img']).astype(np.uint8)
    st = cv2.morphologyEx(img, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(float) - img
    pts = []
    for r in range(img.shape[0]):
        cols = np.nonzero(D['mask'][r])[0]
        if len(cols) < 3: continue
        pk, _ = find_peaks(st[r, cols.min():cols.max() + 1], prominence=prom, height=height, distance=2)
        pts += [(cols.min() + c, r) for c in pk]
    pts = np.array(pts, float); Lm = np.zeros(img.shape, np.uint8); P = pts.astype(int); Lm[P[:, 1], P[:, 0]] = 1
    return pts, (cv2.dilate(Lm, np.ones((1, 3), np.uint8)) > 0) & D['mask']


def traced_lines(D, min_rows=None, max_jump=2.5):
    """contrast-peak lines kept only where they belong to a long traced line (row tracker, >= min_rows rows): the faint lines
    inside the blurred top band are long and stay, the short dashes the peaks find in soft shading bands drop out."""
    min_rows = int(os.environ.get('ICP_TRACE_ROWS', 20)) if min_rows is None else min_rows
    pk = peak_lines(D); H, W = pk.shape; TID = np.zeros((H, W), np.int32); tracks = {}; nxt = 1; active = []
    for r in range(H):
        idx = np.nonzero(pk[r])[0]
        if len(idx):
            br = np.nonzero(np.diff(idx) > 1)[0]; st_, en_ = np.r_[idx[0], idx[br + 1]], np.r_[idx[br], idx[-1]]
        else:
            st_, en_ = np.zeros(0, int), np.zeros(0, int)
        cen = 0.5 * (st_ + en_); used = set(); taken = set(); new_active = []
        pairs = sorted((abs(tracks[t]['x'] + tracks[t]['dx'] - c), t, j) for t in active for j, c in enumerate(cen) if abs(tracks[t]['x'] + tracks[t]['dx'] - c) <= max_jump)
        for d, t, j in pairs:
            if t in used or j in taken: continue
            used.add(t); taken.add(j); tr = tracks[t]; tr['dx'] = 0.7 * tr['dx'] + 0.3 * (cen[j] - tr['x']); tr['x'] = cen[j]; tr['rows'] += 1
            TID[r, st_[j]:en_[j] + 1] = t; new_active.append(t)
        for j in range(len(cen)):
            if j in taken: continue
            tracks[nxt] = dict(x=cen[j], dx=0.0, rows=1); TID[r, st_[j]:en_[j] + 1] = nxt; new_active.append(nxt); nxt += 1
        active = new_active
    keep = np.array([0] + [tracks[t]['rows'] >= min_rows for t in range(1, nxt)], bool)
    L = keep[TID] & (TID > 0); P = D['points'].astype(int)
    return D['points'][L[P[:, 1], P[:, 0]]], L


def views():
    """the drawn views; ICP_DRAWN=peaks (standard since 2026-12-14) swaps D['dark'] for peak_lines(D) (old mask kept as 'dark_thr')."""
    VW = _views0()
    mode = os.environ.get('ICP_DRAWN', 'dark')
    if mode in ('peaks', 'ridge', 'traced') and not _DRAWN_DONE:
        for k in ('front', 'v34'):
            V, D = VW[k][0], VW[k][1]; D['dark_thr'] = D['dark']; D['points_contrast'] = D['points']
            if mode == 'peaks':
                D['dark'] = peak_lines(D)
            elif mode == 'traced':
                D['points'], D['dark'] = traced_lines(D)
            else:                                                   # points AND line image from the line strength
                D['points'], D['dark'] = ridge_lines(V, D)
        _DRAWN_DONE.append(1)
    return VW

Z = np.arange(0.0, 190.0 + 1e-9, L.DZ)
Q0 = G.points(SH, Z, ST, built=True)
A0 = np.concatenate([Q0 @ G.QROT[q].T for q in range(4)], axis=1)          # (nz, R, 7, 2) M14 layout
NZ, R = A0.shape[:2]; N = R // 4
B = A0[:, :, :5].reshape(NZ, R * 5, 2)                                     # base polyline, 5 pts per rib (u = k + j/5)
HV = np.linalg.norm(A0[:, :, 6] - 0.5 * (A0[:, :, 0] + A0[:, :, 5]), axis=-1)  # apex height per tooth
_ch = A0[:, :, 5] - A0[:, :, 0]; _pp = np.stack([_ch[..., 1], -_ch[..., 0]], -1)
SGN = np.sign(np.mean(np.sum(_pp * (A0[:, :, 6] - 0.5 * (A0[:, :, 0] + A0[:, :, 5])), -1)))
DU = float(os.environ.get('ICP_DU', 2)); DZK = float(os.environ.get('ICP_DZ', 10))
LINES = os.environ.get('ICP_LINES', 'pair')                                 # 'pair' or 'three' (pair + crest at 0.5)
TAG = os.environ.get('ICP_TAG', '')
UK = np.arange(0, R, DU); ZK = np.arange(0, 190 + 1e-9, DZK)               # field knots (default 46 x 20)
W_FRONT = 5.0; W34_SCORE = float(os.environ.get('ICP_W34S', 0.3)); W3UPD = float(os.environ.get('ICP_W3UPD', 1.0))


INTERP = os.environ.get('ICP_INTERP', 'bilinear')                          # 'cubic' = C2 field (M15b, smooth twist)
REG = tuple(float(x) for x in os.environ['ICP_REG'].split(',')) if os.environ.get('ICP_REG') else None   # 'lz,lu,smax'
SIGMA = float(os.environ.get('ICP_SIGMA', 0))                               # smooth tooth (rounded profile corners)
TRI = os.environ.get('ICP_TRI') == '1'                                      # asymmetric TRIANGLE ribs: lines at valley + apex, GW = apex fraction
GWLIM = (0.1, 0.9) if TRI else ((0.12, 0.55) if REG else (0.08, 0.7))


def reg(F, GW):
    """smoothness projection of the knot fields (M15b): penalised 2nd differences + tooth width limit."""
    if not REG: return F, GW
    import smoothfield as SF
    F = SF.regularize(F, REG[0], REG[1], REG[2] if REG[2] > 0 else None, du=DU)
    if GW is not None: GW = np.clip(SF.regularize(GW, REG[0], REG[1], None, du=DU), *GWLIM)
    return F, GW


def field_at(F, u, z):
    """bilinear (or C2 cubic with ICP_INTERP=cubic), periodic in u. F (len UK, len ZK); u, z broadcastable arrays."""
    if INTERP == 'cubic':
        import smoothfield as SF
        return SF.at(SF.fine(F, UK, ZK, R), u, z, R)
    fu = (np.asarray(u) % R) / DU; i0 = np.floor(fu).astype(int); a = fu - i0; i1 = (i0 + 1) % len(UK); i0 %= len(UK)
    fz = np.clip(np.asarray(z) / DZK, 0, len(ZK) - 1 - 1e-9); j0 = np.floor(fz).astype(int); b = fz - j0
    return (F[i0, j0] * (1 - a) * (1 - b) + F[i1, j0] * a * (1 - b) + F[i0, j0 + 1] * (1 - a) * b + F[i1, j0 + 1] * a * b)


def teeth(F, extra=0.0):
    k = np.arange(R + 1)
    d = field_at(F, k[None, :], Z[:, None]) + extra                         # (nz, R+1) valley shifts
    u0 = k[None, :-1] + d[:, :-1]; u1 = k[None, 1:] + d[:, 1:]
    uj = u0[..., None] + (u1 - u0)[..., None] * (np.arange(6) / 5.0)        # (nz, R, 6)
    x = uj * 5.0; i0 = np.floor(x).astype(int); fr = (x - i0)[..., None]
    zi = np.arange(NZ)[:, None, None]
    P = B[zi, i0 % (R * 5)] * (1 - fr) + B[zi, (i0 + 1) % (R * 5)] * fr     # (nz, R, 6, 2)
    p1, p2 = P[:, :, 0], P[:, :, 5]; ch = p2 - p1
    pp = SGN * np.stack([ch[..., 1], -ch[..., 0]], -1); pp /= np.linalg.norm(pp, axis=-1, keepdims=True)
    apex = 0.5 * (p1 + p2) + HV[..., None] * pp
    return np.concatenate([P, apex[:, :, None]], 2)


def tl(g):
    return [-g / 2, g / 2] + ([0.5] if LINES == 'three' else [])


ROUND = os.environ.get('ICP_ROUND')                                         # 'hs,p' -> real rounded-groove geometry


GFIELD = os.environ.get('ICP_GFIELD') == '1'
HOLD = os.environ.get('ICP_HOLD') == '1'


def held(s, z):
    return ((np.floor(np.asarray(s) / 4.0) + np.floor(np.asarray(z) / 20.0)) % 2) == 1


def holdout_recall(view, Rr, th):
    """recall on held-out vs fitted blocks (block from the drawn point's surface coordinate)."""
    V, D, _ = views()[view]; K = RD.K; dp = D['points']
    r = np.clip((dp[:, 1] * K).astype(int), 0, Rr['sbuf'].shape[0] - 1); c = np.clip((dp[:, 0] * K).astype(int), 0, Rr['sbuf'].shape[1] - 1)
    s = Rr['sbuf'][r, c].astype(float)
    z = V['z_of_row'](dp[:, 1].astype(int)) if V['z_of_row'] is not None else Rr['zbuf'][r, c].astype(float)
    ok = np.isfinite(s) & np.isfinite(z)
    dt = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
    hit = dt[dp[:, 1].astype(int), dp[:, 0].astype(int)] <= th
    h = held(np.nan_to_num(s), np.nan_to_num(z))
    return float(hit[ok & h].mean() * 100), float(hit[ok & ~h].mean() * 100)


def gmap(GW):
    return None if GW is None else np.clip(field_at(GW, np.arange(R)[None, :] + 0.5, Z[:, None]), *GWLIM)


def prof(g, M=12, GW=None):
    if TRI:
        return dict(g=g, asym=True, creases=('bottom', 'apex'), contours=True, M=8, gmap=gmap(GW) if GW is not None else None)
    if ROUND:
        hs, p = map(float, ROUND.split(','))
        return dict(g=g, hs=hs, p=p, creases=tuple(os.environ.get('ICP_CREASES', 'shoulder').split(',')), contours=True, M=8, gmap=gmap(GW), sigma=SIGMA,
                    arcbase=float(os.environ['ICP_ARCBASE']) if os.environ.get('ICP_ARCBASE') else None)
    return dict(RD.SHARP, M=M, creases=('tlines',), tlines=tl(g))


FACING = float(os.environ.get('ICP_FACING', 0))
W_PHOTO = float(os.environ.get('ICP_PHOTO', 0))                             # photo (2.webp) as a third view: update weight
W_PHOTO_SCORE = float(os.environ.get('ICP_PHOTO_SCORE', 0.3))              # photo phase_ok weight in the score
PEN_TOP = tuple(float(x) for x in os.environ['ICP_PEN_TOP'].split(',')) if os.environ.get('ICP_PEN_TOP') else None   # 'z0,pen_mm_at_190'                             # contour rule: draw only where facing < this


def contour_facing(Rr, co, pr, T7, V, view):
    """(H, W) facing of the nearest-to-camera rib at each contour pixel (max over the K x 3K buffer block), inf elsewhere."""
    K = RD.K; P = RD.surface(SH, ST, pr, Z, 0.0, T7)[0]; fc = RD.facing(P, V, view, cam)
    yy, xx = np.nonzero(co); out = np.full(co.shape, np.inf)
    if not len(yy): return out
    sb, zb = Rr['sbuf'], Rr['zbuf']; best = np.full(len(yy), -np.inf)
    for dy in range(K):
        for dx in range(-K, 2 * K):
            r = np.clip(yy * K + dy, 0, sb.shape[0] - 1); c = np.clip(xx * K + dx, 0, sb.shape[1] - 1)
            s_, z_ = sb[r, c].astype(float), zb[r, c].astype(float); ok = np.isfinite(s_) & np.isfinite(z_)
            zi = np.clip(np.round(np.nan_to_num(z_) / (Z[1] - Z[0])).astype(int), 0, len(Z) - 1); ri = np.floor(np.nan_to_num(s_)).astype(int) % fc.shape[1]
            best = np.where(ok, np.maximum(best, fc[zi, ri]), best)
    out[yy, xx] = np.where(np.isfinite(best), best, 0.0); return out


PEN_MM = float(os.environ.get('ICP_PEN_MM', 0))                             # pen rule: pair closer than this -> one line
W_COUNT = float(os.environ.get('ICP_WCOUNT', 1.0))
INL = float(os.environ.get('ICP_INL', 0.15))                                # inlier window (ribs) for drawn points
SMSIG = float(os.environ.get('ICP_SMSIG', 1.0))                             # cell smoothing (knots)
W_MATCH = float(os.environ.get('ICP_WMATCH', 0))                            # line match (drawn centres with a model line <= 0.7 mm) in the score                          # weight of the front line-count gate in the score


def run_view(view, F, g, d34, GW=None):
    V, D, th = views()[view]
    pr = prof(g, GW=GW); T7 = teeth(F, d34 if view == 'v34' else 0.0)
    Rr = RD.render(SH, ST, view, cam, pr, V=V, teeth=T7)
    if PEN_MM > 0 or FACING > 0:
        import line_count as LC
        Rc = RD.render(SH, ST, view, cam, dict(pr, contours=False), V=V, teeth=T7)
        cr = Rc['inner_img'].astype(bool); co = Rr['inner_img'].astype(bool) & ~cr
        if FACING > 0:                                   # contour drawn only where the occluding rib faces away (< FACING)
            co = co & (contour_facing(Rr, co, pr, T7, V, view) < FACING)
        dpx = PEN_MM / V['mm_per_px']
        if PEN_TOP and V['z_of_row'] is not None:          # pen width growing over the top: (z0, pen_mm at 190)
            zrow = V['z_of_row'](np.arange(cr.shape[0]))
            dpx = np.where(zrow > PEN_TOP[0], PEN_MM + (PEN_TOP[1] - PEN_MM) * np.clip((zrow - PEN_TOP[0]) / (190 - PEN_TOP[0]), 0, 1), PEN_MM) / V['mm_per_px']
        keep = (LC.merge_rows(cr, dpx) if PEN_MM > 0 else cr) | co
        Rr = dict(Rr); Rr['lines_img'] = keep | (Rr['lines_img'].astype(bool) & ~Rr['inner_img'].astype(bool)); Rr['inner_img'] = keep
        Rr['cr_kept'] = keep & ~co; Rr['co_kept'] = co
    m = RD.metric(Rr, D, th)
    if view == 'front':
        import line_count as LC
        m['count'] = LC.gate(Rr, D, V)
        if W_MATCH > 0: m['match'] = LC.match(Rr, D, V)
    return Rr, m


def residuals(view, Rr, g, GW=None):
    V, D, th = views()[view]; K = RD.K; dp = D['points']
    r = np.clip((dp[:, 1] * K).astype(int), 0, Rr['sbuf'].shape[0] - 1); c = np.clip((dp[:, 0] * K).astype(int), 0, Rr['sbuf'].shape[1] - 1)
    s = Rr['sbuf'][r, c].astype(float)
    z = V['z_of_row'](dp[:, 1].astype(int)) if V['z_of_row'] is not None else Rr['zbuf'][r, c].astype(float)
    ok = np.isfinite(s) & np.isfinite(z); s, z = s[ok], z[ok]
    t = s % 1.0
    gl = g if GW is None else np.clip(field_at(GW, s, z), *GWLIM)
    if TRI:                                              # lines at the valley (t = 0) and the apex (t = a)
        rr = np.stack([((t + 0.5) % 1.0) - 0.5, ((t - gl + 0.5) % 1.0) - 0.5], 1)
    else:
        rr = np.stack([((t + gl / 2 + 0.5) % 1.0) - 0.5, ((t - gl / 2 + 0.5) % 1.0) - 0.5] + ([((t - 0.5 + 0.5) % 1.0) - 0.5] if LINES == 'three' else []), 1)          # residual to each line (wrapped)
    k = np.argmin(np.abs(rr), 1); res = rr[np.arange(len(t)), k]
    use_p = k == 1                                                           # +g/2 line (k 0 = -g/2, k 2 = crest)
    inl = (np.abs(res) < INL) & (k < 2 if LINES == 'pair' else True)
    if PEN_MM > 0:                                       # pair seen closer than the pen width -> one line at the valley
        sb = Rr['sbuf']; rr_, cc_ = r[ok], c[ok]
        dsdx = (sb[rr_, np.clip(cc_ + K, 0, sb.shape[1] - 1)] - sb[rr_, np.clip(cc_ - K, 0, sb.shape[1] - 1)]) / 2.0   # ribs per px
        dsdx = np.where(np.abs(dsdx) > 2, np.nan, np.abs(dsdx))
        merged = np.nan_to_num(gl / np.maximum(dsdx, 1e-6), nan=1e9) * V['mm_per_px'] < PEN_MM
        rv = ((t - (gl / 2 if TRI else 0.0) + 0.5) % 1.0) - 0.5
        res = np.where(merged, rv, res); inl = np.where(merged, np.abs(rv) < INL, inl); use_p = use_p & ~merged
    if HOLD:                                                 # hold-out: fit only on 'even' blocks of 4 ribs x 20 mm
        inl &= ~held(s, z)
    return s[inl], z[inl], res[inl], use_p[inl]


def cells(s, z, res):
    iu = np.round(s / DU).astype(int) % len(UK); iz = np.clip(np.round(z / DZK).astype(int), 0, len(ZK) - 1)
    M = np.zeros((len(UK), len(ZK))); W = np.zeros_like(M)
    key = iu * len(ZK) + iz
    for kk in np.unique(key):
        m = key == kk
        if m.sum() >= 20: M.flat[kk] = np.median(res[m]); W.flat[kk] = m.sum()
    return M, W


def smooth(M, W, sig=None):
    sig = SMSIG if sig is None else sig
    pad = lambda a: np.concatenate([a[-3:], a, a[:3]], 0)
    S = gaussian_filter(pad(M * W), sig)[3:-3]; Ws = gaussian_filter(pad(W), sig)[3:-3]
    return np.where(Ws > 5, S / np.maximum(Ws, 1e-9), 0.0), Ws


def photo_eval(F, GW, g):
    import photo_view as PV
    Rp = PV.render(F, GW, g); return PV.score_cells(F, GW, g, Rr=Rp), PV.cells(F, GW, g, Rr=Rp)


def score(mf, m3, ps=None):
    return (mf['f1'] + W34_SCORE * m3['f1'] + (W_PHOTO_SCORE * ps['phase_ok'] if ps is not None else 0.0)
            + (W_COUNT * mf['count']['within1'] if (PEN_MM > 0 or FACING > 0) else 0.0) + (W_MATCH * mf['match']['total'] if 'match' in mf else 0.0))


if __name__ == '__main__':
    t0 = time.time()
    pf = json.load(open(os.path.join(HERE, 'pair_fit.json')))
    ph, a, g, d34 = pf['x'][:4], pf['x'][4], pf['x'][5], pf['x'][6]
    F = np.array([[ph[int(u) // N] + a * np.interp(z, DT.ZK, DT.DK) for z in ZK] for u in UK])
    if os.environ.get('ICP_START'):                                          # start from an earlier field (resampled)
        e = json.load(open(os.path.join(HERE, os.environ['ICP_START'])))
        Fe, UKe, ZKe = np.array(e['F']), np.array(e['UK']), np.array(e['ZK'])
        DUe = UKe[1] - UKe[0]; DZe = ZKe[1] - ZKe[0]
        def fe(u, z):
            fu = (u % R) / DUe; i0 = int(np.floor(fu)); a_ = fu - i0; i1 = (i0 + 1) % len(UKe); i0 %= len(UKe)
            fz = min(z / DZe, len(ZKe) - 1 - 1e-9); j0 = int(np.floor(fz)); b_ = fz - j0
            return Fe[i0, j0] * (1 - a_) * (1 - b_) + Fe[i1, j0] * a_ * (1 - b_) + Fe[i0, j0 + 1] * (1 - a_) * b_ + Fe[i1, j0 + 1] * a_ * b_
        F = np.array([[fe(u, z) for z in ZK] for u in UK]); g, d34 = e['g'], e['d34']
    GW = np.full((len(UK), len(ZK)), g) if GFIELD else None
    if GFIELD and os.environ.get('ICP_START') and 'GW' in e and e['GW'] is not None and np.array(e['GW']).shape == (len(UK), len(ZK)):
        GW = np.array(e['GW'])
    F, GW = reg(F, GW)
    Rf, mf = run_view('front', F, g, d34, GW); R3, m3 = run_view('v34', F, g, d34, GW)
    print(f"start: front F1 {mf['f1']:.1f}  3/4 F1 {m3['f1']:.1f}  COUNT ok {mf['count']['within1']:.0f} % diff {mf['count']['bias']:+.2f}", flush=True)
    if HOLD:
        h0f = holdout_recall('front', Rf, 0.5); h03 = holdout_recall('v34', R3, 0.6)
        print(f"  start recall held-out / fitted blocks: front {h0f[0]:.1f} / {h0f[1]:.1f}   3/4 {h03[0]:.1f} / {h03[1]:.1f}", flush=True)
    ps, pc = photo_eval(F, GW, g) if W_PHOTO > 0 else (None, None)
    if ps is not None: print(f"start PHOTO ok {ps['phase_ok']:.0f} %  mean |off| {ps['mean_abs']:.3f}", flush=True)
    best = (score(mf, m3, ps), F.copy(), g, d34, mf, m3, Rf, None if GW is None else GW.copy())
    lam = 0.8
    for it in range(int(os.environ.get('ICP_IT', 14))):
        sf, zf, rf, pf_ = residuals('front', Rf, g, GW); s3, z3, r3, p3_ = residuals('v34', R3, g, GW)
        if TRI:                                          # layout from the valley lines only; apex handled by the GW (apex) update
            Mf, Wf = cells(sf[~pf_], zf[~pf_], rf[~pf_]); M3, W3 = cells(s3[~p3_], z3[~p3_], r3[~p3_])
        else:
            Mf, Wf = cells(sf, zf, rf); M3, W3 = cells(s3, z3, r3)
        Sf, Wfs = smooth(Mf, Wf); S3, W3s = smooth(M3, W3)
        if W_PHOTO > 0:                                   # photo cells: circular offsets per knot, weight scaled to the front's
            Sp, Wp = pc; Wp = np.where((Wp > 0) & (np.abs(Sp) < 0.35), np.median(Wfs[Wfs > 0]) if (Wfs > 0).any() else 1.0, 0.0)
            Sps, Wps = smooth(np.where(Wp > 0, Sp, 0.0), Wp)
        else:
            Sps, Wps = 0.0, 0.0
        W3s = W3s * W3UPD
        upd = (W_FRONT * Wfs * Sf + W3s * S3 + W_PHOTO * Wps * Sps) / np.maximum(W_FRONT * Wfs + W3s + W_PHOTO * Wps, 1e-9)
        both = (Wfs > 50) & (W3s > 50)
        dd = float(np.average(S3[both] - Sf[both], weights=np.minimum(Wfs, W3s)[both])) if both.any() else 0.0
        if GFIELD:
            # groove width: (+line residual) - (-line residual) per cell, front-weighted
            def gcells(s_, z_, r_, p_):
                Mp, Wp = cells(s_[p_], z_[p_], r_[p_]); Mm, Wm = cells(s_[~p_], z_[~p_], r_[~p_])
                Wb = np.minimum(Wp, Wm); return smooth(np.where(Wb > 0, Mp - Mm, 0.0), Wb)
            Gf, Gwf = gcells(sf, zf, rf, pf_); G3, Gw3 = gcells(s3, z3, r3, p3_)
            gupd = (W_FRONT * Gwf * Gf + Gw3 * G3) / np.maximum(W_FRONT * Gwf + Gw3, 1e-9)
            GWn = np.clip(GW + lam * gupd, *GWLIM); gn = g
        else:
            kp = pf_; km = ~pf_
            dg = float(np.mean(rf[kp]) - np.mean(rf[km])) if kp.any() and km.any() else 0.0
            GWn = None; gn = float(np.clip(g + lam * dg, 0.05, 0.45))
        Fn, dn = F + lam * upd, d34 + lam * dd
        Fn, GWn = reg(Fn, GWn)
        Rfn, mfn = run_view('front', Fn, gn, dn, GWn); R3n, m3n = run_view('v34', Fn, gn, dn, GWn)
        psn, pcn = photo_eval(Fn, GWn, gn) if W_PHOTO > 0 else (None, None)
        ok = score(mfn, m3n, psn) > best[0]
        gtxt = f"GW {GWn.min():.2f}..{GWn.max():.2f}" if GFIELD else f"g {gn:.3f}"
        print(f" it {it:2d} lam {lam:.2f}: COUNT ok {mfn['count']['within1']:.0f} % diff {mfn['count']['bias']:+.2f}" + (f"  MATCH {mfn['match']['total']:.1f}" if 'match' in mfn else "") + f"  front F1 {mfn['f1']:.1f} (rec {mfn['recall']:.1f} prec {mfn['precision']:.1f})  3/4 F1 {m3n['f1']:.1f}  "
              f"{gtxt} d34 {dn:+.3f}  |upd| {np.abs(upd).mean():.3f}" + (f"  PHOTO ok {psn['phase_ok']:.0f} % |off| {psn['mean_abs']:.3f}" if psn is not None else "") + f"  {'kept' if ok else 'rejected'}", flush=True)
        if ok:
            F, g, d34, Rf, R3, mf, m3, GW = Fn, gn, dn, Rfn, R3n, mfn, m3n, GWn; ps, pc = psn, pcn
            best = (score(mf, m3, ps), F.copy(), g, d34, mf, m3, Rf, None if GW is None else GW.copy())
        else:
            lam *= 0.5
            if lam < 0.1: break
    _, F, g, d34, mf, m3, Rf, GW = best
    print(f"\nresult: front F1@0.5 {mf['f1']:.1f} (recall {mf['recall']:.1f}, precision {mf['precision']:.1f});  3/4 F1@0.6 {m3['f1']:.1f}")
    print("front recall per segment S01..S19:", ' '.join('--' if v is None else f"{v:.0f}" for v in mf['seg']))
    if 'count' in mf:
        import line_count as LC; LC.report('LINE COUNT (front, first check)', mf['count'])
    if HOLD:
        R3b = run_view('v34', F, g, d34, GW)[0]
        h1f = holdout_recall('front', Rf, 0.5); h13 = holdout_recall('v34', R3b, 0.6)
        print(f"END   recall held-out / fitted blocks: front {h1f[0]:.1f} / {h1f[1]:.1f}   3/4 {h13[0]:.1f} / {h13[1]:.1f}")
    V, D, _ = views()['front']; mf3 = RD.metric(Rf, D, 0.3)
    print(f"front F1@0.3 {mf3['f1']:.1f}")
    json.dump(dict(GW=None if GW is None else GW.tolist(), lines=LINES, round=ROUND, interp=INTERP, reg=REG, sigma=SIGMA, UK=list(UK), ZK=list(ZK), F=F.tolist(), g=g, d34=d34, front=mf, front03=mf3, v34=m3,
                   field_stats=dict(min=float(F.min()), max=float(F.max()))), open(os.path.join(HERE, f'icp_field{TAG}.json'), 'w'), indent=1)
    img = cv2.cvtColor(V['img'], cv2.COLOR_GRAY2BGR); img[Rf['lines_img']] = (0, 0, 230)
    cv2.imwrite(os.path.join(HERE, f'icp_field{TAG}_front.png'), img)
    print(f"done in {time.time() - t0:.0f} s")
