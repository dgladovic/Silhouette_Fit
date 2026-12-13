"""Step 1 (line count first): which model contour (occlusion) lines does the artist draw? Every contour pixel that is not
near a groove line (> 0.7 mm) is labelled 'drawn' (dark drawn pixel within 0.5 mm) or 'not drawn', with its features:
hidden jump (ribs hidden behind it), height z, position across the row (0 centre .. 1 silhouette), line direction,
component length. Front view, layout icp_field_pen146.json."""
import os, sys, json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
V, D, th = IF.views()['front']; pr = IF.prof(g, GW=GW); T7 = IF.teeth(F, 0.0); K = RD.K; mm = V['mm_per_px']
Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, pr, V=V, teeth=T7)
Rc = RD.render(IF.SH, IF.ST, 'front', IF.cam, dict(pr, contours=False), V=V, teeth=T7)
cr = Rc['inner_img'].astype(bool); co = Rr['inner_img'].astype(bool) & ~cr
dcr = cv2.distanceTransform((~cr).astype(np.uint8), cv2.DIST_L2, 3) * mm
ddr = cv2.distanceTransform((~D['dark']).astype(np.uint8), cv2.DIST_L2, 3) * mm
iso = co & (dcr > 0.7)
n, lab, st, _ = cv2.connectedComponentsWithStats(iso.astype(np.uint8), connectivity=8)
yy, xx = np.nonzero(iso); sb = Rr['sbuf']; H, W = iso.shape
def jump(y, x):
    blk = sb[y * K:(y + 1) * K + K, max(x * K - K, 0):x * K + 2 * K].astype(float); v = blk[np.isfinite(blk)]
    if len(v) < 2: return np.nan
    d = v.max() - v.min(); return min(d, 92 - d)
J = np.array([jump(y, x) for y, x in zip(yy, xx)])
z = V['z_of_row'](yy)
pos = np.full(len(yy), np.nan)
for i, (y, x) in enumerate(zip(yy, xx)):
    c = np.nonzero(D['mask'][y])[0]
    if len(c): pos[i] = abs(x - 0.5 * (c.min() + c.max())) / max(0.5 * (c.max() - c.min()), 1)
gy, gx = np.gradient(cv2.GaussianBlur(iso.astype(np.float32), (7, 7), 2))
ang = np.degrees(np.arctan2(gy[yy, xx], gx[yy, xx])) % 180
L_ = st[lab[yy, xx], cv2.CC_STAT_AREA] * mm
drawn = ddr[yy, xx] <= 0.5
print(f"isolated contour pixels: {len(yy)}, drawn {drawn.mean()*100:.0f} %")
def tab(name, v, edges):
    print(f"\n{name}:")
    for a, b in zip(edges[:-1], edges[1:]):
        m = (v >= a) & (v < b)
        if m.sum() > 30: print(f"  {a:7.2f} .. {b:7.2f}: n {m.sum():5d}  drawn {drawn[m].mean()*100:4.0f} %")
tab('hidden jump (ribs)', J, [0, 0.5, 0.75, 1, 1.5, 2, 3, 5, 10, 50])
tab('height z (mm)', z, np.arange(0, 200, 10))
tab('position across row (0 centre, 1 silhouette)', pos, [0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01])
tab('component length (mm)', L_, [0, 1, 2, 4, 8, 16, 32, 1000])
np.savez('contour_study.npz', J=J, z=z, pos=pos, L=L_, drawn=drawn, ang=ang)
