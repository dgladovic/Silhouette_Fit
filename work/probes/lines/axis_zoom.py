"""zoom on the axis band between z0..z1 (front): drawn black, model red (several fits side by side), band edges blue.
usage: axis_zoom.py z0 z1 OUT.png FIELD.json [FIELD2.json ...]"""
import sys, numpy as np, cv2
from axis_check import IF, load
z0, z1, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]; V, D, _ = IF.views()['front']; mpp = V['mm_per_px']
H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); rows = np.nonzero(np.isfinite(zr) & (zr >= z0) & (zr <= z1) & (D['mask'].sum(1) > 30))[0]
mid = int(np.median([0.5 * (np.nonzero(D['mask'][r])[0].min() + np.nonzero(D['mask'][r])[0].max()) for r in rows]))
w = int(8 / mpp); panels = []
for p in sys.argv[4:]:
    F, GW, g, d34 = load(p); Rr, _ = IF.run_view('front', F, g, 0.0, GW)
    sl = (slice(rows.min(), rows.max() + 1), slice(mid - w, mid + w)); img = np.full(D['dark'][sl].shape + (3,), 255, np.uint8)
    img[D['dark'][sl] > 0] = (0, 0, 0); img[np.asarray(Rr['inner_img'])[sl] > 0] = (0, 0, 230)
    b = int(3 / mpp); img[:, w - b] = img[:, w + b] = (230, 120, 0); img[:, w] = (200, 200, 200)
    img = cv2.resize(img, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
    cv2.putText(img, p.replace('icp_field_', '').replace('.json', ''), (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 0), 2)
    panels.append(np.pad(img, ((0, 0), (0, 16), (0, 0)), constant_values=255))
cv2.imwrite(out, np.hstack(panels)); print(np.hstack(panels).shape)
