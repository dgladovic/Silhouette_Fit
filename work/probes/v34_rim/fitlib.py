"""M11 + optional rim-local bumps (z 0..30) on r0, v, s, twist; joint front + 3/4 residual (views/fit_joint.py pattern).
Nothing here writes to models/ or ACTIVE_MODEL.json."""
import numpy as np
from scipy.optimize import least_squares
from common import *
import curves as C

NB = len(P_E0)                                   # 24 M11 params (incl. orient)
H_B = 7.5
CENT = np.array([0.0, 7.5, 15.0])                # cubic B-spline bumps, support +-15 mm -> zero for z >= 30


def bspl(z):
    """(nz, 3) uniform cubic B-spline basis centred at CENT (zero beyond z = 30)."""
    x = np.abs((np.atleast_1d(np.asarray(z, float))[:, None] - CENT[None, :]) / H_B)
    return np.where(x < 1, 2 / 3 - x ** 2 + x ** 3 / 2, np.where(x < 2, (2 - x) ** 3 / 6, 0.0))


LOCAL_KEYS = ('dr', 'dv', 'ds', 'dt')            # r0 mm, v (ratio), s deg, twist deg


def shape_ext(p, loc=None):
    """M11 shape + local bumps. loc: dict key -> 3 coefficients."""
    loc = loc or {}
    pm = np.asarray(p, float)
    prof, (k1, k2, mx), vk, sk = model_base_unpack(pm[:NB - 1])
    o = float(pm[NB - 1])
    bz = C.BezierRZ(prof)
    def bump(key, z):
        c = loc.get(key)
        return 0.0 if c is None else bspl(z) @ np.asarray(c, float)
    M = MOD
    cache = {}
    def sec(z):
        z = np.atleast_1d(np.asarray(z, float)); k = (z.shape, z.tobytes())
        if k not in cache:
            v, s = M.vs_of_z(vk, sk, z)
            v = v + bump('dv', z); s = s + bump('ds', z)
            th, rr = M.section(v, s)
            cache.clear(); cache[k] = (th, M.rho_on_TH(th, rr))
        return cache[k]
    return S.Shape(r0=lambda z: bz.r(z) + bump('dr', z),
                   twist=lambda z: C.cubic_twist(bz.t(z), k1, k2, mx) + o + bump('dt', z),
                   rho=lambda z: sec(z)[1], zt=bz.z_of_t, uth=lambda z: sec(z)[0])


MOD = model                                      # load_model returns the module (shape/penalty/constraints wrapped)
model_base_unpack = MOD.unpack


def constraints_ext(p, loc):
    out = list(model.constraints(p))
    if loc.get('dv') is not None or loc.get('ds') is not None:
        z = np.linspace(0, 30, 61)
        sh = shape_ext(p, loc)
        th = sh.uth(z); rho = sh.rho(z)
        if np.diff(th, axis=1).min() <= 0: out.append('local: theta(u) not monotone')
        if rho.max() > 1 + 1e-6: out.append(f'local: tip not outermost ({rho.max():.4f})')
    return out


class Problem:
    """free: list of M11 parameter names (or 'all'); local: tuple of LOCAL_KEYS; cam: fit camera; W34: 3/4 weight (0 = held out)."""
    def __init__(self, free=(), local=(), cam=True, W34=1.0, p0=None, cam0=None, loc0=None, ridge=0.05):
        self.p0 = np.array(P_E0 if p0 is None else p0, float)
        names = list(model.NAMES)
        self.fi = list(range(NB)) if free == 'all' else [names.index(n) for n in free]
        self.local = tuple(local); self.cam = cam and W34 > 0; self.W34 = W34; self.ridge = ridge
        self.cam0 = list(cam0 or CAM_E0); self.loc0 = loc0 or {}
        lb, ub = np.asarray(model.LB, float), np.asarray(model.UB, float)
        LBL = dict(dr=-6, dv=-0.15, ds=-8, dt=-5)
        self.lb = np.r_[lb[self.fi], np.concatenate([[LBL[k]] * 3 for k in self.local]) if self.local else [],
                        [-np.inf] * 5 + [0.0] if self.cam else []]
        self.ub = np.r_[ub[self.fi], np.concatenate([[-LBL[k]] * 3 for k in self.local]) if self.local else [],
                        [np.inf] * 5 + [0.01] if self.cam else []]
        self.x0 = np.r_[self.p0[self.fi], np.concatenate([self.loc0.get(k, np.zeros(3)) for k in self.local]) if self.local else [],
                        self.cam0[:6] if self.cam else []]
        self.x0 = np.clip(self.x0, self.lb + 1e-9, self.ub - 1e-9)

    def unpack(self, x):
        p = self.p0.copy(); p[self.fi] = x[:len(self.fi)]; k = len(self.fi)
        loc = dict(self.loc0)
        for key in self.local:
            loc[key] = np.asarray(x[k:k + 3]); k += 3
        cam = list(x[k:k + 6]) + [1.0] if self.cam else self.cam0
        return p, loc, cam

    def resid(self, x):
        p, loc, cam = self.unpack(x)
        try:
            sh = shape_ext(p, loc)
            r = [SC.fit_residuals(sh, ST), model.penalty(p)]
            if self.W34 > 0:
                r.append(self.W34 * SC.v34_residual(SC.points3d(sh, ST, False), cam)[0])
            SCL = dict(dr=1.0, dv=0.02, ds=1.0, dt=0.5)
            for key in self.local:
                r.append(self.ridge * np.asarray(loc[key]) / SCL[key])
            r = np.concatenate(r)
            return np.where(np.isfinite(r), r, 50.0)
        except Exception as e:
            return np.full(self.n, 50.0)

    def fit(self, max_nfev=150, stages=(1e-2, 1e-3)):
        self.n = len(self.resid(self.x0))
        best, caps, x = None, [], self.x0
        for ds in stages:
            r = least_squares(self.resid, x, bounds=(self.lb, self.ub), x_scale='jac', diff_step=ds, loss='soft_l1',
                              f_scale=1.5, xtol=1e-10, ftol=1e-9, gtol=1e-9, max_nfev=max_nfev)
            caps.append(bool(r.status == 0))
            if best is None or r.cost < best.cost:
                best = r
            x = best.x
        p, loc, cam = self.unpack(best.x)
        return p, loc, cam, dict(cost=float(best.cost), cost0=float(0.5 * np.sum(self._rho(self.resid(self.x0)))),
                                 nfev=int(best.nfev), cap_hit=caps)

    @staticmethod
    def _rho(r, f=1.5):
        z = (r / f) ** 2
        return 2 * f ** 2 * (np.sqrt(1 + z) - 1)


def evaluate_ext(p, loc, cam, fit_cam=True, st=None):
    return SC.evaluate(shape_ext(p, loc), st or ST, built=True, camera=cam, fit_cam=fit_cam)
