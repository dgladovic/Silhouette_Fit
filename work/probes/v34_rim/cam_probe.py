"""Camera-only probe: refit all 6 camera params (incl. perspective) from several starts; is the rim failure a camera minimum?"""
import numpy as np, json
from common import *
sh = model.shape(P_E0); P3 = SC.points3d(sh, ST, True)
out = []
for el in (16, 22, 28):
    for inv in (0.0, 0.0006, 0.0015, 0.003):
        for daz in (-4, 0, 4):
            c0 = list(CAM_E0); c0[0] += daz; c0[1] = el; c0[5] = inv
            c = SC.fit_camera(P3, c0)
            r = SC.evaluate(sh, ST, built=True, camera=c, fit_cam=False)
            out.append((r['tot']['v34_mean'], r['tot']['v34_pass'], [(None if s["v34_mean"] is None else round(s["v34_mean"], 2)) for s in r['seg'][:4]], np.round(c[:6], 5).tolist()))
out.sort(key=lambda t: t[0])
for o in out[:8]: print(o)
# camera fitted with the rows of z < 30 weighted 3x (does a camera that favours the rim exist, and what does it cost above?)
from scipy.optimize import least_squares
def res(c):
    r, vz = SC.v34_residual(P3, list(c) + [1.0])
    w = np.where(vz < 30, 3.0, 1.0)
    return r * w
lb = [-np.inf]*5+[0.0]; ub=[np.inf]*5+[0.01]
x = least_squares(res, np.clip(CAM_E0[:6], np.array(lb)+1e-9, np.array(ub)-1e-9), bounds=(lb, ub), x_scale=[1,1,0.01,1,1,1e-4], diff_step=1e-4, max_nfev=300).x
r = SC.evaluate(sh, ST, built=True, camera=list(x)+[1.0], fit_cam=False)
print('rim-weighted camera', np.round(x,5), r['tot']['v34_pass'], [(None if s["v34_mean"] is None else round(s["v34_mean"],2)) for s in r['seg']])
