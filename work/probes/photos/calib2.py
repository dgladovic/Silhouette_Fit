"""Camera calibration for reference/2.webp, grid over (az, el, mirror) with (s, cx, cy, invD) solved per grid point on a light
point set, then a full refine (all 6 params, dense points, several diff steps)."""
import os, json, time, numpy as np, warnings
warnings.filterwarnings('ignore')
from scipy.optimize import least_squares
import calib as C


def pts_light():
    Z = np.arange(0.0, 190.01, 1.0); Q = C.G.points(C.SH, Z, C.ST, True)
    A = np.concatenate([Q @ C.G.QROT[q].T for q in range(4)], axis=1)[:, :, [0, 3, 6]]
    zz = np.broadcast_to(Z[:, None, None], A.shape[:3]); return np.concatenate([A, zz[..., None]], -1).reshape(-1, 3)


PL3 = pts_light()


def resid(x, fixed, P):
    cam = fixed(x); L, Rt = C.edges(cam, P)
    return np.r_[np.where(np.isfinite(L), C.PL - L, 40.0), np.where(np.isfinite(Rt), Rt - C.PR, 40.0)]


if __name__ == '__main__':
    t0 = time.time(); grid = []
    for mir in (1.0, -1.0):
        for az in np.arange(0, 90, 3.0):
            for el in np.arange(5, 36, 3.0):
                f = lambda x, az=az, el=el, mir=mir: [az, el, x[0], x[1], x[2], x[3], mir]
                r = least_squares(resid, [4.3, 670, 1120, 2e-4], args=(f, PL3), diff_step=[1e-3, 1e-4, 1e-4, 1e-2], max_nfev=60,
                                  bounds=([3, 500, 1000, 0], [6, 850, 1250, 3e-3]))
                grid.append((np.abs(r.fun).mean(), az, el, mir, list(r.x)))
    grid.sort(key=lambda g: g[0])
    print(f"grid done ({time.time()-t0:.0f} s); best 8:")
    for g in grid[:8]: print(f"  {g[0]:6.2f} px  az {g[1]:4.0f} el {g[2]:3.0f} mir {g[3]:+.0f}  s {g[4][0]:.3f} cx {g[4][1]:.1f} cy {g[4][2]:.1f} invD {g[4][3]:.5f}")
    best = None
    for m, az, el, mir, x in grid[:6]:
        for ds in (2e-3, 5e-3):
            f = lambda x, mir=mir: list(x) + [mir]
            r = least_squares(resid, [az, el] + x, args=(f, C.P3), diff_step=[ds, ds, 1e-3, 1e-4, 1e-4, 1e-2], max_nfev=300,
                              bounds=([-10, 0, 3, 500, 1000, 0], [100, 45, 6, 850, 1250, 3e-3]))
            mm = np.abs(r.fun).mean()
            if best is None or mm < best[0]: best = (mm, list(r.x) + [mir])
    mm, cam = best; res = resid(cam[:6], lambda x: list(x) + [cam[6]], C.P3); n = len(C.rows)
    print(f"REFINED: mean |res| {mm:.2f} px = {mm / cam[2]:.3f} mm, median {np.median(np.abs(res)):.2f} px; cam {np.round(cam, 5).tolist()}")
    # per-height residual: rows -> approx z via the camera (centre axis)
    zr = (cam[4] - C.rows) / (cam[2] * np.cos(np.radians(cam[1])))
    for a in range(0, 190, 20):
        k = (zr >= a) & (zr < a + 20)
        if k.any(): print(f"   z {a:3d}-{a+20:3d}: left {np.mean(np.abs(res[:n][k])) / cam[2]:.2f} mm  right {np.mean(np.abs(res[n:][k])) / cam[2]:.2f} mm")
    json.dump(dict(photo='reference/2.webp', cam=cam, rows=[int(C.R0), int(C.R1)], mean_px=mm, mean_mm=mm / cam[2],
                   grid_top=[(g[0], g[1], g[2], g[3]) for g in grid[:8]]), open(os.path.join(C.HERE, 'camera_2.json'), 'w'), indent=1)
    print(f"done in {time.time()-t0:.0f} s")
