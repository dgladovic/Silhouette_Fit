"""
M15 — M14 surface (M11 NURBS section, radius, twist; 23 arc-spaced ribs per quarter) + the line-fit results of
2026-12-13 (docs/06_LINE_FIT.md):
  * rib LAYOUT FIELD delta(u, z): every rib valley shifts along the section by a smooth amount (rib units; knots every
    2 ribs x 10 mm, bilinear, periodic around). The four quarters are NOT copies (built separately).
  * ROUNDED-GROOVE rib profile: V groove (walls up to shoulders at hs = 0.3 of the rib height) + crest 1 - u^p (p = 4),
    rib height H as M14. Groove width = GROOVE FIELD GW(u, z), a fraction of the rib pitch (median ~0.32).
  * d34: 3/4-view-only orientation offset (rib units), allowed by the user 2026-12-13; not part of the geometry.
Fit: work/probes/lines/icp_field.py (front-first ICP, hold-out validated), data in E0_fit/field.json.
Fusion: all 4 quarters, each tooth lofted through the sections from embedded points (see export_fusion()).
"""
import os, json, importlib.util
import numpy as np
from scipy.interpolate import CubicSpline
import geometry as G

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('m14_base', os.path.join(os.path.dirname(HERE), 'M14_rhino_ribspacing', 'model.py'))
M14 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(M14)

ID = 'M15'
TITLE = 'M14 + rib layout field + rounded-groove ribs with a groove-width field (line fit 2026-12-13)'
SOURCE = 'docs/06_LINE_FIT.md 2026-12-13 (front lines = reference, 3/4 = check); base models/M14_rhino_ribspacing'
SETTINGS = dict(M14.SETTINGS)
NAMES, P0, LB, UB = M14.NAMES, M14.P0, M14.LB, M14.UB
shape, penalty, constraints = M14.shape, M14.penalty, M14.constraints
M_CREST = 6                                   # crest samples per half rib (Fusion spline points: 2 * M_CREST + 1)

_FIELD = {}


def field():
    if not _FIELD:
        _FIELD.update(json.load(open(os.path.join(HERE, 'E0_fit', 'field.json'))))
        for k in ('UK', 'ZK', 'F', 'GW'): _FIELD[k] = np.array(_FIELD[k], float)
    return _FIELD


def _bilinear(A, u, z, R):
    f = field(); UK, ZK = f['UK'], f['ZK']; du, dz = UK[1] - UK[0], ZK[1] - ZK[0]
    fu = (np.asarray(u, float) % R) / du; i0 = np.floor(fu).astype(int); a = fu - i0; i1 = (i0 + 1) % len(UK); i0 %= len(UK)
    fz = np.clip(np.asarray(z, float) / dz, 0, len(ZK) - 1 - 1e-9); j0 = np.floor(fz).astype(int); b = fz - j0
    return A[i0, j0] * (1 - a) * (1 - b) + A[i1, j0] * a * (1 - b) + A[i0, j0 + 1] * (1 - a) * b + A[i1, j0 + 1] * a * b


