"""strip image of the axis band (front): drawn lines black, model lines red, band edges blue. usage: axis_strip.py FIELD.json OUT.png [view]"""
import sys, numpy as np, cv2
from axis_check import IF, LC, load
vn = sys.argv[3] if len(sys.argv) > 3 else 'front'
F, GW, g, d34 = load(sys.argv[1]); Rr, _ = IF.run_view(vn, F, g, 0.0 if vn == 'front' else d34, GW); V, D, _ = IF.views()[vn]
H, W = D['mask'].shape; mpp = V['mm_per_px']; w = int(12 / mpp)
mids = [0.5 * (np.nonzero(D['mask'][r])[0].min() + np.nonzero(D['mask'][r])[0].max()) for r in range(H) if D['mask'][r].sum() > 30]
mid = int(np.median(mids)); rows = np.nonzero(D['mask'].sum(1) > 30)[0]; r0, r1 = rows.min(), rows.max()
img = np.full((r1 - r0, 2 * w, 3), 255, np.uint8); sl = (slice(r0, r1), slice(mid - w, mid + w))
img[D['dark'][sl] > 0] = (0, 0, 0); m = np.asarray(Rr['inner_img'])[sl] > 0; img[m] = (0, 0, 230)
b = int(3 / mpp); img[:, w - b] = img[:, w + b] = (230, 120, 0)
n = 3; hh = (r1 - r0 + n - 1) // n; parts = [img[i * hh:(i + 1) * hh] for i in range(n)]
parts[-1] = np.vstack([parts[-1], np.full((hh - parts[-1].shape[0], 2 * w, 3), 255, np.uint8)])
out = np.hstack([np.pad(p, ((0, 0), (0, 10), (0, 0)), constant_values=255) for p in parts[::-1]])   # left = bottom third
out = cv2.resize(out, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST); cv2.imwrite(sys.argv[2], out); print(out.shape)
