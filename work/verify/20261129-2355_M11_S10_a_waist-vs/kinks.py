"""Kink / wiggle probe near the bump ends (z 63.3, 126.7) and inner knots: second differences of the front outline
half-width and of model rib x(z), exact curves at 0.25 mm, before vs after."""
import os, sys, runpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ['x']
g = {'__file__': os.path.join(HERE, 'recompute.py')}
src = open(os.path.join(HERE, 'recompute.py')).read().split("zz = np.linspace(0, 190, 1901)")[0]
exec(src, g)
import geometry as G, score as SC
M, make_shape = g['M'], g['make_shape']
Z = np.arange(55.0, 135.01, 0.25)
for nm in ('before', 'after'):
    sh = make_shape(nm == 'after')
    o = G.full_outline(G.points(sh, Z, M.SETTINGS, built=False))
    d2 = np.diff(o, 2) / 0.25 ** 2
    v, s = g['vs'](Z, nm == 'after')
    dv2 = np.diff(v, 2) / 0.25 ** 2; ds2 = np.diff(s, 2) / 0.25 ** 2
    print(nm, 'outline d2 max', round(float(np.abs(d2).max()), 4))
    for zc in (63.33, 85, 100, 115, 126.67):
        k = np.abs(Z[1:-1] - zc) < 1.01
        print(f'  z~{zc}: outline d2 {np.round(d2[k], 4)}  |v\'\'| max {np.abs(dv2[k]).max():.2e}  |s\'\'| max {np.abs(ds2[k]).max():.2e}')
    ribs = SC.rib_set('score', True)
    tb = G.Tables(sh, Z)
    worst = 0
    for x0, z0, zc, xd, ok in ribs:
        q, inv = G.rib_start(sh, M.SETTINGS, x0, z0)
        x, y = G.rib_xy(tb, M.SETTINGS, q, inv)
        d2r = np.diff(x, 2) / 0.25 ** 2
        for zk in (63.33, 126.67):
            k = np.abs(Z[1:-1] - zk) < 1.01
            worst = max(worst, float(np.abs(np.diff(d2r[k])).max()))
    print(nm, 'max jump of rib x\'\' across +-1 mm of 63.3/126.7 (all drawn ribs):', round(worst, 4))