def design_teeth(sh, Z, extra=0.0):
    """(nz, R, 7, 2) tooth points (p1, 4 base points, p2, apex) of ALL quarters at heights Z, field applied, and
    (nz, R) groove width (fraction of the pitch)."""
    Z = np.atleast_1d(np.asarray(Z, float))
    Q0 = G.points(sh, Z, SETTINGS, built=False)
    A0 = np.concatenate([Q0 @ G.QROT[q].T for q in range(4)], axis=1)
    nz, R = A0.shape[:2]
    B = A0[:, :, :5].reshape(nz, R * 5, 2)
    HV = np.linalg.norm(A0[:, :, 6] - 0.5 * (A0[:, :, 0] + A0[:, :, 5]), axis=-1)
    ch = A0[:, :, 5] - A0[:, :, 0]; pp0 = np.stack([ch[..., 1], -ch[..., 0]], -1)
    sgn = np.sign(np.mean(np.sum(pp0 * (A0[:, :, 6] - 0.5 * (A0[:, :, 0] + A0[:, :, 5])), -1)))
    f = field(); k = np.arange(R + 1)
    d = _bilinear(f['F'], k[None, :], Z[:, None], R) + extra
    u0 = k[None, :-1] + d[:, :-1]; u1 = k[None, 1:] + d[:, 1:]
    uj = u0[..., None] + (u1 - u0)[..., None] * (np.arange(6) / 5.0)
    x = uj * 5.0; i0 = np.floor(x).astype(int); fr = (x - i0)[..., None]
    zi = np.arange(nz)[:, None, None]
    P = B[zi, i0 % (R * 5)] * (1 - fr) + B[zi, (i0 + 1) % (R * 5)] * fr
    p1, p2 = P[:, :, 0], P[:, :, 5]; c = p2 - p1
    pp = sgn * np.stack([c[..., 1], -c[..., 0]], -1); pp /= np.linalg.norm(pp, axis=-1, keepdims=True)
    apex = 0.5 * (p1 + p2) + HV[..., None] * pp
    gm = np.clip(_bilinear(f['GW'], np.arange(R)[None, :] + 0.5, Z[:, None], R), 0.08, 0.7)
    return np.concatenate([P, apex[:, :, None]], 2), gm


def built_teeth(sh, Z, extra=0.0):
    """As built in Fusion: tooth points and groove width at the section heights, cubic (not-a-knot) spline along z
    through the sections, like the loft (same simulator idea as geometry.points(built=True))."""
    zs = np.asarray(G.section_heights(sh, SETTINGS), float)
    T, gm = design_teeth(sh, zs, extra)
    Z = np.clip(np.atleast_1d(np.asarray(Z, float)), zs[0], zs[-1])
    return CubicSpline(zs, T, axis=0)(Z), CubicSpline(zs, gm, axis=0)(Z)


def profile(g0=None):
    """reference profile: t samples (0..1 across the rib), heights h(t) (fraction of H), index of the two shoulders."""
    f = field(); pr = f['profile']; hs, p = pr['hs'], pr['p']; g0 = f['g_ref'] if g0 is None else g0
    w = g0 / 2
    tc = w + (0.5 - w) * (1 - np.cos(np.linspace(0, np.pi / 2, M_CREST + 1)))
    th = np.r_[0.0, tc]
    u = np.clip((0.5 - th) / (0.5 - w), 0, 1)
    hh = np.where(th < w, 0.0, hs + (1 - hs) * (1 - u ** p))
    t = np.r_[th, 1 - th[::-1][1:]]; h = np.r_[hh, hh[::-1][1:]]
    return t, h, (1, len(t) - 2)


def surface_xy(T7, gm):
    """(nz, R, nt, 2) rounded-groove profile points from tooth points + groove widths (same maths as the line renderer)."""
    f = field(); t, h, _ = profile(); w0 = f['g_ref'] / 2; w = (gm / 2)[..., None]
    tt = np.minimum(t, 1 - t)[None, None, :]
    loc = np.where(tt <= w0, tt * w / w0, w + (tt - w0) * (0.5 - w) / (0.5 - w0))
    Tl = np.where(t[None, None, :] <= 0.5, loc, 1 - loc)
    p1, p2, ap = T7[:, :, 0], T7[:, :, 5], T7[:, :, 6]
    nrm = (ap - 0.5 * (p1 + p2)) * f['profile'].get('Hrel', 1.0)
    return p1[:, :, None] + Tl[..., None] * (p2 - p1)[:, :, None] + h[None, None, :, None] * nrm[:, :, None]


