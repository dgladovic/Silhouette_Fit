"""Camera-only refit with a coarse finite-difference step (the 3/4 residual is piecewise constant in the camera:
rows are rounded, so score.fit_camera's diff_step 1e-4 sees a zero gradient and stops at its start)."""
import numpy as np, json
from scipy.optimize import least_squares
from common import *
sh = model.shape(P_E0); P3 = SC.points3d(sh, ST, True)
lb = np.array([-np.inf] * 5 + [0.0]); ub = np.array([np.inf] * 5 + [0.01])
def fitcam(c0, steps=(1e-2, 1e-3), loss='linear'):
    x = np.clip(np.asarray(c0[:6], float), lb + 1e-9, ub - 1e-9)
    for ds in steps:
        r = least_squares(lambda c: SC.v34_residual(P3, list(c) + [1.0])[0], x, bounds=(lb, ub), x_scale=[1, 1, 0.01, 1, 1, 1e-4],
                          diff_step=ds, max_nfev=300, loss=loss)
        x = r.x
    return list(map(float, x)) + [1.0]
res = {}
for name, c0 in (('E0 cam', CAM_E0), ('target camera.json', V['camera'])):
    for loss in ('linear', 'soft_l1'):
        c = fitcam(c0, loss=loss)
        r = SC.evaluate(sh, ST, built=True, camera=c, fit_cam=False)
        r2 = SC.evaluate(sh, ST, built=True, camera=c, fit_cam=True)   # what the standard evaluate does next
        print(name, loss, np.round(c[:6], 5), 'v34', r['tot']['v34_pass'], round(r['tot']['v34_mean'], 3),
              '| after std refit', r2['tot']['v34_pass'], round(r2['tot']['v34_mean'], 3), [round(s['v34_mean'], 2) for s in r['seg']])
        res[f'{name}|{loss}'] = dict(cam=c, v34_pass=r['tot']['v34_pass'], v34_mean=r['tot']['v34_mean'])
# E0 shape with the 'orient' candidate's camera (shape orient change only 0.02 deg)
c = json.load(open(r'c:\Users\Dimi\Desktop\Lamp_scripts\Silhouette_Fit\work\candidates\20261130-0012_M11_v34_orient\candidate.json'))['camera']
r = SC.evaluate(sh, ST, built=True, camera=c, fit_cam=False)
print('E0 shape + orient-cand camera', r['tot']['v34_pass'], round(r['tot']['v34_mean'], 3))
# sum of squares landscape along azimuth
for az in np.arange(59.0, 62.6, 0.25):
    cc = list(CAM_E0); cc[0] = az
    c = fitcam(cc, steps=(1e-3,))
    rr, _ = SC.v34_residual(P3, c)
    print(f'az start {az:.2f} -> az {c[0]:.3f}  mean|res| {np.abs(rr).mean():.4f}  ssq {np.sum(rr**2):.1f}')
json.dump(S.jsonable(res), open('cam_coarse.json', 'w'), indent=1)
