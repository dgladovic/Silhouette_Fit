"""
M11 — Rhino / Grasshopper construction (docs/05_EXPERIMENTS.md §5.13).

Section: closed periodic uniform cubic B-spline (a NURBS with unit weights = Rhino's periodic curve from control
points) with 16 control points per turn, 4 per quarter, 4-fold symmetric and mirror-symmetric about 0° and 45°:
    tip side      θ = ±A            radius 1        (A fixed = 15.43°, fitted once to M03's custom spline)
    valley side   θ = 45° ± s(z)    radius v(z)
(and the same rotated by 90°, 180°, 270°). Why not the spec's 8 points: one valley point at 45° + s breaks the 45°
symmetry, and the symmetric versions are too round to be M03's base: best fit to bases.custom_spline() max |Δρ| =
0.064 (8 points, valley at 45°), 0.049 (12 points: tip + valley pair 45° ± s, s runs to 0), 0.0078 (16 points, this one).
One quarter (θ = 0 → 90°) is 4 uniform knot spans, starting at the middle of the span between the two tip-side points:
½ tip span, flank (A → 45−s), valley (45−s → 45+s), flank, ½ tip span. s moves parameter density between flank and
valley: each span gets ¼ of u whatever its angular width.
    ρ(θ) = |C(u)| / |C(0)|  → the tip radius is r0 (C(0) lies on θ = 0 by symmetry).
    Checks (constraints): θ(u) strictly increasing (single-valued ρ(θ), monotone uth), ρ ≤ 1 (tip is the outermost point).
Ribs / teeth: kernel v4 placement 'param' (uniform in u, half tooth at u = 0), uth(z) = θ(u) on a uniform u grid.
v(z), s(z): Catmull-Rom (curves.catmull_keys) on 4 knots z = 0, 63.3, 126.7, 190.
Radius, twist: M03's exact representation (7-point 2D Bézier (r, z)(t) + cubic twist at Bézier t), start = M03 E0 fit.
Settings: M03's (N 23, H 2.0, 30 sections uniform in Bézier t), placement 'param'.
"""
import os, json
import numpy as np
from study import Shape, SMOOTH_W
import curves as C
import bases as B

ID = 'M11'
TITLE = 'periodic cubic B-spline (NURBS) base v(z), s(z) + teeth at uniform u + M03 radius/twist'
SOURCE = ('Rhino/Grasshopper construction (docs/05 §5.13): section = periodic cubic NURBS, ribs at uniform curve '
          'parameter; radius/twist/settings from M03 (../FulLTextureLamp), start = M03 E0 fit')
SETTINGS = dict(N=23, H=2.0, placement='param', target_w=9.0, sections=dict(mode='bezier_t', count=30))

HERE = os.path.dirname(os.path.abspath(__file__))
N_PROF = 7
KV = np.linspace(0.0, 190.0, 4)                 # v / s knots: 0, 63.3, 126.7, 190
NU = 1501                                       # u samples per quarter (= bases.NTH)
U = np.linspace(0.0, 1.0, NU)

# ---------------------------------------------------------------- section: uniform periodic cubic B-spline basis
# control points used by one quarter: L = [45+s-90, -A, A, 45-s, 45+s, 90-A, 90+A, 135-s]  (angle, deg)
# quarter u in [0, 1] -> spline parameter w = -0.5 + 4u (span units, span j between knots j, j+1 uses L[j+1 .. j+4])
A_TIP = 15.4338
_ww = -0.5 + 4.0 * U
_j = np.minimum(np.floor(_ww).astype(int), 3)
_t = _ww - _j
_bw = np.stack([(1 - _t) ** 3, 3 * _t ** 3 - 6 * _t ** 2 + 4, -3 * _t ** 3 + 3 * _t ** 2 + 3 * _t + 1, _t ** 3], 1) / 6.0
BASIS = np.zeros((NU, 8))
for k in range(4):
    BASIS[np.arange(NU), _j + 1 + k] += _bw[:, k]


def control_points(v, s_deg, a_deg=A_TIP):
    """(nz, 8) angles (rad) and radii of the quarter's control points L."""
    v = np.atleast_1d(np.asarray(v, float))[:, None]
    s = np.radians(np.atleast_1d(np.asarray(s_deg, float)))[:, None]
    a = np.radians(a_deg) * np.ones_like(s); q = np.pi / 4; one = np.ones_like(v)
    ang = np.concatenate([-q + s, -a, a, q - s, q + s, 2 * q - a, 2 * q + a, 3 * q - s], 1)
    rad = np.concatenate([v, one, one, v, v, one, one, v], 1)
    return ang, rad


def section(v, s_deg, a_deg=A_TIP):
    """θ(u) (nz, NU) and ρ(u) (nz, NU, normalised to 1 at the tip) for valley radius v, valley offset s (deg)."""
    ang, rad = control_points(v, s_deg, a_deg)
    cx, cy = rad * np.cos(ang), rad * np.sin(ang)                 # (nz, 8)
    X, Y = cx @ BASIS.T, cy @ BASIS.T                             # (nz, NU)
    th = np.arctan2(Y, X)
    th[:, 0] = 0.0; th[:, -1] = np.pi / 2
    rr = np.hypot(X, Y)
    return th, rr / rr[:, :1]


