"""Signed offset of drawn line centres to the nearest model line, in units of the local model line spacing, as a function of
x / half-width, per height band (front). Shows whether a phase error is local to the axis or across the whole row."""
import sys, numpy as np
from axis_check import IF, LC, load, cen
F, GW, g, d34 = load(sys.argv[1]); Rr, _ = IF.run_view('front', F, g, 0.0, GW); V, D, _ = IF.views()['front']
H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); M = np.asarray(Rr['inner_img'])
bands = [(0, 10), (10, 20), (20, 30), (30, 40), (40, 60), (60, 120), (120, 150), (150, 180), (180, 190)]
xb = np.linspace(-1, 1, 11)
print('x/hw bins:', ' '.join(f"{0.5*(a+b):+.1f}" for a, b in zip(xb[:-1], xb[1:])))
for z0, z1 in bands:
    acc = [[] for _ in range(10)]
    for r in range(H):
        if not (np.isfinite(zr[r]) and z0 <= zr[r] < z1): continue
        cc = np.nonzero(D['mask'][r])[0]
        if len(cc) < 30: continue
        a, b = cc.min() + LC.MARGIN, cc.max() - LC.MARGIN; mid, hw = 0.5 * (a + b), 0.5 * (b - a)
        d = cen(D['dark'][r, a:b]) + a; m = cen(M[r, a:b]) + a
        if len(m) < 3: continue
        for x in d:
            j = np.argmin(np.abs(m - x)); sp = np.median(np.diff(m)[max(0, j - 2):j + 2]) if len(m) > 1 else 1
            k = int(np.clip((x - mid) / hw * 5 + 5, 0, 9)); acc[k].append((x - m[j]) / sp)
    print(f"z {z0:3d}-{z1:3d}: " + ' '.join(f"{np.median(np.abs(v)):4.2f}" if len(v) > 5 else '  --' for v in acc) + "   (median |offset| / spacing)")
