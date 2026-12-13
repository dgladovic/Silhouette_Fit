"""S19 / S18: drawn vs model line count per row in bins of x / half-width (front), pen top rule from env."""
import sys, numpy as np
from axis_check import IF, LC, load, cen
import os
from axis_check import peak_lines
V, D, _ = IF.views()['front']
if os.environ.get('AXIS_DRAWN') == 'peaks': D['dark'] = peak_lines(D)
F, GW, g, d34 = load(sys.argv[1]); Rr, _ = IF.run_view('front', F, g, 0.0, GW)
H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); M = np.asarray(Rr['inner_img']); mpp = V['mm_per_px']
xb = np.linspace(-1, 1, 9)
for z0, z1 in ((170, 180), (180, 185), (185, 190)):
    dc = np.zeros(8); mc = np.zeros(8); n = 0; sp = []
    for r in range(H):
        if not (np.isfinite(zr[r]) and z0 <= zr[r] < z1): continue
        cc = np.nonzero(D['mask'][r])[0]
        if len(cc) < 30: continue
        a, b = cc.min() + LC.MARGIN, cc.max() - LC.MARGIN; mid, hw = 0.5 * (a + b), 0.5 * (b - a); n += 1
        d = cen(D['dark'][r, a:b]) + a; m = cen(M[r, a:b]) + a
        dc += np.histogram((d - mid) / hw, xb)[0]; mc += np.histogram((m - mid) / hw, xb)[0]
        dd = np.diff(d); sp += list(dd[np.abs(0.5 * (d[1:] + d[:-1]) - mid) / hw < 0.25] * mpp)
    print(f"z {z0}-{z1} ({n} rows) drawn/model lines per row by x/hw bin:")
    print('   x/hw  ' + ' '.join(f"{0.5*(p+q):+5.2f}" for p, q in zip(xb[:-1], xb[1:])))
    print('   drawn ' + ' '.join(f"{v/n:5.1f}" for v in dc)); print('   model ' + ' '.join(f"{v/n:5.1f}" for v in mc))
    print(f"   drawn line spacing near the axis: median {np.median(sp):.2f} mm, 10% {np.percentile(sp,10):.2f} mm")
