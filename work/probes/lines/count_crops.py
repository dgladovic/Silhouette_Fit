import numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
import rounded as RD, smooth_scan as SS
S = SS.setup(); B = S['B']; V, D, th = B.views()['front']
T7, gm = B.M.built_teeth(B.SH, B.Z, 0.0); base = dict(g=B.f['g_ref'], hs=0.3, p=4.0, M=8, gmap=gm)
cr = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=('shoulder',), contours=False), V=V, teeth=T7)['inner_img']
co = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=(), contours=True), V=V, teeth=T7)['inner_img']
H, W = D['dark'].shape; zr = V['z_of_row'](np.arange(H))
for z0, z1, nm in ((60, 70, 'S07'), (180, 190, 'S19'), (140, 150, 'S15')):
    rows = np.nonzero((zr >= z0) & (zr < z1))[0]; r0, r1 = rows.min(), rows.max()
    c = np.nonzero(D['mask'][(r0 + r1) // 2])[0]; mid = (c.min() + c.max()) // 2; hw = (c.max() - c.min()) // 2
    a, b = mid - int(0.35 * hw), mid + int(0.35 * hw)
    img = np.full((r1 - r0 + 1, b - a + 1, 3), 255, np.uint8)
    img[D['dark'][r0:r1 + 1, a:b + 1]] = (0, 0, 0)
    img[cr[r0:r1 + 1, a:b + 1].astype(bool)] = (0, 0, 255); img[co[r0:r1 + 1, a:b + 1].astype(bool)] = (255, 0, 0)
    img = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(f'count_{nm}.png', img[:, :img.shape[1] // 2]); print(nm, img.shape)
