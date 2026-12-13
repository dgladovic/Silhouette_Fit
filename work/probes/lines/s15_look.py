import os, sys, json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
V, D, th = IF.views()['front']; pr = IF.prof(g, GW=GW); T7 = IF.teeth(F, 0.0)
Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, pr, V=V, teeth=T7)
Rc = RD.render(IF.SH, IF.ST, 'front', IF.cam, dict(pr, contours=False), V=V, teeth=T7)
cr = LC.merge_rows(Rc['inner_img'].astype(bool), 1.46 / V['mm_per_px']); co = Rr['inner_img'].astype(bool) & ~Rc['inner_img'].astype(bool)
H, W = D['dark'].shape; zr = V['z_of_row'](np.arange(H))
rows = np.nonzero((zr >= 143) & (zr < 147))[0]; r0, r1 = rows.min(), rows.max()
c = np.nonzero(D['mask'][(r0 + r1) // 2])[0]; a, b = c.min() + 6, c.max() - 6; mid, hw = (a + b) // 2, (b - a) // 2
lo, hi = mid - int(0.7 * hw), mid + int(0.7 * hw)
r = (r0 + r1) // 2
def pos(img): 
    idx = np.nonzero(img[r, lo:hi])[0]; br = np.nonzero(np.diff(idx) > 4)[0]; return np.round(0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])).astype(int)
pd, pc, po = pos(D['dark']), pos(cr), pos(co)
print("row z", zr[r].round(1), " drawn", len(pd), " groove", len(pc), " contour", len(po))
print("drawn  :", pd.tolist()); print("groove :", pc.tolist()); print("contour:", po.tolist())
sb = Rr['sbuf'][r * RD.K, lo * RD.K:hi * RD.K:RD.K]; print("rib coordinate every 40 px:", np.round(sb[::40], 2).tolist())
