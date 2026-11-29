"""
M12 — control experiment for M11: M03 exactly, but with the custom spline base FITTED.

Base: bases.custom_spline(r_mults, phi_inc), the user's degree-5 control-point spline (create_profile_spline2,
0-45 deg mirrored to 90 deg), one shape for the whole height (like M03). r_mults[0] = 1.0 fixed (tip radius = r0),
r_mults[1..9] free (0.55..1.05), phi_inc fixed at the user's values (bases.PHI_INC, ../BaseScript).
Checks (constraints): rho(0) = 1 is the outermost point (max rho <= 1.001), rho single-valued (theta strictly
increasing along the spline). Smoothness: SMOOTH_W['k'] x second_diff(r_mults).
Soft constraint in penalty (added after the first E0, which ended at max rho 1.022): TIP_W x max(0, max rho - 1.0) (TIP_W 3000, change 2).
Radius, twist, settings, penalty, constraints: M03's (models/M03_spline_bez2d/model.py): 7-point 2D Bezier (r, z)(t),
cubic twist at Bezier t, N 23, H 2.0, 'angle_half', 30 sections uniform in Bezier t.
Start: M03's E0 fit (radius + twist, without its orient_deg; the kernel appends the offset) + the user's r_mults.
"""
import os, json, math
import numpy as np
from study import Shape, SMOOTH_W
import curves as C
import bases as B

ID = 'M12'
TITLE = 'fitted custom spline base (9 r_mults) + 7-point 2D Bezier radius + cubic twist at Bezier t (M03 + fitted base)'
SOURCE = ('M03 (../FulLTextureLamp: calculate_2d_bezier_profile_7, calculate_bezier_twist at Bezier t, N 23 / 0.20 cm, '
          '30 sections uniform in t) + ../BaseScript custom spline with r_mults free, phi_increments fixed; start = M03 E0 fit')
SETTINGS = dict(N=23, H=2.0, placement='angle_half', target_w=9.0, sections=dict(mode='bezier_t', count=30))

HERE = os.path.dirname(os.path.abspath(__file__))
N_PROF = 7
N_RM = len(B.R_MULTS) - 1                                 # 9 free r_mults (r_mults[0] = 1 fixed)
PHI = list(B.PHI_INC)
PHI_ABS = np.cumsum(PHI)                                  # control-point angles 0 .. 45 deg

_m03 = json.load(open(os.path.join(HERE, '..', 'M03_spline_bez2d', 'E0_fit', 'params.json')))['values'][:15]


def unpack(x):
    x = list(map(float, x))
    prof = [(x[0], 0.0)]; k = 1
    for _ in range(N_PROF - 2):
        prof.append((x[k], x[k + 1])); k += 2
    prof.append((x[k], 190.0)); k += 1
    tw = x[k:k + 3]; k += 3
    return prof, tw, [1.0] + x[k:k + N_RM]


NAMES = (['P0.r'] + [f'P{i}.{c}' for i in range(1, N_PROF - 1) for c in 'rz'] + [f'P{N_PROF-1}.r', 'k1', 'k2', 'max_angle']
         + [f'rm{i}@{PHI_ABS[i]:.2f}' for i in range(1, N_RM + 1)])
P0 = np.r_[_m03, B.R_MULTS[1:]]
LB = np.r_[20.0, np.tile([20.0, 0.0], N_PROF - 2), 20.0, -1.0, -1.0, 45.0, [0.55] * N_RM]
UB = np.r_[200.0, np.tile([200.0, 190.0], N_PROF - 2), 200.0, 2.0, 2.0, 135.0, [1.05] * N_RM]

_CACHE_MAX = 3000


def base(rm):
    """rho(theta) on bases.TH, (1, NTH). bases.custom_spline caches every key; bound the cache during long fits."""
    if len(B._custom) > _CACHE_MAX:
        B._custom.clear()
    return B.custom_spline(tuple(rm), PHI)


def shape(p):
    prof, (k1, k2, mx), rm = unpack(p)
    bz = C.BezierRZ(prof)
    rho = base(rm)
    return Shape(r0=bz.r, twist=lambda z: C.cubic_twist(bz.t(z), k1, k2, mx),
                 rho=lambda z: rho, zt=bz.z_of_t)


TIP_W = 3000.0                                            # soft constraint: residual per unit of max rho above TIP_TOL
TIP_TOL = 1.0


def penalty(p):
    prof, _, rm = unpack(p)
    tip = TIP_W * max(0.0, float(base(rm).max()) - TIP_TOL)
    return np.r_[20 * np.minimum(np.diff([q[1] for q in prof]), 0), SMOOTH_W['k'] * C.second_diff(rm), tip]


def constraints(p):
    prof, _, rm = unpack(p)
    bz = C.BezierRZ(prof)
    out = []
    if not bz.monotone():
        out.append('profile z(t) not monotone')
    r = bz.r(np.linspace(0, 190, 381))
    if r.min() < 10:
        out.append(f'r0 too small ({r.min():.1f} mm)')
    c = B.bspline_clamped(B.custom_spline_points(rm, PHI))
    th = np.arctan2(c[:, 1], c[:, 0])
    if np.diff(th).min() <= 0:
        out.append('base not single-valued (theta along the spline not increasing)')
    rho = base(rm)
    if rho.max() > 1.001:
        out.append(f'tip not the outermost point (max rho {rho.max():.4f})')
    return out


# ------------------------------------------------------------------ pure-Python copies (Fusion has no numpy)
def bez_rz_pure(prof, t):
    n = len(prof) - 1
    w = [math.comb(n, i) * (1 - t) ** (n - i) * t ** i for i in range(n + 1)]
    return sum(wi * q[0] for wi, q in zip(w, prof)), sum(wi * q[1] for wi, q in zip(w, prof))


def twist_pure(t, k1, k2, mx):
    return mx * (3 * (1 - t) ** 2 * t * k1 + 3 * (1 - t) * t ** 2 * k2 + t ** 3)


def self_test(p=None, tol=1e-6):
    """numpy curves (kernel) vs pure-Python curves at every section: max abs difference."""
    p = P0 if p is None else np.asarray(p, float)
    prof, (k1, k2, mx), _ = unpack(p)
    ts = np.linspace(0, 1, 30)
    c = C.bezier(prof, ts)
    tw = C.cubic_twist(ts, k1, k2, mx)
    d = 0.0
    for i, t in enumerate(ts):
        r, z = bez_rz_pure(prof, t)
        d = max(d, abs(z - c[i, 1]), abs(r - c[i, 0]), abs(twist_pure(t, k1, k2, mx) - tw[i]))
    return dict(exact_max=d, ok=d < tol)


if __name__ == '__main__':
    print(self_test())
