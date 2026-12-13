import json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC, smooth_scan as SS
S = SS.setup(); B = S['B']; V, D, th = B.views()['front']
# drawn run lengths (line thickness, px) per row inside the central part
L_ = []
for r in range(0, D['dark'].shape[0], 5):
    row = D['dark'][r]; idx = np.nonzero(row)[0]
    if len(idx) < 2: continue
    br = np.nonzero(np.diff(idx) > 1)[0]; st = np.r_[idx[0], idx[br + 1]]; en = np.r_[idx[br], idx[-1]]
    L_ += list(en - st + 1)
L_ = np.array(L_); print("drawn run length px: pct 10,50,90:", np.percentile(L_, [10, 50, 90]))
T7, gm = B.M.built_teeth(B.SH, B.Z, 0.0)
for nm, pr in (('creases+contours', dict(g=B.f['g_ref'], hs=0.3, p=4.0, creases=('shoulder',), contours=True, M=8, gmap=gm)),
               ('creases only', dict(g=B.f['g_ref'], hs=0.3, p=4.0, creases=('shoulder',), contours=False, M=8, gmap=gm)),
               ('contours only', dict(g=B.f['g_ref'], hs=0.3, p=4.0, creases=(), contours=True, M=8, gmap=gm))):
    Rr = RD.render(B.SH, B.ST, 'front', B.cam, pr, V=V, teeth=T7)
    for dil in (1, 3):
        R2 = dict(Rr); R2['inner_img'] = cv2.dilate(Rr['inner_img'].astype(np.uint8), np.ones((1, dil), np.uint8)) > 0
        c = LC.check(R2, D, V, 0.7); print(f"M15 {nm:17s} model line width {dil}px:", end=' '); LC.report('', c)
