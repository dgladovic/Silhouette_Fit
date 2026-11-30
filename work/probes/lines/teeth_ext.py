"""Extension tooth layout for the line fit (step 2): N full teeth per quarter on a periodic layout coordinate g,
slot k = [(k + phase)/N, (k + 1 + phase)/N] (in quarters), so the pattern can start anywhere.
  dist  'param' : M11's NURBS parameter u      'angle' : uniform angle      'arc' : uniform arc length
        'mix'   : theta = (1-beta)*arc + beta*angle (beta may go outside 0..1)
  H     apex height (mm, along the chord normal)      skew  apex position along the chord: 0.5 + skew
Points are computed at the model's section heights and lofted (cubic spline in z), like the kernel."""
import numpy as np
from scipy.interpolate import CubicSpline
import geometry as G
from bases import TH


DRIFT_Z = [0.0, 63.333, 126.667, 190.0]


def spacing_map(warp):
    """warp = (c1, s1, c2, s2): rib density around the lobe exp(c1 cos2πw + s1 sin2πw + c2 cos4πw + s2 sin4πw);
    returns w -> w' (monotone, 0 -> 0, 1 -> 1). Ribs are narrow where the density is high."""
    W = np.linspace(0, 1, 801)
    a = list(warp) + [0.0] * (6 - len(warp))                     # (c1, s1, c2, s2[, c3, s3])
    dens = np.exp(sum(a[2 * k] * np.cos(2 * np.pi * (k + 1) * W) + a[2 * k + 1] * np.sin(2 * np.pi * (k + 1) * W) for k in range(3)))
    cum = np.r_[0.0, np.cumsum((dens[1:] + dens[:-1]) / 2)]; cum /= cum[-1]
    return lambda w: np.interp(w, cum, W)        # equal steps in rib count -> positions where the density puts them


def make(shape, st, N=23, phase=0.0, dist='param', beta=0.0, H=2.0, skew=0.0, drift=None, gamma=0.0, warp=None):
    """drift: rib phase change (in ribs) at DRIFT_Z (Catmull-Rom): the ribs turn relative to the lobes."""
    import curves as C
    zs = G.section_heights(shape, st)
    tb = G.Tables(shape, zs)
    uth = shape.uth(zs) if hasattr(shape, 'uth') else None
    if uth is not None and uth.shape[0] == 1:
        uth = np.broadcast_to(uth, (len(zs), uth.shape[1]))
    u6 = np.linspace(0, 1, 6)
    ph_z = phase + (C.catmull_keys(DRIFT_Z, drift, zs) if drift is not None else np.zeros(len(zs)))
    SPMAP = spacing_map(warp) if warp is not None else None
    Hz = (C.catmull_keys(DRIFT_Z, list(H), zs) if np.ndim(H) else np.full(len(zs), float(H)))   # H(z): 4 knots or constant
    out = []
    for i in range(len(zs)):
        g = (np.arange(4 * N + 1) + ph_z[i]) / N                    # slot edges in quarters (4N teeth around)
        G6 = g[:-1, None] + (g[1:] - g[:-1])[:, None] * u6[None, :]
        q = np.floor(G6); w = G6 - q
        if gamma:                                                     # width warp: ribs wider at the tip (gamma > 0) or crease
            w = np.clip(w + gamma * np.sin(2 * np.pi * w) / (2 * np.pi), 0.0, 1.0)
        if warp is not None:                                          # step 7: rib-spacing profile around the lobe
            w = SPMAP(w)
        S = tb.S[i]; rho = tb.rho[i]
        th_arc = np.interp(w * S[-1], S, TH)
        th_ang = w * (np.pi / 2)
        if dist == 'param':
            U = np.linspace(0, 1, uth.shape[1]); th = np.interp(w, U, uth[i])
        elif dist == 'angle':
            th = th_ang
        elif dist == 'arc':
            th = th_arc
        else:
            th = np.clip((1 - beta) * th_arc + beta * th_ang, 0, np.pi / 2)
        rr = tb.r0[i] * np.interp(th, TH, rho)
        a = th + q * (np.pi / 2) + np.radians(tb.rot[i])
        P = np.stack([rr * np.cos(a), rr * np.sin(a)], -1)          # (4N, 6, 2)
        d = P[:, -1] - P[:, 0]; L = np.linalg.norm(d, axis=1, keepdims=True); d = d / L
        apex = P[:, 0] + (0.5 + skew) * (P[:, -1] - P[:, 0]) + Hz[i] * np.stack([d[:, 1], -d[:, 0]], -1)
        out.append(np.concatenate([P, apex[:, None]], 1))
    out = np.array(out)                                             # (nsec, 4N, 7, 2)
    f = CubicSpline(zs, out, axis=0)
    return lambda Z: f(np.clip(Z, zs[0], zs[-1]))
