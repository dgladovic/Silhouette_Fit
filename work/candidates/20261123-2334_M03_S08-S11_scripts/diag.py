"""Diagnosis: signed rib errors (model - drawing, mm, + = model rib further right) per drawn rib in S07-S13, M03 E0 as built."""
import os, sys, json
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study, score as SC, geometry as G
md = os.path.join(ROOT, 'models', 'M03_spline_bez2d')
model, p, cam = study.load_E0(md)
sh = model.shape(p); st = model.SETTINGS
res = SC.evaluate(sh, st, built=True, camera=cam)
ribs = SC.rib_set('score', True)
ribs_all = SC.rib_set('score', False)
mr = SC.model_ribs(sh, st, ribs, True)
Zb = [70, 80, 90, 100, 110, 120]
print('rib x0 | ' + ' | '.join(f'{a}-{a+10}' for a in Zb) + '   (mean signed err per seg, n, excl)')
rows = []
for (x0, z0, zc, xd, ok), (xm, vis) in zip(ribs, mr):
    line = f'{x0:7.1f} z0={z0:5.1f} |'
    for a in Zb:
        m = (zc >= a) & (zc < a + 10)
        mm = m & ok & vis
        e = (xm - xd)[mm]
        line += f' {e.mean():+5.2f}({mm.sum()},{(m & ~ok).sum()}x)' if mm.any() else ('   --  ' + (f'({(m&~ok).sum()}x)' if (m&~ok).any() else '      '))
    print(line)
# per-row detail for S08-S11 by x of drawn rib
print('\nper checkpoint row z, sorted by drawn x: signed errors')
for z in np.arange(72, 112, 4.0):
    pts = []
    for (x0, z0, zc, xd, ok), (xm, vis) in zip(ribs, mr):
        i = np.where(np.isclose(zc, z))[0]
        if len(i) and ok[i[0]] and vis[i[0]]:
            pts.append((xd[i[0]], xm[i[0]] - xd[i[0]]))
    pts.sort()
    print(f'z={z:5.1f}: ' + ' '.join(f'{x:+6.1f}:{e:+.2f}' for x, e in pts))
print('\nsil per mm 70..120 (model - drawing):', np.round(res['sil'][70:121], 2).tolist())
print('twist', [round(float(sh.twist(z)), 2) for z in range(60, 131, 10)])
