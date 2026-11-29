"""Extension models on the frozen M11 E0 fit (24 params incl. orient_deg). Nothing in models/ is modified.

Waist base freedom (parts 'v', 's'): v(z) = v_M11(z) + dv(z), s(z) = s_M11(z) + ds(z), where the bump
    d(z) = catmull_keys([41.7, 63.3, 85, 100, 115, 126.7, 148.3], [d85, 0, d85, d100, d115, 0, d115], z)  inside (63.3, 126.7),
    d(z) = 0 outside. The mirrored pad values make the bump C1 (zero slope) at M11's own knots 63.3 / 126.7, which keep
    their fitted values; free = d85, d100, d115 (v: unitless, s: deg). At d = 0 the model is M11 exactly.
Local twist (part 't'): twist(z) = twist_M11(z) + dt(z), same construction on knots 80 / 90 / 100 / 110 / 120
    (0 at 80 and 120, free at 90, 100, 110; deg).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study, curves as C
from study import Shape, SMOOTH_W

MDIR = os.path.join(ROOT, 'models', 'M11_rhino_nurbs')
KZ = [63.333333333333, 85.0, 100.0, 115.0, 126.666666666667]
TZ = [80.0, 90.0, 100.0, 110.0, 120.0]


def bump(kz, d, z):
    """C1 bump, 0 at kz[0], kz[-1] and outside, free values d at the 3 inner knots."""
    z = np.atleast_1d(np.asarray(z, float))
    a, b = kz[0], kz[-1]
    ts = [a - (kz[1] - a)] + list(kz) + [b + (b - kz[-2])]
    vs = [d[0], 0.0, d[0], d[1], d[2], 0.0, d[2]]
    return np.where((z > a) & (z < b), C.catmull_keys(ts, vs, z), 0.0)


class Ext:
    def __init__(self, parts):
        self.base, self.pb, self.cam = study.load_E0(MDIR)
        self.parts = list(parts)
        self.ID = 'M11+' + ''.join(parts)
        self.SETTINGS = self.base.SETTINGS
        names, lb, ub = [], [], []
        for p in parts:
            if p == 'v':
                names += [f'dv@{z:.0f}' for z in KZ[1:4]]; lb += [-0.08] * 3; ub += [0.08] * 3
            elif p == 's':
                names += [f'ds@{z:.0f}' for z in KZ[1:4]]; lb += [-8.0] * 3; ub += [8.0] * 3
            elif p == 't':
                names += [f'dtw@{z:.0f}' for z in TZ[1:4]]; lb += [-3.0] * 3; ub += [3.0] * 3
        self.NAMES, self.LB, self.UB = names, np.array(lb), np.array(ub)
        self.P0 = np.zeros(len(names))
        prof, tw, vk, sk = self.base.unpack(self.pb[:23])
        self.prof, self.tw, self.vk, self.sk, self.orient = prof, tw, vk, sk, float(self.pb[23])
        self.bz = C.BezierRZ(prof)
        self.sh0 = self.base.shape(self.pb)

    def split(self, q):
        q = np.asarray(q, float); out = {}; k = 0
        for p in self.parts:
            out[p] = q[k:k + 3]; k += 3
        z3 = np.zeros(3)
        return out.get('v', z3), out.get('s', z3), out.get('t', z3)

    def vs(self, q, z):
        dv, ds, _ = self.split(q)
        v, s = self.base.vs_of_z(self.vk, self.sk, z)
        return v + bump(KZ, dv, z), s + bump(KZ, ds, z)

    def shape(self, q):
        _, _, dt = self.split(q)
        M, bz = self.base, self.bz
        k1, k2, mx = self.tw; o = self.orient
        cache = {}

        def sec(z):
            z = np.atleast_1d(np.asarray(z, float)); key = (z.shape, z.tobytes())
            if key not in cache:
                cache.clear()
                v, s = self.vs(q, z)
                th, rr = M.section(v, s)
                cache[key] = (th, M.rho_on_TH(th, rr))
            return cache[key]
        return Shape(r0=bz.r, twist=lambda z: C.cubic_twist(bz.t(z), k1, k2, mx) + o + bump(TZ, dt, z),
                     rho=lambda z: sec(z)[1], zt=bz.z_of_t, uth=lambda z: sec(z)[0])

    def penalty(self, q):
        dv, ds, dt = self.split(q)
        return np.r_[SMOOTH_W['k'] * C.second_diff(np.r_[0, dv, 0]), SMOOTH_W['deg'] * C.second_diff(np.r_[0, ds, 0]),
                     SMOOTH_W['deg'] * C.second_diff(np.r_[0, dt, 0])]

    def constraints(self, q):
        out = list(self.base.constraints(self.pb))
        z = np.linspace(0, 190, 381)
        v, s = self.vs(q, z)
        th, rr = self.base.section(v, s)
        if np.diff(th, axis=1).min() <= 0:
            out.append('theta(u) not monotone')
        if rr.max() > 1 + 1e-9:
            out.append(f'tip not outermost (max rho {rr.max():.4f})')
        if s.min() <= 0 or (45 - s).min() <= 0:
            out.append('valley points out of order')
        tw = self.shape(q).twist(z)
        if np.diff(tw).min() < 0:
            out.append('twist not increasing')
        return out
