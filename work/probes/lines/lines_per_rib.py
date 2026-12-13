"""How many drawn lines per rib does the front drawing show at each height? ribs crossed along a row (central 70 %) from the
model's surface coordinate (visible part only), drawn line count from the drawing; ratio per segment."""
import numpy as np, warnings
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC, smooth_scan as SS
S = SS.setup(); B = S['B']; V, D, th = B.views()['front']
T7, gm = B.M.built_teeth(B.SH, B.Z, 0.0)
Rr = RD.render(B.SH, B.ST, 'front', B.cam, dict(g=B.f['g_ref'], hs=0.3, p=4.0, M=8, gmap=gm, creases=('shoulder',), contours=True), V=V, teeth=T7)
K = RD.K; sb = Rr['sbuf']; H, W = D['mask'].shape; zr = V['z_of_row'](np.arange(H)); out = {j: [] for j in range(19)}
for r in range(H):
    c = np.nonzero(D['mask'][r])[0]
    if len(c) < 24 or not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
    a, b = c.min() + 6, c.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
    s = sb[min(r * K, sb.shape[0] - 1), lo * K:hi * K + 1].astype(float); s = s[np.isfinite(s)]
    if len(s) < 2: continue
    ds = np.diff(s); ds = np.where(ds > 46, ds - 92, np.where(ds < -46, ds + 92, ds))
    ribs = np.sum(np.abs(ds[np.abs(ds) < 2]))                      # visible ribs crossed (jumps over hidden parts excluded)
    n = LC.runs(D['dark'][r, lo:hi + 1]); out[int(zr[r] // 10)].append((n, ribs))
print("seg  drawn lines  ribs crossed  lines per rib")
for j in range(19):
    a = np.array(out[j]); print(f"S{j+1:02d}  {np.median(a[:,0]):5.0f}      {np.median(a[:,1]):6.1f}       {np.median(a[:,0]/a[:,1]):.2f}")
