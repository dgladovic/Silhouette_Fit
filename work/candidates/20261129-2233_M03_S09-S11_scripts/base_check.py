import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ext2, numpy as np, score as SC
def tworib(res):
    rz, re, rx0 = res['rib']; m = (rz >= 80) & (rz < 110)
    return {x: float(np.abs(re[m & np.isclose(rx0, x, atol=0.2)]).mean()) for x in (0.1, 20.0)}
ref = json.load(open(os.path.join(ext2.ROOT, 'work/probes/rib_check/M03_rescored_after_cut.json')))
for pl in ('angle_half', 'arc'):
    m = ext2.Ext(['c'], pl); r = SC.evaluate(m.sh0, m.SETTINGS, built=True, camera=m.cam)
    print(pl, r['tot']['front_pass'], r['tot']['v34_pass'], round(r['tot']['rib_mean'], 3), tworib(r))
    print('  ', ' '.join(f"{s['id']}:{'P' if s['pass_front'] else 'F'}{s['sil_bias']:+.2f}/{s['rib_mean']:.2f}/{s['v34_mean']:.2f}" for s in r['seg']))
print('ref', ref['tot']['front_pass'], ref['tot']['v34_pass'], ' '.join(f"{s['id']}:{'P' if s['pass_front'] else 'F'}{s['sil_bias']:+.2f}/{s['rib_mean']:.2f}/{s['v34_mean']:.2f}" for s in ref['seg']))
