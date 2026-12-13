"""Can ANY smooth rib geometry match 100 % of the drawn front lines? A real rib edge projects to a smooth curve, so trace
each drawn line (connected component of the dark pixels, centre x per image row) and fit it with a smoothing spline in z
(knot spacing KN mm). Drawn points further than the tolerance from their own line's smooth fit cannot be matched by any
smooth rib. Also: share of drawn points that are not on a long traceable line at all."""
import numpy as np, cv2, warnings
warnings.filterwarnings('ignore')
from scipy.interpolate import LSQUnivariateSpline
from scan_rounded import views
V, D, th = views()['front']; mm = V['mm_per_px']; H, W = D['dark'].shape; zr = V['z_of_row'](np.arange(H))
dark = D['dark'].astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(dark, connectivity=8)
tot = 0; far = {5: 0, 10: 0, 20: 0}; short = 0; inside = 0
for i in range(1, n):
    ys, xs = np.nonzero(lab == i) if st[i, cv2.CC_STAT_AREA] < 4000 else np.nonzero(lab[st[i, 1]:st[i, 1] + st[i, 3], st[i, 0]:st[i, 0] + st[i, 2]] == i)
    if st[i, cv2.CC_STAT_AREA] >= 4000: ys = ys + st[i, 1]; xs = xs + st[i, 0]
    rows = np.unique(ys)
    cen = np.array([xs[ys == r].mean() for r in rows]); wid = np.array([np.ptp(xs[ys == r]) + 1 for r in rows])
    ok = wid < 8                                                    # rows where the component is a single thin line
    z = zr[rows]; m = ok & np.isfinite(z) & (z >= 0) & (z < 190)
    if m.sum() == 0: continue
    tot += m.sum()
    if np.ptp(z[m]) < 12: short += m.sum(); continue
    for kn in far:
        zz, cc = z[m], cen[m]; o = np.argsort(zz); zz, cc = zz[o], cc[o]
        zz = zz + np.arange(len(zz)) * 1e-6
        knots = np.arange(zz[0] + kn, zz[-1] - kn / 2, kn)
        try:
            spl = LSQUnivariateSpline(zz, cc, knots, k=3); far[kn] += np.sum(np.abs(cc - spl(zz)) * mm > 0.35)
        except Exception:
            far[kn] += 0
print(f"drawn line points (thin rows): {tot}")
print(f"  on short pieces (< 12 mm tall, not traceable as a rib line): {short / tot * 100:.1f} %")
for kn, v in far.items():
    print(f"  > 0.35 mm off their own smooth line (knots every {kn} mm): {v / tot * 100:.1f} %")
