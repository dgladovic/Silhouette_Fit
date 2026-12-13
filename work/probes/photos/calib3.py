"""Camera calibration for reference/2.webp with a SMOOTH residual: per model height, the projected section's leftmost /
rightmost points (sub-pixel u, v) vs the photo silhouette edge interpolated at that v. Multi-start least squares, all 6
params, both mirrors."""
import os, json, time, numpy as np, warnings
warnings.filterwarnings('ignore')
from scipy.optimize import least_squares
import calib as C
Z = np.arange(0.0, 190.01, 1.0)
Q = C.G.points(C.SH, Z, C.ST, True); A = np.concatenate([Q @ C.G.QROT[q].T for q in range(4)], axis=1).reshape(len(Z), -1, 2)
P = np.concatenate([A, np.broadcast_to(Z[:, None, None], A.shape[:2] + (1,))], -1)        # (nz, M, 3)
rows = C.rows.astype(float)


def extremes(cam):
    uv = C.SC.project(P, cam)                                    # (nz, M, 2)
    il, ir = np.argmin(uv[..., 0], 1), np.argmax(uv[..., 0], 1); k = np.arange(len(Z))
    return uv[k, il], uv[k, ir]


def resid(x, mir, zmask=None):
    cam = list(x) + [mir]; l, r = extremes(cam)
    out = []
    for e, edge, sgn in ((l, C.PL, 1), (r, C.PR, -1)):
        inside = (e[:, 1] >= rows[0]) & (e[:, 1] <= rows[-1])
        d = np.where(inside, sgn * (np.interp(e[:, 1], rows, edge) - e[:, 0]), 30.0)     # + = model inside the photo edge
        out.append(d if zmask is None else d[zmask])
    # the shade's vertical extent must also match: top rim row and bottom of the side silhouette
    return np.concatenate(out)


if __name__ == '__main__':
    t0 = time.time(); best = None; zm = (Z >= 3) & (Z <= 187)
    for mir in (1.0, -1.0):
        for az in np.arange(0, 90, 7.5):
            for el in (8.0, 15.0, 22.0):
                r = least_squares(resid, [az, el, 4.3, 668, 1120, 2e-4], args=(mir, zm), x_scale=[5, 3, 0.1, 10, 10, 1e-4],
                                  bounds=([-30, -5, 3, 500, 950, 0], [120, 45, 6, 850, 1300, 3e-3]), max_nfev=400)
                m = np.abs(r.fun).mean()
                if best is None or m < best[0]: best = (m, list(r.x) + [mir])
    m, cam = best; res = resid(cam[:6], cam[6], zm); n = zm.sum()
    print(f"BEST mean |res| {m:.2f} px = {m / cam[2]:.3f} mm; cam {np.round(cam, 5).tolist()}  ({time.time()-t0:.0f} s)")
    zz = Z[zm]
    for a in range(0, 190, 10):
        k = (zz >= a) & (zz < a + 10)
        print(f"   S{a//10+1:02d}: left {np.mean(res[:n][k]) / cam[2]:+.2f} mm  right {np.mean(res[n:][k]) / cam[2]:+.2f} mm  (+ = model inside)")
    json.dump(dict(photo='reference/2.webp', cam=cam, mean_px=m, mean_mm=m / cam[2]), open(os.path.join(C.HERE, 'camera_2.json'), 'w'), indent=1)