# ------------------------------------------------------------------------------------------------ Fusion export
SCRIPT = r'''"""
Fusion script generated by models/M15_groove_field/model.py — {ID}: {TITLE}
Do not edit the table by hand; re-export from the model instead.
Builds ALL FOUR quarters: {R} teeth x {NSEC} sections. Each tooth = closed profile: base spline (p1, 4 base points, p2),
groove wall line p1 -> shoulder, crest spline (shoulder ... shoulder), groove wall line shoulder -> p2; lofted through
all sections. The quarters are not copies (rib layout field).
"""
import adsk.core, adsk.fusion, traceback, math

# per section: (z mm, [per tooth: (base 6 pts, crest pts incl. both shoulders)]) world mm
SECTIONS = {SECTIONS}


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get(); ui = app.userInterface
        root = adsk.fusion.Design.cast(app.activeProduct).rootComponent
        P3 = lambda p: adsk.core.Point3D.create(p[0] / 10.0, p[1] / 10.0, 0)
        stacks = None
        for z, teeth in SECTIONS:
            pi = root.constructionPlanes.createInput()
            pi.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(z / 10.0))
            plane = root.constructionPlanes.add(pi); plane.isLightBulbOn = False
            sk = root.sketches.add(plane); sk.isLightBulbOn = False
            sk.isComputeDeferred = True
            lines = sk.sketchCurves.sketchLines; fs = sk.sketchCurves.sketchFittedSplines
            cents = []
            for base, crest in teeth:
                c = adsk.core.ObjectCollection.create()
                for p in base: c.add(P3(p))
                b = fs.add(c)
                l1 = lines.addByTwoPoints(b.startSketchPoint, P3(crest[0]))
                c = adsk.core.ObjectCollection.create(); c.add(l1.endSketchPoint)
                for p in crest[1:-1]: c.add(P3(p))
                c.add(P3(crest[-1]))
                s = fs.add(c)
                lines.addByTwoPoints(s.endSketchPoint, b.endSketchPoint)
                pts = base + crest
                cents.append((sum(p[0] for p in pts) / len(pts) / 10.0, sum(p[1] for p in pts) / len(pts) / 10.0))
            sk.isComputeDeferred = False
            profs = []
            for pr in sk.profiles:
                bb = pr.boundingBox
                profs.append(((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, pr))
            if stacks is None: stacks = [[] for _ in cents]
            for k, (cx, cy) in enumerate(cents):          # match each tooth to its profile by centre
                best = min(profs, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
                stacks[k].append(best[2])
        lofts = root.features.loftFeatures; ok = 0
        for st in stacks:
            li = lofts.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation); li.isSolid = True
            for pr in st: li.loftSections.add(pr)
            try:
                lofts.add(li); ok += 1
            except:
                pass
        ui.messageBox('{ID}: {{}} of {R} tooth lofts built through {NSEC} sections. Run DumpCanvas to measure.'.format(ok))
    except:
        if ui: ui.messageBox('Failed:\n{{}}'.format(traceback.format_exc()))
'''


def export_fusion(p=None):
    if p is None:                                           # the E0 fit (= M14's shape parameters)
        p = json.load(open(os.path.join(HERE, 'E0_fit', 'params.json')))['values']
    p = np.asarray(p, float)
    sh = shape(p)
    zs = np.asarray(G.section_heights(sh, SETTINGS), float)
    T7, gm = design_teeth(sh, zs)
    XY = surface_xy(T7, gm)                                 # (nsec, R, nt, 2)
    _, _, (i1, i2) = profile()
    r5 = lambda a: (round(float(a[0]), 5), round(float(a[1]), 5))
    secs = []
    for i, z in enumerate(zs):
        teeth = [([r5(q) for q in T7[i, k, :6]], [r5(q) for q in XY[i, k, i1:i2 + 1]]) for k in range(T7.shape[1])]
        secs.append(f"    ({round(float(z), 4)}, {teeth!r})")
    nl = chr(10)
    code = SCRIPT.format(ID=ID, TITLE=TITLE, R=T7.shape[1], NSEC=len(zs), SECTIONS="[" + nl + ("," + nl).join(secs) + "," + nl + "]")
    out = os.path.join(HERE, 'fusion', ID); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, f'{ID}.py'), 'w', encoding='utf-8').write(code)
    json.dump({"autodeskProduct": "Fusion", "type": "script", "author": "", "description": {"": ""}, "version": "",
               "supportedOS": "windows|mac", "editEnabled": True}, open(os.path.join(out, f'{ID}.manifest'), 'w'), indent=1)
    return os.path.join(out, f'{ID}.py')
