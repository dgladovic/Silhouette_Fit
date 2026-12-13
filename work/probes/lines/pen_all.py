"""Pen rule variants on a fitted field: merge groove lines only (A) or ALL lines incl. contours (B), several pen widths.
Line count FIRST, then F1."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
e = json.load(open(sys.argv[1])); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
V, D, th = IF.views()['front']; pr = IF.prof(g, GW=GW); T7 = IF.teeth(F, 0.0)
Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, pr, V=V, teeth=T7)
Rc = RD.render(IF.SH, IF.ST, 'front', IF.cam, dict(pr, contours=False), V=V, teeth=T7)
cr = Rc['inner_img'].astype(bool); co = Rr['inner_img'].astype(bool) & ~cr; outl = Rr['lines_img'].astype(bool) & ~Rr['inner_img'].astype(bool)
for mode in ('A grooves', 'B all'):
    for mm in (1.0, 1.46, 1.75, 2.0):
        d = mm / V['mm_per_px']
        keep = (LC.merge_rows(cr, d) | co) if mode[0] == 'A' else LC.merge_rows(cr | co, d)
        R2 = dict(Rr, inner_img=keep, lines_img=keep | outl); m = RD.metric(R2, D, 0.5); c = LC.gate(R2, D, V)
        print(f"{mode:9s} pen {mm:.2f} mm: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | F1 {m['f1']:.1f}   rows ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
