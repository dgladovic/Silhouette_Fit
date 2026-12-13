"""Evaluate fitted field json(s) as M15b would be built: cubic field, smooth tooth, as built; line scores + smoothness."""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
import smooth_scan as SS
if __name__ == '__main__':
    S = SS.setup(); B = S['B']
    for fn in sys.argv[1:]:
        e = json.load(open(fn)); B.f['d34'] = e['d34']; B.f['g_ref'] = e['g']
        o = SS.evaluate(np.array(e['F']), np.array(e['GW']), e.get('interp', 'bilinear') == 'cubic', e.get('sigma', 0.06) or 0.06)
        print(SS.line(fn.replace('icp_field', '').replace('.json', ''), o))
        print("   front seg:", ' '.join(f"{s:.0f}" for s in o['front']['seg']), " | 3/4 seg:", ' '.join(f"{s:.0f}" for s in o['v34']['seg']), flush=True)
