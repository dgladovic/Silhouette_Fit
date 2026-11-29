import os, numpy as np, cv2
from common import *
OUT = os.path.dirname(os.path.abspath(__file__))
sh = model.shape(P_E0)
P3 = SC.points3d(sh, ST, True)
# 1) as saved camera (no refit)
r0 = SC.evaluate(sh, ST, built=True, camera=CAM_E0, fit_cam=False)
print('saved cam:', r0['tot']['v34_pass'], [round(s['v34_mean'],2) for s in r0['seg'][:5]])
res, vz = SC.v34_residual(P3, CAM_E0)
nr = len(V['rows'])
rl, rr = res[:nr], res[nr:]; zl, zr = vz[:nr], vz[nr:]
e = SC.v34_edges(P3, CAM_E0)
print('row  zL    resL   zR    resR   drawL drawR modelL modelR')
for i, r in enumerate(V['rows']):
    if r >= 440:
        print(f"{r:4d} {zl[i]:6.1f} {rl[i]:+6.2f} {zr[i]:6.1f} {rr[i]:+6.2f} {V['L'][i]:6.1f} {V['R'][i]:6.1f} {e['L'][0][i]:6.1f} {e['R'][0][i]:6.1f}")
np.save(os.path.join(OUT, 'e0_rows.npy'), np.c_[V['rows'], zl, rl, zr, rr])
# per-segment by side
for j in range(5):
    ml = (zl >= 10*j) & (zl < 10*j+10); mr = (zr >= 10*j) & (zr < 10*j+10)
    print(f"S{j+1:02d} L n={ml.sum()} mean={rl[ml].mean() if ml.any() else np.nan:+.2f} |.|={np.abs(rl[ml]).mean() if ml.any() else np.nan:.2f}"
          f"  R n={mr.sum()} mean={rr[mr].mean() if mr.any() else np.nan:+.2f} |.|={np.abs(rr[mr]).mean() if mr.any() else np.nan:.2f}")
# 2) camera refit (all 6)
cam2 = SC.fit_camera(P3, CAM_E0)
r2 = SC.evaluate(sh, ST, built=True, camera=cam2, fit_cam=False)
print('cam refit', np.round(cam2, 5), r2['tot']['v34_pass'], [round(s['v34_mean'],2) for s in r2['seg'][:5]])
# rim ellipse: project rim z=0 points and the bottom-most image row of the model
uv = SC.project(P3, CAM_E0)
print('model max row', uv[:,1].max(), 'drawing last row', V['rows'].max(), 'ROW_CUT', T.ROW_CUT)
z0 = P3[:,2] < 0.01
print('rim z=0 rows range', uv[z0,1].min(), uv[z0,1].max())
for zz in (0, 10, 20, 30):
    m = np.abs(P3[:,2]-zz) < 0.01
    print(f'z={zz}: rows {uv[m,1].min():.1f}..{uv[m,1].max():.1f}  cols {uv[m,0].min():.1f}..{uv[m,0].max():.1f}')
# plots
PL.overlay_v34(sh, ST, CAM_E0, os.path.join(OUT, 'overlay_v34_E0.png'), True, 'M11 E0')
img = cv2.imread(os.path.join(OUT, 'overlay_v34_E0.png'))
# draw rim ellipses z=0,10,20,30 in blue
for zz, colr in ((0,(200,0,0)),(10,(0,150,0)),(20,(200,0,200)),(30,(0,120,255))):
    m = np.abs(P3[:,2]-zz) < 0.01
    for u_, v_ in uv[m][::3]:
        cv2.circle(img, (int(u_), int(v_)), 0, colr, -1)
cv2.line(img, (0, T.ROW_CUT), (img.shape[1], T.ROW_CUT), (0,0,0), 1)
cv2.imwrite(os.path.join(OUT, 'overlay_v34_E0_ellipses.png'), img)
crop = img[420:640, :]
crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
cv2.imwrite(os.path.join(OUT, 'zoom_rim_E0.png'), crop)
