"""Calibrate a perspective camera for reference/2.webp (product photo, alpha silhouette) by fitting the model outline
(M14 shape, all teeth, as built) to the photo silhouette per image row. Camera = score.project parametrisation
[az, el, s, cx, cy, invD, mirror] (az also sets the lamp's rotation about its axis = lobe phase)."""
import os, sys, json, time, numpy as np, cv2, warnings
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); LN = os.path.join(HERE, '..', 'lines'); sys.path.insert(0, LN)
from scipy.optimize import least_squares
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'models', '_common'))
import geometry as G, score as SC
from scan_rounded import SH, ST
PHOTO = os.path.join(HERE, '..', '..', '..', 'reference', '2.webp')
im = cv2.imread(PHOTO, cv2.IMREAD_UNCHANGED); M = im[..., 3] > 128; Hh, Ww = M.shape
R0, R1 = 315, 1140                                           # shade rows (above the bottom-rim / base overlap)
rows = np.arange(R0, R1 + 1)
PL = np.array([np.nonzero(M[r])[0].min() for r in rows], float); PR = np.array([np.nonzero(M[r])[0].max() for r in rows], float)


def pts(Z):
    Q = G.points(SH, Z, ST, True); A = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1)
    zz = np.broadcast_to(Z[:, None, None], A.shape[:3])
    return np.concatenate([A, zz[..., None]], -1).reshape(-1, 3)


P3 = pts(np.arange(0.0, 190.01, 0.5))


def edges(cam, P=P3):
    uv = SC.project(P, cam); r = np.round(uv[:, 1]).astype(int) - R0; ok = (r >= 0) & (r < len(rows))
    L = np.full(len(rows), np.inf); Rt = np.full(len(rows), -np.inf)
    np.minimum.at(L, r[ok], uv[ok, 0]); np.maximum.at(Rt, r[ok], uv[ok, 0])
    return L, Rt


def resid(x, mir):
    cam = list(x) + [mir]; L, Rt = edges(cam)
    rl = np.where(np.isfinite(L), PL - L, 40.0); rr = np.where(np.isfinite(Rt), Rt - PR, 40.0)
    return np.r_[rl, rr]


if __name__ == '__main__':
    t0 = time.time(); best = None
    for mir in (1.0, -1.0):
        for az in range(0, 90, 10):
            for el in (15.0, 25.0):
                x0 = [az, el, 4.3, 670.0, 1120.0, 2e-4]
                r = least_squares(resid, x0, args=(mir,), diff_step=[1e-3, 1e-3, 1e-3, 1e-4, 1e-4, 1e-2], max_nfev=200,
                                  bounds=([-360, -10, 2, 400, 900, 0], [360, 60, 7, 950, 1400, 3e-3]))
                m = np.abs(r.fun).mean()
                if best is None or m < best[0]: best = (m, list(r.x) + [mir])
                print(f"mir {mir:+.0f} az0 {az:3d} el0 {el:.0f}: mean |res| {m:6.2f} px  cam {np.round(r.x, 4).tolist()}", flush=True)
    m, cam = best
    res = resid(cam[:6], cam[6]); n = len(rows)
    print(f"\nBEST mean |res| {m:.2f} px = {m / cam[2]:.3f} mm; cam {cam}  ({time.time() - t0:.0f} s)")
    json.dump(dict(photo='reference/2.webp', cam=cam, rows=[R0, R1], mean_px=m, mean_mm=m / cam[2]), open(os.path.join(HERE, 'camera_2.json'), 'w'), indent=1)
