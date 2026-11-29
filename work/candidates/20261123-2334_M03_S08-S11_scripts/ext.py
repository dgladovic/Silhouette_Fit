"""Extension models on top of the frozen M03 E0 fit (kernel v3, incl. orient_deg). Nothing in models/ is modified.

  twist : twist(z) = M03 twist(z) + Catmull-Rom bump, knots z = 50,65,[80,95,110],125,140 (outer knots fixed 0)
  crease: rho(z,θ) = rho_spline(θ) · (1 + c(z)·(cos8θ − 1)), c(z) Catmull-Rom on the same knots
          (tip θ=0 and valley θ=45° unchanged; c>0 pulls the flanks in = sharper lobes)
  combo : both
  (+ optional 'r' : r0(z) = M03 r0(z) + Catmull-Rom bump on the same knots)
"""
import os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study, curves as C, bases as B
from study import Shape, SMOOTH_W

KN = [50.0, 65.0, 80.0, 95.0, 110.0, 125.0, 140.0]
FREE_Z = [80.0, 95.0, 110.0]
COS8 = np.cos(8 * B.TH) - 1.0
ZCHK = np.arange(40.0, 150.01, 1.0)


def bump(vals, z):
    return C.catmull_keys(KN, [0.0, 0.0] + list(vals) + [0.0, 0.0], z)


class Ext:
    def __init__(self, parts):
        self.parts = parts            # subset of ('tw', 'c', 'r')
        self.base, self.pb, self.cam = study.load_E0(os.path.join(ROOT, 'models', 'M03_spline_bez2d'))
        self.SETTINGS = self.base.SETTINGS
        self.sh0 = self.base.shape(self.pb)
        names, lb, ub = [], [], []
        spec = dict(tw=('dtw', 'deg', -6.0, 6.0), c=('c8', '', -0.08, 0.15), r=('dr0', 'mm', -3.0, 3.0))
        for k in parts:
            nm, _, lo, hi = spec[k]
            names += [f'{nm}@{z:.0f}' for z in FREE_Z]; lb += [lo] * 3; ub += [hi] * 3
        self.NAMES, self.LB, self.UB = names, np.array(lb), np.array(ub)
        self.P0 = np.zeros(len(names))
        self.ID = 'M03+' + '+'.join(parts)

    def split(self, q):
        q = np.asarray(q, float); out = {}
        for i, k in enumerate(self.parts):
            out[k] = q[3 * i:3 * i + 3]
        return out

    def rho_fn(self, cv):
        base = B.custom_spline()
        def rho(z):
            c = np.atleast_1d(bump(cv, np.atleast_1d(z)))
            return base * (1.0 + c[:, None] * COS8[None, :])
        return rho

    def shape(self, q):
        d = self.split(q); s0 = self.sh0
        tw = (lambda z, v=d['tw']: s0.twist(z) + bump(v, z)) if 'tw' in d else s0.twist
        r0 = (lambda z, v=d['r']: s0.r0(z) + bump(v, z)) if 'r' in d else s0.r0
        rho = self.rho_fn(d['c']) if 'c' in d else s0.rho
        return Shape(r0, tw, rho, s0.zt)

    def penalty(self, q):
        d = self.split(q); out = [np.asarray(self.base.penalty(self.pb), float)]
        if 'tw' in d:
            out.append(SMOOTH_W['deg'] * C.second_diff([0, 0] + list(d['tw']) + [0, 0]))
        if 'r' in d:
            out.append(SMOOTH_W['mm'] * C.second_diff([0, 0] + list(d['r']) + [0, 0]))
        if 'c' in d:
            out.append(SMOOTH_W['k'] * C.second_diff([0, 0] + list(d['c']) + [0, 0]))
            rho = self.rho_fn(d['c'])(ZCHK)
            out.append(3000.0 * np.maximum(rho.max(axis=1) - 1.0, 0.0)[::5])   # tip must stay outermost (rho <= 1)
        return np.concatenate(out)

    def constraints(self, q):
        out = list(self.base.constraints(self.pb))
        d = self.split(q)
        if 'c' in d:
            rho = self.rho_fn(d['c'])(ZCHK)
            if rho.max() > 1.001:
                out.append(f'rho max {rho.max():.4f} > 1 (tip not outermost)')
            if rho.min() <= 0:
                out.append('rho <= 0')
        return out
