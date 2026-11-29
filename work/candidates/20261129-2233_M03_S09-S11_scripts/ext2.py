"""Step-2 extension models on the frozen M03 E0 fit (16 params incl. orient_deg). Nothing in models/ is modified.

Knot curve for every extra term: curves.catmull_keys(KN, [0, 0, v1, v2, v3, 0, 0], z),
KN = 42.5, 60, 77.5, 95, 112.5, 130, 147.5 (free at 77.5 / 95 / 112.5, 0 at 60 and 130 and beyond;
Catmull-Rom overshoot leaks slightly into 42.5-60 and 130-147.5).
  tw : twist(z) = M03 twist(z) + bump                         (deg)
  c  : rho = rho_spline(θ) · (1 + c(z)·(cos8θ − 1))           8θ crease (tip and valley fixed)
  k  : rho = rho_spline(θ) · (1 + k(z)·(cos4θ − 1)/2)         4θ lobe-depth change (tip fixed, valley moves)
  p  : rho = rho_spline(θ − s(z)·sin4θ) (angular shift of the base, tip/valley fixed; deg)
Placement override: SETTINGS['placement'] = 'arc' or 'angle_half'.
"""
import os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study, curves as C, bases as B
from study import Shape, SMOOTH_W

KN = [42.5, 60.0, 77.5, 95.0, 112.5, 130.0, 147.5]
FREE_Z = KN[2:5]
COS8 = np.cos(8 * B.TH) - 1.0
COS4 = (np.cos(4 * B.TH) - 1.0) / 2.0
SIN4 = np.sin(4 * B.TH)
ZCHK = np.arange(30.0, 160.01, 1.0)
SPEC = dict(tw=('dtw', -6.0, 6.0, 'deg'), c=('c8', -0.08, 0.15, 'k'), k=('k4', -0.08, 0.08, 'k'), p=('sh', -6.0, 6.0, 'deg'))


def bump(vals, z):
    return C.catmull_keys(KN, [0.0, 0.0] + list(vals) + [0.0, 0.0], z)


class Ext:
    def __init__(self, parts, placement='arc'):
        self.parts = parts
        self.base, self.pb, self.cam = study.load_E0(os.path.join(ROOT, 'models', 'M03_spline_bez2d'))
        self.SETTINGS = dict(self.base.SETTINGS, placement=placement)
        self.sh0 = self.base.shape(self.pb)
        names, lb, ub = [], [], []
        for k in parts:
            nm, lo, hi, _ = SPEC[k]
            names += [f'{nm}@{z:g}' for z in FREE_Z]; lb += [lo] * 3; ub += [hi] * 3
        self.NAMES, self.LB, self.UB = names, np.array(lb), np.array(ub)
        self.P0 = np.zeros(len(names))
        self.ID = f"M03[{placement}]+" + '+'.join(parts)

    def split(self, q):
        q = np.asarray(q, float)
        return {k: q[3 * i:3 * i + 3] for i, k in enumerate(self.parts)}

    def rho_fn(self, d):
        base = B.custom_spline()[0]
        def rho(z):
            z = np.atleast_1d(np.asarray(z, float))
            out = np.broadcast_to(base, (len(z), len(base))).copy()
            if 'p' in d:
                s = np.radians(np.atleast_1d(bump(d['p'], z)))
                for i in np.nonzero(s)[0]:
                    out[i] = np.interp(B.TH - s[i] * SIN4, B.TH, base)
            if 'c' in d:
                out = out * (1.0 + np.atleast_1d(bump(d['c'], z))[:, None] * COS8[None, :])
            if 'k' in d:
                out = out * (1.0 + np.atleast_1d(bump(d['k'], z))[:, None] * COS4[None, :])
            return out
        return rho

    def shape(self, q):
        d = self.split(q); s0 = self.sh0
        tw = (lambda z, v=d['tw']: s0.twist(z) + bump(v, z)) if 'tw' in d else s0.twist
        rho = self.rho_fn(d) if set(d) & {'c', 'k', 'p'} else s0.rho
        return Shape(s0.r0, tw, rho, s0.zt)

    def penalty(self, q):
        d = self.split(q); out = [np.asarray(self.base.penalty(self.pb), float)]
        for k, v in d.items():
            w = SMOOTH_W[SPEC[k][3]]
            out.append(w * C.second_diff([0, 0] + list(v) + [0, 0]))
        if set(d) & {'c', 'k', 'p'}:
            rho = self.rho_fn(d)(ZCHK)
            out.append(3000.0 * np.maximum(rho.max(axis=1) - 1.0, 0.0)[::5])   # tip stays outermost
        return np.concatenate(out)

    def constraints(self, q):
        out = list(self.base.constraints(self.pb)); d = self.split(q)
        if set(d) & {'c', 'k', 'p'}:
            rho = self.rho_fn(d)(ZCHK)
            if rho.max() > 1.001:
                out.append(f'rho max {rho.max():.4f} > 1 (tip not outermost)')
            if rho.min() <= 0:
                out.append('rho <= 0')
        return out
