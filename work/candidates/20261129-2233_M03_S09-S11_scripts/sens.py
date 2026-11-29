"""Per-rib sensitivity of the S09-S11 signed rib error to each base term (middle knot z = 95), as built, fixed camera."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ext2, numpy as np, score as SC
def perrib(res):
    rz, re, rx0 = res['rib']; m = (rz >= 80) & (rz < 110)
    return {round(x, 1): re[m & (np.abs(rx0 - x) < 0.06)].mean() for x in np.unique(np.round(rx0[m], 1))}
m0 = ext2.Ext(['c'], 'arc'); b = perrib(SC.evaluate(m0.sh0, m0.SETTINGS, built=True, camera=m0.cam))
print('base err  ', ' '.join(f'{k:+6.1f}:{v:+.2f}' for k, v in b.items()))
for part, step in (('c', 0.01), ('k', 0.02), ('p', 1.0), ('tw', 0.5)):
    m = ext2.Ext([part], 'arc'); q = np.array([0, step, 0.0])
    r = perrib(SC.evaluate(m.shape(q), m.SETTINGS, built=True, camera=m.cam))
    print(f'{part}={step:<5}', ' '.join(f'{k:+6.1f}:{r[k]-b[k]:+.2f}' for k in b))
