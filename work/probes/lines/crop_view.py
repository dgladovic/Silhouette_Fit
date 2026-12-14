"""crop of the front drawing (grey image | peaks black + model red) at z0..z1, x/hw x0..x1. usage: crop_view.py FIELD z0 z1 x0 x1 OUT [scale]"""
import sys, numpy as np, cv2
from axis_check import IF, load
f, z0, z1, x0, x1, out = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6]; sc = float(sys.argv[7]) if len(sys.argv) > 7 else 4
V, D, _ = IF.views()['front']; H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H))
rows = np.nonzero(np.isfinite(zr) & (zr >= z0) & (zr <= z1) & (D['mask'].sum(1) > 30))[0]; r = rows[len(rows) // 2]
c = np.nonzero(D['mask'][r])[0]; mid, hw = 0.5 * (c.min() + c.max()), 0.5 * (c.max() - c.min())
sl = (slice(rows.min(), rows.max() + 1), slice(int(mid + x0 * hw), int(mid + x1 * hw)))
F, GW, g, d34 = load(f); Rr, _ = IF.run_view('front', F, g, 0.0, GW)
a = cv2.cvtColor(np.asarray(V['img'])[sl].astype(np.uint8), cv2.COLOR_GRAY2BGR)
b = np.full(a.shape, 255, np.uint8); b[D['dark'][sl]] = (0, 0, 0); b[np.asarray(Rr['inner_img'])[sl] > 0] = (0, 0, 230)
o = np.hstack([a, np.full((a.shape[0], 8, 3), 255, np.uint8), b]); o = cv2.resize(o, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
cv2.imwrite(out, o); print(o.shape)
