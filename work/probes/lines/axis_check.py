"""AXIS RULE (user, 2026-12-14): in an orthographic view the image column x = 0 (the lamp axis; = silhouette midpoint, exact
because the lamp is 180-deg symmetric) shows the surface meridian facing the viewer. There the drawing has no foreshortening,
no contour lines and no pen merging, so every drawn rib line crossing the axis must be hit by a model line, and vice versa.
Measures, in a band |x| <= BAND mm around the axis, every row: drawn line centres -> nearest model line (hit if <= tol) and
model -> drawn (extra lines), per segment, front and 3/4.
usage: python axis_check.py FIELD.json [FIELD2.json ...]   (icp_field / snap_fit output format)"""
import os, sys, json, numpy as np
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2',
                 ICP_FACING='0.6', ICP_DU='1', ICP_DZ='5', ICP_WMATCH='1').items(): os.environ.setdefault(k, v)
import icp_field as IF, line_count as LC
BAND = float(os.environ.get('AXIS_BAND', 3.0)); WIN = 4.0           # mm: band for drawn lines; search window for model lines


def cen(row):
    idx = np.nonzero(row)[0]
    if not len(idx): return np.zeros(0)
    br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])


def axis_pairs(Rr, D, V):
    """drawn line centre points in the band |x| <= BAND mm around the axis -> perpendicular distance (mm) to the nearest model
    line; model line pixels in the band -> distance to the nearest drawn line. Returns (z, d) arrays."""
    import cv2
    H, W = D['mask'].shape; mpp = V['mm_per_px']
    rows = np.arange(H); mid = np.full(H, np.nan)
    for r in rows:
        cc = np.nonzero(D['mask'][r])[0]
        if len(cc) >= 4 * LC.MARGIN: mid[r] = 0.5 * (cc.min() + cc.max())
    M = np.asarray(Rr['inner_img'], np.uint8); Dd = np.asarray(D['dark'], np.uint8)
    dtm = cv2.distanceTransform(1 - M, cv2.DIST_L2, 5) * mpp; dtd = cv2.distanceTransform(1 - Dd, cv2.DIST_L2, 5) * mpp
    zof = (lambda r, c: V['z_of_row'](r)) if V['z_of_row'] is not None else (lambda r, c: Rr['zimg'][r, c])
    def pick(r, c):
        ok = np.isfinite(mid[r]) & (np.abs(c - np.nan_to_num(mid[r], nan=-1e9)) * mpp <= BAND)
        r, c = r[ok], c[ok]; z = zof(r, c); ok = np.isfinite(z) & (z >= 0) & (z < 190); return r[ok], c[ok], z[ok]
    dp = D['points']; r, c, z = pick(dp[:, 1].astype(int), dp[:, 0].astype(int)); dm = np.c_[z, np.maximum(dtm[r, c] - 0.5 * mpp, 0)]
    yy, xx = np.nonzero(M); r, c, z = pick(yy, xx); md = np.c_[z, np.maximum(dtd[r, c] - 1.0 * mpp, 0)]   # drawn lines ~3 px wide
    return dm, md


def report(name, Rr, D, V, tols=(0.3, 0.5, 0.7)):
    dm, md = axis_pairs(Rr, D, V); out = {}
    seg = lambda a, t: [float(np.mean(a[(a[:, 0] // 10) == s, 1] <= t) * 100) if np.any((a[:, 0] // 10) == s) else float('nan') for s in range(19)]
    hit = {t: float(np.mean(dm[:, 1] <= t) * 100) for t in tols}; extra = {t: float(np.mean(md[:, 1] > t) * 100) for t in tols}
    print(f"  {name}: drawn hit " + ' '.join(f"<={t}: {hit[t]:5.1f} %" for t in tols) + f" | model lines with no drawn line (>0.5) {extra[0.5]:.1f} %"
          f" | median miss {np.median(dm[:, 1]):.2f} mm, p90 {np.percentile(dm[:, 1], 90):.2f}", flush=True)
    s5 = seg(dm, 0.5); print("    hit<=0.5 /seg: " + ' '.join('--' if np.isnan(v) else f"{v:.0f}" for v in s5))
    return dict(hit=hit, extra=extra, seg05=s5, n=len(dm))


def load(path):
    e = json.load(open(path)); import smoothfield as SF
    UKe, ZKe = np.array(e['UK']), np.array(e['ZK'])
    Fe = SF.fine(np.array(e['F']), UKe, ZKe, IF.R); Ge = SF.fine(np.array(e['GW']), UKe, ZKe, IF.R)
    F = np.array([[SF.at(Fe, u, z, IF.R) for z in IF.ZK] for u in IF.UK]); GW = np.array([[SF.at(Ge, u, z, IF.R) for z in IF.ZK] for u in IF.UK])
    return F, GW, e['g'], e['d34']


def peak_lines(D):
    """drawn line image from the contrast peaks (keeps faint grey lines that the dark threshold < 128 drops), 3 px wide."""
    import cv2
    L = np.zeros(D['mask'].shape, np.uint8); P = D['points'].astype(int); L[P[:, 1], P[:, 0]] = 1
    return (cv2.dilate(L, np.ones((1, 3), np.uint8)) > 0) & D['mask']


if __name__ == '__main__':
    VW = IF.views(); res = {}
    if os.environ.get('AXIS_DRAWN') == 'peaks':                    # swap the drawn line image for the peak-based one
        for vn in VW: VW[vn][1]['dark'] = peak_lines(VW[vn][1])
    for p in sys.argv[1:]:
        F, GW, g, d34 = load(p); print(p, flush=True); res[p] = {}
        for vn, dd in (('front', 0.0), ('v34', d34)):
            Rr, m = IF.run_view(vn, F, g, dd, GW); V, D, _ = VW[vn]
            res[p][vn] = report(vn, Rr, D, V)
            if vn == 'front':
                print(f"    line count ok {m['count']['within1']:.0f} %  match {m['match']['total']:.1f} %  F1 {m['f1']:.1f}  count/seg: " + ' '.join(f"{s_[3]:.0f}" for s_ in m['count']['seg']))
            else:
                print(f"    3/4 F1 {m['f1']:.1f}")
    json.dump(res, open(os.environ.get('AXIS_OUT', 'axis_check.json'), 'w'), indent=1)
