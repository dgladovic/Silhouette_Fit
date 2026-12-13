"""M16 Fusion profile check: does the spline through the exported tooth points stay outside the base spline (no self-crossing
profile), and how far is it from the true smooth tooth? Every tooth of every section (chord-local coordinates, vectorised)."""
import sys, os, json, numpy as np, importlib.util
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'); sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
from scipy.interpolate import CubicSpline
import geometry as G
s = importlib.util.spec_from_file_location('m16', os.path.join(ROOT, 'models', 'M16_smooth_groove', 'model.py')); M = importlib.util.module_from_spec(s); s.loader.exec_module(M)
p = np.asarray(json.load(open(os.path.join(ROOT, 'models', 'M16_smooth_groove', 'E0_fit', 'params.json')))['values']); sh = M.shape(p)
zs = np.asarray(G.section_heights(sh, M.SETTINGS)); T7, gm = M.design_teeth(sh, zs)


def spl(P, n):                                                   # (..., m, 2) chord-length cubic spline -> (..., n, 2)
    d = np.concatenate([np.zeros(P.shape[:-2] + (1,)), np.cumsum(np.linalg.norm(np.diff(P, axis=-2), axis=-1), -1)], -1)
    d = d / d[..., -1:]; flat = P.reshape(-1, P.shape[-2], 2); df = d.reshape(-1, P.shape[-2]); out = np.empty((flat.shape[0], n, 2))
    u = np.linspace(0, 1, n)
    for i in range(flat.shape[0]): out[i] = CubicSpline(df[i], flat[i], axis=0)(u)
    return out.reshape(P.shape[:-2] + (n, 2))


def check(npt, aspect):
    tc = M.fusion_t(npt, aspect); XY = M.surface_xy(T7, gm, tc); TRUE = M.surface_xy(T7, gm, np.linspace(0, 1, 121))
    FB = M.fusion_bases(T7); ub = np.linspace(0, 5, 301); jj = np.minimum(np.floor(ub).astype(int), 4); fr = (ub - jj)[None, None, :, None]
    b = FB[:, :, jj] * (1 - fr) + FB[:, :, jj + 1] * fr; sp = spl(XY, 300)   # Fusion base = straight segments
    B0, B5 = T7[:, :, 0], T7[:, :, 5]; e = (B5 - B0) / np.linalg.norm(B5 - B0, axis=-1, keepdims=True); nrm = np.stack([e[..., 1], -e[..., 0]], -1)
    up = np.sign(np.sum((T7[:, :, 6] - 0.5 * (B0 + B5)) * nrm, -1, keepdims=True)); nrm = nrm * up
    loc = lambda P: (np.sum((P - B0[:, :, None]) * e[:, :, None], -1), np.sum((P - B0[:, :, None]) * nrm[:, :, None], -1))
    xb, yb = loc(b); xs, ys = loc(sp); L = np.sum((B5 - B0) * e, -1)
    mins = np.full(xb.shape[:2], np.inf)
    for i in range(xb.shape[0]):
        for k in range(xb.shape[1]):
            o = np.argsort(xb[i, k]); m = (xs[i, k] > 0.02 * L[i, k]) & (xs[i, k] < 0.98 * L[i, k])
            mins[i, k] = np.min(ys[i, k][m] - np.interp(xs[i, k][m], xb[i, k][o], yb[i, k][o]))
    xt, yt = loc(TRUE); dev = np.abs(ys[..., ::3] - np.array([[np.interp(xs[i, k, ::3], xt[i, k], yt[i, k]) for k in range(xs.shape[1])] for i in range(xs.shape[0])]))
    print(f"NPT {npt:2d} aspect {aspect}: profiles crossing their base {int((mins < 0).sum())} of {mins.size}, smallest clearance {mins.min()*1000:6.1f} um, "
          f"spline vs true tooth max {dev.max()*1000:.0f} um (median {np.median(dev.max(-1))*1000:.0f})", flush=True)
    return mins


if __name__ == '__main__':
    for a in sys.argv[1:] or ['10,0.3', '12,0.3', '14,0.3', '12,0.6']:
        n, asp = a.split(','); check(int(n), float(asp))