def rho_on_TH(th, rr):
    return np.array([np.interp(B.TH, th[i], rr[i]) for i in range(len(th))])


# ---------------------------------------------------------------- start: M03 E0 fit + (v, s) fitted to M03's custom spline
def fit_custom_spline():
    """Constant (v, s) whose section is closest to bases.custom_spline() (least squares on ρ(θ)). Returns v, s, max|Δρ|."""
    from scipy.optimize import least_squares
    ref = B.custom_spline()[0]

    def res(x):
        th, rr = section(x[0], x[1])
        return rho_on_TH(th, rr)[0] - ref
    r = least_squares(res, [0.6, 10.0], bounds=([0.2, 0.5], [1.0, 40.0]), xtol=1e-12, ftol=1e-12)
    return float(r.x[0]), float(r.x[1]), float(np.abs(r.fun).max())


V_CS, S_CS = 0.654821, 15.525089     # fit_custom_spline() result (max |Δρ| 0.0078), baked in (PROGRESS "model created")

_m03 = json.load(open(os.path.join(HERE, '..', 'M03_spline_bez2d', 'E0_fit', 'params.json')))['values'][:15]


def unpack(x):
    x = list(map(float, x))
    prof = [(x[0], 0.0)]; k = 1
    for _ in range(N_PROF - 2):
        prof.append((x[k], x[k + 1])); k += 2
    prof.append((x[k], 190.0)); k += 1
    tw = x[k:k + 3]; k += 3
    return prof, tw, np.array(x[k:k + 4]), np.array(x[k + 4:k + 8])


NAMES = (['P0.r'] + [f'P{i}.{c}' for i in range(1, N_PROF - 1) for c in 'rz'] + [f'P{N_PROF-1}.r', 'k1', 'k2', 'max_angle']
         + [f'v@{z:.0f}' for z in KV] + [f's@{z:.0f}' for z in KV])
P0 = np.r_[_m03, [V_CS] * 4, [S_CS] * 4]
LB = np.r_[20.0, np.tile([20.0, 0.0], N_PROF - 2), 20.0, -1.0, -1.0, 45.0, [0.30] * 4, [1.0] * 4]
UB = np.r_[200.0, np.tile([200.0, 190.0], N_PROF - 2), 200.0, 2.0, 2.0, 135.0, [0.95] * 4, [35.0] * 4]


def vs_of_z(vk, sk, z):
    z = np.atleast_1d(np.asarray(z, float))
    return C.catmull_keys(KV, vk, z), C.catmull_keys(KV, sk, z)


class _Sec:
    """Caches the last section evaluation (rho and uth are asked for the same Z one after the other)."""
    def __init__(self, vk, sk):
        self.vk, self.sk, self.key, self.val = vk, sk, None, None

    def __call__(self, z):
        z = np.atleast_1d(np.asarray(z, float))
        k = (z.shape, z.tobytes())
        if k != self.key:
            v, s = vs_of_z(self.vk, self.sk, z)
            th, rr = section(v, s)
            self.key, self.val = k, (th, rho_on_TH(th, rr))
        return self.val


def shape(p):
    prof, (k1, k2, mx), vk, sk = unpack(p)
    bz = C.BezierRZ(prof)
    sec = _Sec(vk, sk)
    return Shape(r0=bz.r, twist=lambda z: C.cubic_twist(bz.t(z), k1, k2, mx),
                 rho=lambda z: sec(z)[1], zt=bz.z_of_t, uth=lambda z: sec(z)[0])


def penalty(p):
    prof, _, vk, sk = unpack(p)
    return np.r_[20 * np.minimum(np.diff([q[1] for q in prof]), 0),
                 SMOOTH_W['k'] * C.second_diff(vk), SMOOTH_W['deg'] * C.second_diff(sk)]


def constraints(p):
    prof, _, vk, sk = unpack(p)
    bz = C.BezierRZ(prof)
    out = []
    if not bz.monotone():
        out.append('profile z(t) not monotone')
    r = bz.r(np.linspace(0, 190, 381))
    if r.min() < 10:
        out.append(f'r0 too small ({r.min():.1f} mm)')
    v, s = vs_of_z(vk, sk, np.linspace(0, 190, 191))
    th, rr = section(v, s)
    if np.diff(th, axis=1).min() <= 0:
        out.append('theta(u) not monotone (section not single-valued)')
    if rr.max() > 1 + 1e-9:
        out.append(f'tip not the outermost point (max rho {rr.max():.4f})')
    if s.min() <= 0 or (45 - s).min() <= 0:
        out.append('valley points out of order')
    return out


if __name__ == '__main__':
    print('custom-spline fit (v, s, max |drho|):', fit_custom_spline())
