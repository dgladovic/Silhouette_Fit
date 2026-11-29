import os, sys, json
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study, score as SC, geometry as G, targets as T
md = os.path.join(ROOT, 'models', 'M03_spline_bez2d')
model, p, cam = study.load_E0(md)
sh = model.shape(p); st = model.SETTINGS
f = T.front()
Z = np.arange(94, 115, 1.0)
P = G.points(sh, Z, st, True)
mo = G.full_outline(P)
for z, m in zip(Z, mo):
    print(f"z={z:5.1f} drawn L {np.interp(z,f['z'],f['left']):6.2f} R {np.interp(z,f['z'],f['right']):6.2f} half {T.half_width(z):6.2f}  model {m:6.2f}")
# rib spreads
for x0, z0, zt, xt, sp in f['ribs']:
    m = (zt > 60) & (zt < 115)
    if m.any(): print(f"rib {x0:6.1f}: spread 60-115 max {sp[m].max():.2f} mean {sp[m].mean():.2f}")
