"""Line count first: contour lines only where the hidden jump is large (ds_thr rib, dz_thr mm); pen rule 1.46 on grooves."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
e = json.load(open(sys.argv[1])); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
for view in ('front', 'v34'):
    V, D, th = IF.views()[view]; pr = IF.prof(g, GW=GW); T7 = IF.teeth(F, e['d34'] if view == 'v34' else 0.0)
    Rc = RD.render(IF.SH, IF.ST, view, IF.cam, dict(pr, contours=False), V=V, teeth=T7)
    cr = LC.merge_rows(Rc['inner_img'].astype(bool), 1.46 / V['mm_per_px'])
    for thr in (0.35, 0.5, 0.7, 1.0, 1.5, 3.0):
        Rr = RD.render(IF.SH, IF.ST, view, IF.cam, dict(pr, ds_thr=thr), V=V, teeth=T7)
        co = Rr['inner_img'].astype(bool) & ~Rc['inner_img'].astype(bool); outl = Rr['lines_img'].astype(bool) & ~Rr['inner_img'].astype(bool)
        keep = cr | co; R2 = dict(Rr, inner_img=keep, lines_img=keep | outl); m = RD.metric(R2, D, th)
        if view == 'front':
            c = LC.gate(R2, D, V)
            print(f"front ds_thr {thr:4.2f}: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | F1 {m['f1']:.1f}  rows ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
        else:
            print(f"3/4   ds_thr {thr:4.2f}: F1 {m['f1']:.1f}", flush=True)
