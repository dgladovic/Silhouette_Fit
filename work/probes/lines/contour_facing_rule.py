"""Contour rule by facing: draw an occlusion line only where the occluding surface faces the viewer less than f0
(and its hidden jump >= jmin). Groove lines: pen rule 1.46 mm. Line count FIRST."""
import numpy as np, warnings
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC, contour_rule as CR
vd = CR.views_data('icp_field_pen146.json'); FA = {v: np.load(f'contour_facing_{v}.npy') for v in vd}
for f0, jmin in [(9, 0.0), (0.4, 0.0), (0.5, 0.0), (0.6, 0.0), (0.65, 0.0), (0.7, 0.0), (0.75, 0.0), (0.6, 0.5), (0.7, 0.5)]:
    res = {}
    for view, (V, D, th, Rr, cr, outl, (yy, xx, J, pos)) in vd.items():
        k = (np.nan_to_num(FA[view], nan=0.0) < f0) & (J >= jmin)
        co = np.zeros_like(cr); co[yy[k], xx[k]] = True; keep = cr | co; R2 = dict(Rr, inner_img=keep, lines_img=keep | outl)
        res[view] = RD.metric(R2, D, th)
        if view == 'front': res['count'] = LC.gate(R2, D, V); res['f03'] = RD.metric(R2, D, 0.3)
    c = res['count']
    print(f"facing < {f0:4.2f} jump >= {jmin:.1f}: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | front F1 {res['front']['f1']:.1f} @0.3 {res['f03']['f1']:.1f} | 3/4 {res['v34']['f1']:.1f}"
          f"   rows ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
