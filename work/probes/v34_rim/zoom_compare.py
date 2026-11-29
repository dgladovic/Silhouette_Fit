import json, numpy as np, cv2, os
from common import *
sh = model.shape(P_E0)
cam2 = json.load(open(r'..\..\candidates\20261130-0018_M11_v34_camera-coarse\candidate.json'))['camera']
ims = []
for cam, lab in ((CAM_E0, 'E0 camera (az 59.99, cy 535.55, invD 5.6e-4)'), (cam2, 'coarse refit (az 60.95, cy 533.45, invD 6.5e-4)')):
    PL.overlay_v34(sh, ST, cam, 'tmp.png', True, '')
    im = cv2.imread('tmp.png')[420:600, 60:700]
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.putText(im, 'M11 E0 shape, ' + lab, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    ims.append(im)
cv2.imwrite('zoom_rim_E0_vs_coarse_camera.png', np.vstack(ims)); os.remove('tmp.png')
# residual vs z for both
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P3 = SC.points3d(sh, ST, True); n = len(V['rows'])
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
for a, cam, lab in zip(ax, (CAM_E0, cam2), ('E0 camera', 'coarse camera refit')):
    r, vz = SC.v34_residual(P3, cam)
    a.scatter(vz[:n], r[:n], s=9, label='left'); a.scatter(vz[n:], r[n:], s=9, label='right')
    a.axhspan(-0.75, 0.75, color='g', alpha=.08); a.axhline(0, c='k', lw=.6); a.set_title(f'M11 E0 shape, {lab}: 3/4 residual vs z')
    a.set_xlabel('z (mm)'); a.legend()
ax[0].set_ylabel('mm (+ = model sticks out)')
fig.tight_layout(); fig.savefig('residual_vs_z_E0_vs_coarse.png', dpi=110)
