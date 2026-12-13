"""M16 Fusion export: per-tooth fit-point spacing by true curve length (steep narrow-groove walls get points) vs fixed t."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m16_dipcheck import M, T7, gm, spl
TRUE = None
p1, p2 = T7[:, :, 0], T7[:, :, 5]; un = T7[:, :, 6] - 0.5 * (p1 + p2); un /= np.linalg.norm(un, axis=-1, keepdims=True)
f = M.field(); nrm = (T7[:, :, 6] - 0.5 * (p1 + p2)) * f['profile'].get('Hrel', 1.0)
ev = lambda T: p1[:, :, None] + M.remap(T, gm)[..., None] * (p2 - p1)[:, :, None] + M.smooth_h(T)[..., None] * nrm[:, :, None]
td = np.broadcast_to(np.linspace(0, 1, 2001), T7.shape[:2] + (2001,)); D = ev(td); TRUE = D   # dense true curve (241 samples were too coarse: their gaps dominated the error)
L = np.concatenate([np.zeros(D.shape[:2] + (1,)), np.cumsum(np.linalg.norm(np.diff(D, axis=2), axis=-1), -1)], -1)


def per_tooth_t(n, mix):
    u = np.linspace(0, 1, n + 1); T = np.empty(D.shape[:2] + (n + 1,))
    for i in range(D.shape[0]):
        for k in range(D.shape[1]):
            T[i, k] = mix * np.interp(u * L[i, k, -1], L[i, k], td[0, 0]) + (1 - mix) * u
    return T


for n, mix in [tuple(float(x) for x in a.split(',')) for a in (sys.argv[1:] or ['14,0.5', '14,1', '18,0.7', '18,1'])]:
    XY = ev(per_tooth_t(int(n), mix)); sp = spl(XY, 600)
    d = np.array([[np.min(np.linalg.norm(sp[i, k, ::2, None] - TRUE[i, k][None], axis=-1), 1).max() for k in range(XY.shape[1])] for i in range(XY.shape[0])])
    y = np.sum((sp - p1[:, :, None]) * un[:, :, None], -1)
    print(f'NPT {int(n)} mix {mix}: spline vs true max {d.max()*1000:.0f} um, p99 {np.percentile(d,99)*1000:.0f}, median {np.median(d)*1000:.1f}; '
          f'below chord {-y.min()*1000:.0f} um; min spacing {np.linalg.norm(np.diff(XY,axis=2),axis=-1).min():.3f} mm', flush=True)
