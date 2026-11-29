import os, sys, time, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ext, score as SC, study
m = ext.Ext(['v', 's'])
t = time.time(); b0 = SC.evaluate(m.sh0, m.SETTINGS, built=True, camera=m.cam); print('eval M11', time.time() - t)
t = time.time(); b1 = SC.evaluate(m.shape(m.P0), m.SETTINGS, built=True, camera=m.cam); print('eval ext', time.time() - t)
t = time.time(); r = study._resid(m, m.P0); print('resid', time.time() - t, len(r))
for a, b in zip(b0['seg'], b1['seg']):
    print(a['id'], a['pass_front'], a['pass_v34'], round(a['rib_mean'], 3), round(a['within1'], 1), round(a['v34_mean'], 3), round(a['sil_max'],3), round(a['sil_bias'],3), '| ext', round(b['rib_mean'], 3), round(b['v34_mean'], 3))
rz, re, rx0 = b0['rib']
for lo, hi in ((90, 100), (80, 110)):
    mm = (rz >= lo) & (rz < hi)
    print(f'--- z {lo}-{hi}: per rib x0: n, mean err (signed), mean|err|, n>1')
    for x in np.unique(rx0[mm]):
        k = mm & (rx0 == x)
        print(f'  x0 {x:+6.1f} n {k.sum():2d} signed {re[k].mean():+.2f} abs {np.abs(re[k]).mean():.2f} >1: {(np.abs(re[k])>1).sum()}  ', np.round(re[k], 2))
