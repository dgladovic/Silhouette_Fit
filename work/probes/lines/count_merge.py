"""Line-count first check: does 'one line where a contour and a groove edge are close' fix the count? Contour pixels and
crease pixels rendered separately; a crease pixel within r px of a contour is dropped (the artist draws the contour)."""
import json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC, smooth_scan as SS
S = SS.setup(); B = S['B']; V, D, th = B.views()['front']
T7, gm = B.M.built_teeth(B.SH, B.Z, 0.0)
base = dict(g=B.f['g_ref'], hs=0.3, p=4.0, M=8, gmap=gm)
Rc = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=('shoulder',), contours=False), V=V, teeth=T7)
Ro = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=(), contours=True), V=V, teeth=T7)
Rall = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=('shoulder',), contours=True), V=V, teeth=T7)
cr, co = Rc['inner_img'].astype(bool), Ro['inner_img'].astype(bool)
dco = cv2.distanceTransform((~co).astype(np.uint8), cv2.DIST_L2, 3)
for r in (0, 3, 5, 8, 12):
    keep = co | (cr & (dco > r))
    R2 = dict(Rall); R2['inner_img'] = cv2.dilate(keep.astype(np.uint8), np.ones((1, 3), np.uint8)) > 0
    R3 = dict(Rall); R3['inner_img'] = keep; R3['lines_img'] = keep | (Rall['lines_img'] & ~Rall['inner_img'])
    m = RD.metric(R3, D, 0.5)
    print(f"r {r:2d} px ({r*V['mm_per_px']:.2f} mm): F1 {m['f1']:.1f} rec {m['recall']:.1f} prec {m['precision']:.1f} |", end=' ')
    LC.report('count', LC.check(R2, D, V, 0.7))
