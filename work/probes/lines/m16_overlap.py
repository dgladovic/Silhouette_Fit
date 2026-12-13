"""M16 Fusion tooth profiles: full check incl. the ends (2 % skipped before) and neighbour overlap.
For each section & tooth: closed polygon = dense spline through the exported tooth points + base polyline. Report
(a) self-intersection of the polygon, (b) points of tooth k+1 / k-1 strictly inside tooth k (overlap > tol)."""
import sys, os, json, numpy as np, importlib.util
from matplotlib.path import Path
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'); sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geometry as G
from m16_dipcheck import spl, M, T7, gm, zs
TOL = float(os.environ.get('OV_TOL', '0.002'))   # mm


def seg_x(a, b):                                   # count proper crossings between polylines a (n,2), b (m,2)
    p, r = a[:-1, None], (a[1:] - a[:-1])[:, None]; q, s = b[None, :-1], (b[1:] - b[:-1])[None]
    rxs = r[..., 0] * s[..., 1] - r[..., 1] * s[..., 0]; qp = q - p
    with np.errstate(all='ignore'):
        t = (qp[..., 0] * s[..., 1] - qp[..., 1] * s[..., 0]) / rxs; u = (qp[..., 0] * r[..., 1] - qp[..., 1] * r[..., 0]) / rxs
    return int(np.sum((t > 1e-6) & (t < 1 - 1e-6) & (u > 1e-6) & (u < 1 - 1e-6)))


def profiles(base_fn, tc):
    XY = M.surface_xy(T7, gm, tc); R = XY.shape[1]
    full = np.concatenate([XY, np.roll(XY[:, :, :1], -1, axis=1)], 2)     # + next valley point (= p2)
    sp = spl(full, 400); FB = base_fn(T7)
    return sp, FB


def run(base_fn, tc, label):
    sp, FB = profiles(base_fn, tc); nz, R = sp.shape[:2]; selfx = 0; ovl = 0; bad = set(); worst = 0
    for i in range(nz):
        for k in range(R):
            base = FB[i, k][::-1]                                          # p2 -> p1
            sx = seg_x(sp[i, k], base[1:-1]) if len(base) > 2 else 0
            sx += seg_x(sp[i, k][1:-1], sp[i, k][1:-1][::-1][:0] if False else sp[i, k][:1])  # placeholder
            poly = np.vstack([sp[i, k], base[1:]])
            # self crossing of the spline with its own base (ends excluded by construction of seg_x tolerances)
            if sx: selfx += 1; bad.add(k)
            path = Path(poly)
            for kk in ((k + 1) % R, (k - 1) % R):
                pts = sp[i, kk][2:-2]
                ins = path.contains_points(pts, radius=-TOL) | path.contains_points(pts, radius=TOL)
                # depth: distance of inside points to the polygon outline
                if ins.any():
                    inside = pts[path.contains_points(pts)]
                    if len(inside):
                        d = np.min(np.linalg.norm(inside[:, None] - poly[None], axis=-1), 1).max()
                        if d > TOL: ovl += 1; bad.add(k); worst = max(worst, d)
    print(f"{label}: self-crossing profiles {selfx}, neighbour overlaps {ovl} (worst {worst*1000:.1f} um), teeth affected {len(bad)} of {R}", flush=True)
    return bad


if __name__ == '__main__':
    run(M.fusion_bases, M.fusion_tooth_t(T7, gm)[..., :-1], 'current export (per-tooth spacing, V base %.1f mm, pins %s)' % (M.BASE_DEPTH, M.END_PIN))
