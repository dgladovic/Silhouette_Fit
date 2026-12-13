"""Evaluate a field json the M15b way (cubic field, smooth tooth; ICP_PEN_MM from the environment). FIRST: line count and line
match (front), then F1 front @0.5 / @0.3 and 3/4."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD, line_count as LC


def evaluate(F, GW, g, d34):
    Rf, mf = IF.run_view('front', F, g, d34, GW); _, m3 = IF.run_view('v34', F, g, d34, GW)
    V, D, _ = IF.views()['front']
    return dict(count=mf['count'], match=LC.match(Rf, D, V), f1=mf['f1'], f03=RD.metric(Rf, D, 0.3)['f1'], v34=m3['f1'], seg=mf['seg'], v34seg=m3['seg'])


def show(name, r):
    c, m = r['count'], r['match']
    print(f"{name}: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | MATCH {m['total']:4.1f} % | front F1 {r['f1']:.1f} @0.3 {r['f03']:.1f} | 3/4 {r['v34']:.1f}")
    print("   match % / seg: " + ' '.join(f"{v:.0f}" for v in m['seg']))
    print("   count ok/seg:  " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)


if __name__ == '__main__':
    for fn in sys.argv[1:]:
        e = json.load(open(fn)); show(f"{fn} (pen {os.environ.get('ICP_PEN_MM', 0)})", evaluate(np.array(e['F']), np.array(e['GW']), e['g'], e['d34']))
