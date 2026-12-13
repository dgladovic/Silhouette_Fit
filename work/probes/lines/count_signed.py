import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
import eval_field as EF
e = json.load(open(sys.argv[1])); r = EF.evaluate(np.array(e['F']), np.array(e['GW']), e['g'], e['d34'])
c = r['count']
print(f"pen {os.environ.get('ICP_PEN_MM')} facing {os.environ.get('ICP_FACING')}: ok {c['within1']:.0f} %  match {r['match']['total']:.1f}  F1 {r['f1']:.1f}")
print("   signed diff/seg: " + ' '.join(f"{s[2]:+.1f}" for s in c['seg']))
print("   rows ok/seg:     " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
