"""Groove width at the bottom / top: scale the GW field knots at z <= ZLO (bottom) or z >= ZHI (top) by a factor; line count,
match and F1 per segment (env ICP_PEN_MM / ICP_FACING)."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
import eval_field as EF, icp_field as IF
e = json.load(open(sys.argv[1])); F, GW0 = np.array(e['F']), np.array(e['GW'])
print("start GW median per z knot:", ' '.join(f"{np.median(GW0[:, j]):.2f}" for j in range(len(IF.ZK))))
for zone, sel in (('bottom z<=50', IF.ZK <= 50), ('top z>=160', IF.ZK >= 160)):
    for f in (0.6, 0.8, 1.0, 1.25, 1.5):
        GW = GW0.copy(); GW[:, sel] = np.clip(GW[:, sel] * f, *IF.GWLIM)
        r = EF.evaluate(F, GW, e['g'], e['d34']); seg = r['match']['seg']; cs = [s[3] for s in r['count']['seg']]
        idx = range(0, 6) if zone.startswith('bottom') else range(14, 19)
        print(f"{zone} x{f:4.2f}: match {r['match']['total']:.1f} F1 {r['f1']:.1f} count {r['count']['within1']:.0f} | match seg " +
              ' '.join(f"S{i+1:02d} {seg[i]:.0f}" for i in idx) + " | count " + ' '.join(f"{cs[i]:.0f}" for i in idx), flush=True)
