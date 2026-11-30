"""
M13 — M11 (Rhino/Grasshopper NURBS section) + the rib layout found by the line fit (docs/06_LINE_FIT.md):
N = 23 full teeth per quarter, uniform arc length, a rib phase start and a rib DRIFT with height (the ribs turn ≈ 5° less
than the lobes), apex height H. Kernel v6 placement 'arcN'; the rib-path check follows the same drift.
Reference for rib placement = the FRONT drawing's lines; the 3/4 drawing is the boundary check (user decision 2026-11-30).
"""
import os, importlib.util
import numpy as np
from study import Shape
import curves as C

_spec = importlib.util.spec_from_file_location('m11_base', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                                       'M11_rhino_nurbs', 'model.py'))
M11 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(M11)

ID = 'M13'
TITLE = 'M11 NURBS section + 23 arc-spaced ribs with rib phase + drift (line fit, front reference)'
SOURCE = 'docs/06_LINE_FIT.md step 5 (front lines = reference, 3/4 = check); base model models/M11_rhino_nurbs'
H_RIB = 1.9385
SETTINGS = dict(N=23, H=H_RIB, placement='arcN', target_w=9.0, sections=dict(mode='bezier_t', count=30))
DRIFT_Z = [0.0, 63.333, 126.667, 190.0]

_n = len(M11.P0)
NAMES = list(M11.NAMES) + ['rib_phase', 'drift@63', 'drift@127', 'drift@190']
P0 = np.r_[np.asarray(M11.P0, float), 0.0, 0.0, 0.0, 0.0]
LB = np.r_[np.asarray(M11.LB, float), -1.0, -3.0, -3.0, -3.0]
UB = np.r_[np.asarray(M11.UB, float), 2.0, 3.0, 3.0, 3.0]


def shape(p):
    p = np.asarray(p, float)
    sh = M11.shape(p[:_n])
    ph0, d1, d2, d3 = p[_n:_n + 4]
    out = Shape(sh.r0, sh.twist, sh.rho, getattr(sh, 'zt', None))
    if hasattr(sh, 'uth'):
        out.uth = sh.uth
    out.rib_phase = lambda z: ph0 + C.catmull_keys(DRIFT_Z, [0.0, d1, d2, d3], np.asarray(z, float))
    return out


def penalty(p):
    return np.r_[np.asarray(M11.penalty(np.asarray(p, float)[:_n]), float), 0.05 * C.second_diff(np.r_[0.0, np.asarray(p, float)[_n + 1:_n + 4]])]


def constraints(p):
    return M11.constraints(np.asarray(p, float)[:_n])
