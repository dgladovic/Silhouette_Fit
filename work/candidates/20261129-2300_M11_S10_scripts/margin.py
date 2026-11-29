import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ext, score as SC
for tag, parts in (('20261129-2343_M11_S10_a_waist-vs', ['v', 's']), ('20261129-2344_M11_S10_c_waist-vs-twist', ['v', 's', 't'])):
    d = json.load(open(os.path.join(ext.ROOT, 'work', 'candidates', tag, 'candidate.json')))
    m = ext.Ext(parts); q = np.array(d['extension']['values'])
    for built in (True, False):
        r = SC.evaluate(m.shape(q), m.SETTINGS, built=built, camera=m.cam)
        rz, re, rx0 = r['rib']; k = (rz >= 90) & (rz < 100)
        e = np.abs(re[k]); x = rx0[k]
        print(tag[-14:], 'built' if built else 'exact', 'n', k.sum(), 'n<=1', (e <= 1).sum(),
              'near-threshold:', [(round(float(a), 3), float(b), float(z)) for a, b, z in sorted(zip(e, x, rz[k]))[34:39]])
