"""
M14 — M11 (Rhino/Grasshopper NURBS section, radius, twist) + the rib layout from the line fit (docs/06_LINE_FIT.md step 7):
N = 23 full teeth per quarter, uniform arc length shaped by a rib-SPACING PROFILE around the lobe (ribs ~9 % wider a
quarter of the way from tip to crease, narrower at the crease), a constant rib phase (no drift: the ribs stay with the
lobes), apex height H. Kernel v6 placement 'arcN' + Shape.rib_spacing.
Reference for rib placement = the FRONT drawing's lines; the 3/4 drawing is the boundary check (user decision 2026-11-30).
"""
import os, importlib.util
import numpy as np
from study import Shape

_spec = importlib.util.spec_from_file_location('m11_base', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                                       'M11_rhino_nurbs', 'model.py'))
M11 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(M11)

ID = 'M14'
TITLE = 'M11 NURBS section + 23 arc-spaced ribs with a rib-spacing profile around the lobe (line fit, no drift)'
SOURCE = 'docs/06_LINE_FIT.md step 7 (front lines = reference, 3/4 = boundary check); base model models/M11_rhino_nurbs'
H_RIB = 2.0320
SETTINGS = dict(N=23, H=H_RIB, placement='arcN', target_w=9.0, sections=dict(mode='bezier_t', count=30))

_n = len(M11.P0)
LAYOUT = ['rib_phase', 'sp_c1', 'sp_s1', 'sp_c2', 'sp_s2']
NAMES = list(M11.NAMES) + LAYOUT
P0 = np.r_[np.asarray(M11.P0, float), 0.0, 0.0, 0.0, 0.0, 0.0]
LB = np.r_[np.asarray(M11.LB, float), -1.0, -1.5, -1.5, -1.5, -1.5]
UB = np.r_[np.asarray(M11.UB, float), 2.0, 1.5, 1.5, 1.5, 1.5]


def shape(p):
    p = np.asarray(p, float)
    sh = M11.shape(p[:_n])
    ph0 = float(p[_n])
    out = Shape(sh.r0, sh.twist, sh.rho, getattr(sh, 'zt', None))
    if hasattr(sh, 'uth'):
        out.uth = sh.uth
    out.rib_phase = lambda z: np.full(np.shape(np.atleast_1d(z)), ph0)
    out.rib_spacing = tuple(float(v) for v in p[_n + 1:_n + 5])
    return out


def penalty(p):
    return np.asarray(M11.penalty(np.asarray(p, float)[:_n]), float)


def constraints(p):
    return M11.constraints(np.asarray(p, float)[:_n])
