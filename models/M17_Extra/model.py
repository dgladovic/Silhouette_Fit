"""
M17_Extra ("M17 - Extra") — M16's smooth tooth and Fusion export, with the rib layout and groove width from ONE
13-number GROOVE-WIDTH LAW, the same on all four lobes (work/hand_trace/groove_law_combined.py, 2026-12-14),
fitted to the gates (line count, axis rule, line match, F1) AND the user's three hand traces of the front drawing.
Not the same model as models/M17_lobe_tooth (the other line of work); named by the user.
  * M14 surface (M11 NURBS section, radius, twist; 23 arc-spaced ribs per quarter = Grasshopper Divide Curve) INCLUDING
    the kernel orientation offset orient_deg (params value 29, -0.72 deg), which M16's export dropped (oriented_shape()).
  * Groove law (rib units; k = rib index, phi = (k mod 23) / 23, lam = lobe phase 0 neck .. 1 tip, from the section radius):
      right groove edge  E(k)    = k + c(phi),  c = c0 + c1 cos 2 pi phi + s1 sin 2 pi phi       (fixed with height)
      groove width       gw(u,z) = A(z) + B_neck (1 - lam) + Bz_neck (1 - lam) z / 190 + C_sin sin 2 pi phi, clip 0.06..0.97
      -> valley shift F = c - gw / 2 (left edge, slides left as the groove widens with height), GW = gw.
    Tabulated in E0_fit/field.json on knots every rib x 5 mm, evaluated C2 (periodic cubic around, cubic up) as fitted.
  * SMOOTH TOOTH (as M16): M15 profile (hs 0.3, p 4) convolved with a Gaussian of sigma 0.06 rib; local groove width by a
    smooth power remap of the across-rib coordinate.
  * d34: 3/4-view-only orientation offset (rib units), not part of the geometry.
Fusion: MODE tooth (default) = one loft per tooth (tooth spline + V base, even/odd teeth in separate sketches, split retry,
build log) — M16's export that built 92 of 92 teeth (F8-1); sections every 5 mm (= the field knots).
"""
import os, json, importlib.util
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
import geometry as G
import study as S

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('m14_base', os.path.join(os.path.dirname(HERE), 'M14_rhino_ribspacing', 'model.py'))
M14 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(M14)

ID = 'M17_Extra'
TITLE = 'M17 - Extra: M14 + one groove-width law for all 4 lobes (13 numbers, gates + hand traces) + M16 smooth tooth (2026-12-14)'
SOURCE = 'work/hand_trace/groove_law_combined.py + DESIGN_NOTES_2026-12-14.md (outside the docs workflow); base models/M14_rhino_ribspacing; tooth + export from M16'
SETTINGS = dict(M14.SETTINGS, sections=dict(mode='uniform_z', count=39))   # Fusion sections every 5 mm = the field knots
NAMES, P0, LB, UB = M14.NAMES, M14.P0, M14.LB, M14.UB
shape, penalty, constraints = M14.shape, M14.penalty, M14.constraints


def oriented_shape(p):
    """M14 shape WITH the orientation offset (29th value). A kernel-wrapped module (study.load_model) already applies it in
    shape(); a plain import does not (M16's pitfall) - then it is applied here, exactly as study._wrap_orient does."""
    p = np.asarray(p, float); n = len(M14.P0)
    if globals().get('_orient') or len(p) == n: return shape(p)
    sh = shape(p[:n]); o = float(p[n])
    out = S.Shape(sh.r0, (lambda z, f=sh.twist: f(z) + o), sh.rho, getattr(sh, 'zt', None), getattr(sh, 'uth', None))
    for a in ('rib_phase', 'rib_spacing'):
        if hasattr(sh, a): setattr(out, a, getattr(sh, a))
    return out
BASE_DEPTH = 2.5                              # mm: Fusion V base (p1 -> point under the tooth centre -> p2) this far below the chord: wide profile corners at the valleys
                                              # (M16 1.5 mm; this model's wide flat groove bottoms leave the valley flat -> 1.5 mm gave corners down to 18 deg, 2.5 mm >= 29 deg)
END_PIN = 0.0                                 # 0 = no extra point next to each valley (the 2026-12-13 pin points sat 5-80 um from the valley -> Fusion lofts failed, F7-1 83/92)
NPT = 14                                      # profile points per tooth in the Fusion spline (valley ... crest ... before next valley)

_FIELD = {}


def field():
    if not _FIELD:
        _FIELD.update(json.load(open(os.path.join(HERE, 'E0_fit', 'field.json'))))
        for k in ('UK', 'ZK', 'F', 'GW'): _FIELD[k] = np.array(_FIELD[k], float)
    return _FIELD


# ------------------------------------------------------------------------------------------------ C2 field
_FINE = {}
FU, FZ = 0.25, 1.0


def _fine(key, R):
    if key not in _FINE:
        f = field(); A = f[key]; UK, ZK = f['UK'], f['ZK']; du = UK[1] - UK[0]
        uk = np.r_[UK, UK[-1] + du]; Ap = np.concatenate([A, A[:1]], 0)
        uf = np.arange(0, R, FU); zf = np.arange(0, ZK[-1] + 1e-9, FZ)
        Au = CubicSpline(uk, Ap, axis=0, bc_type='periodic')(uf)
        _FINE[key] = CubicSpline(ZK, Au, axis=1)(zf)
    return _FINE[key]


def field_at(key, u, z, R):
    """C2 field value (periodic cubic in u, cubic in z), evaluated on a 1/4-rib x 1 mm grid with bilinear lookup
    (identical to work/probes/lines/smoothfield.py)."""
    Gf = _fine(key, R); nuf, nzf = Gf.shape
    fu = (np.asarray(u, float) % R) / FU; i0 = np.floor(fu).astype(int); a = fu - i0; i1 = (i0 + 1) % nuf; i0 %= nuf
    fz = np.clip(np.asarray(z, float) / FZ, 0, nzf - 1 - 1e-9); j0 = np.floor(fz).astype(int); b = fz - j0
    return Gf[i0, j0] * (1 - a) * (1 - b) + Gf[i1, j0] * a * (1 - b) + Gf[i0, j0 + 1] * (1 - a) * b + Gf[i1, j0 + 1] * a * b


def design_teeth(sh, Z, extra=0.0):
    """(nz, R, 7, 2) tooth points (p1, 4 base points, p2, apex) of ALL quarters at heights Z, layout field applied, and
    (nz, R) local groove width (fraction of the pitch)."""
    Z = np.atleast_1d(np.asarray(Z, float))
    Q0 = G.points(sh, Z, SETTINGS, built=False)
    A0 = np.concatenate([Q0 @ G.QROT[q].T for q in range(4)], axis=1)
    nz, R = A0.shape[:2]
    B = A0[:, :, :5].reshape(nz, R * 5, 2)
    HV = np.linalg.norm(A0[:, :, 6] - 0.5 * (A0[:, :, 0] + A0[:, :, 5]), axis=-1)
    ch = A0[:, :, 5] - A0[:, :, 0]; pp0 = np.stack([ch[..., 1], -ch[..., 0]], -1)
    sgn = np.sign(np.mean(np.sum(pp0 * (A0[:, :, 6] - 0.5 * (A0[:, :, 0] + A0[:, :, 5])), -1)))
    f = field(); k = np.arange(R + 1)
    d = field_at('F', k[None, :], Z[:, None], R) + extra
    u0 = k[None, :-1] + d[:, :-1]; u1 = k[None, 1:] + d[:, 1:]
    uj = u0[..., None] + (u1 - u0)[..., None] * (np.arange(6) / 5.0)
    x = uj * 5.0; i0 = np.floor(x).astype(int); fr = (x - i0)[..., None]
    zi = np.arange(nz)[:, None, None]
    P = B[zi, i0 % (R * 5)] * (1 - fr) + B[zi, (i0 + 1) % (R * 5)] * fr
    p1, p2 = P[:, :, 0], P[:, :, 5]; c = p2 - p1
    pp = sgn * np.stack([c[..., 1], -c[..., 0]], -1); pp /= np.linalg.norm(pp, axis=-1, keepdims=True)
    apex = 0.5 * (p1 + p2) + HV[..., None] * pp
    gm = np.clip(field_at('GW', np.arange(R)[None, :] + 0.5, Z[:, None], R), *f['gw_lim'])
    return np.concatenate([P, apex[:, :, None]], 2), gm


def built_teeth(sh, Z, extra=0.0):
    """As built in Fusion: tooth points and groove width at the section heights, cubic spline along z (loft simulator)."""
    zs = np.asarray(G.section_heights(sh, SETTINGS), float)
    T, gm = design_teeth(sh, zs, extra)
    Z = np.clip(np.atleast_1d(np.asarray(Z, float)), zs[0], zs[-1])
    return CubicSpline(zs, T, axis=0)(Z), CubicSpline(zs, gm, axis=0)(Z)


# ------------------------------------------------------------------------------------------------ smooth tooth
def _piece_h(t, w, hs, p):
    tt = np.minimum(t % 1.0, 1 - t % 1.0)
    u = np.clip((0.5 - tt) / (0.5 - w), 0, 1)
    return np.where(tt < w, hs * tt / max(w, 1e-9), hs + (1 - hs) * (1 - u ** p))


def smooth_h(t, w=None):
    """smooth tooth height (0 valley .. 1 crest) at reference across-rib coordinate t (identical to rounded.smooth_h)."""
    f = field(); pr = f['profile']; w = f['g_ref'] / 2 if w is None else w
    tf = np.arange(2000) / 2000.0
    hf = gaussian_filter1d(_piece_h(tf, w, pr['hs'], pr['p']), pr['sigma'] * 2000, mode='wrap')
    hf = (hf - hf.min()) / (hf.max() - hf.min())
    return np.interp(np.asarray(t) % 1.0, np.r_[tf, 1.0], np.r_[hf, hf[0]])


def remap(t, gm):
    """reference t -> actual across-rib position for local groove width gm (smooth power map, symmetric about 0.5)."""
    w0 = field()['g_ref'] / 2; w = np.asarray(gm)[..., None] / 2
    gam = np.log(2 * w) / np.log(2 * w0)
    tt = np.minimum(t, 1 - t); loc = 0.5 * (2 * tt) ** gam
    return np.where(t <= 0.5, loc, 1 - loc)


def surface_xy(T7, gm, t=None):
    """(nz, R, nt, 2) smooth-tooth surface points; default t = NPT points per tooth from the valley (t = 0) up to,
    not including, the next valley."""
    f = field(); t = fusion_tooth_t(T7, gm)[..., :-1] if t is None else np.asarray(t, float)
    t = t[None, None, :] if t.ndim == 1 else t                  # shared (n,) or per tooth (nz, R, n)
    h = smooth_h(t); Tl = remap(t, gm)
    p1, p2, ap = T7[:, :, 0], T7[:, :, 5], T7[:, :, 6]
    nrm = (ap - 0.5 * (p1 + p2)) * f['profile'].get('Hrel', 1.0)
    return p1[:, :, None] + Tl[..., None] * (p2 - p1)[:, :, None] + h[..., None] * nrm[:, :, None]   # from the chord (as fitted)


def inv_remap(x, gm):
    """actual across-rib position x (0..1) -> reference t (inverse of remap); gm (...,) per tooth, x (..., n)."""
    w0 = field()['g_ref'] / 2; gam = np.log(np.asarray(gm, float))[..., None] / np.log(2 * w0)
    x = np.asarray(x, float); xx = np.minimum(x, 1 - x); tt = 0.5 * (2 * np.clip(xx, 0, 0.5)) ** (1.0 / gam)
    return np.where(x <= 0.5, tt, 1 - tt)


MIX = 0.5                                     # share of the fit points spaced by true curve length (rest: even in position across the rib)


def dense_t(gm, n=2001):
    """(nz, R, n) reference t per tooth for samples EVEN IN ACTUAL POSITION across the rib. M16's even-in-t reference was
    fine for its grooves (<= 0.55 of the pitch); with this model's wide grooves (up to 0.77) the power remap is so steep at
    the valley that even-in-t samples near the valley land ~0.6 mm apart (and the export's fit points crowd at the crest)."""
    return inv_remap(np.broadcast_to(np.linspace(0, 1, n), np.shape(gm) + (n,)), gm)


def fusion_tooth_t(T7, gm, n=None, mix=None):
    """(nz, R, n + 1) across-rib samples 0..1 PER TOOTH: MIX by equal length along that tooth's true curve, the rest even in
    actual position across the rib (M16: even in reference t). Returned as reference t (what surface_xy takes)."""
    n = NPT if n is None else n; mix = MIX if mix is None else mix; u = np.linspace(0, 1, n + 1); xd = np.linspace(0, 1, 2001)
    gm = np.broadcast_to(np.asarray(gm, float), T7.shape[:2])
    X = np.empty(T7.shape[:2] + (n + 1,))
    for i in range(T7.shape[0]):                                # one section at a time (memory)
        D = surface_xy(T7[i:i + 1], gm[i:i + 1], dense_t(gm[i:i + 1]))[0]
        L = np.concatenate([np.zeros((D.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(D, axis=1), axis=-1), -1)], -1)
        for k in range(D.shape[0]):
            X[i, k] = mix * np.interp(u * L[k, -1], L[k], xd) + (1 - mix) * u
    X[..., 0], X[..., -1] = 0.0, 1.0
    return inv_remap(X, gm)


def fusion_t(n=None, aspect=0.3):
    """NPT + 1 across-rib samples 0..1 spaced by EQUAL LENGTH along the tooth curve (h scaled by aspect = rib height / pitch),
    so the steep groove rim gets more points and the Fusion spline does not overshoot below the base."""
    n = NPT if n is None else n; tf = np.linspace(0, 1, 2001); h = smooth_h(tf) * aspect
    L = np.r_[0, np.cumsum(np.hypot(np.diff(tf), np.diff(h)))]
    m = n - 1 if END_PIN > 0 else n + 1
    t = 0.5 * (np.interp(np.linspace(0, L[-1], m), L, tf) + np.linspace(0, 1, m))   # half equal-length, half even
    return np.sort(np.r_[t, END_PIN, 1 - END_PIN]) if END_PIN > 0 else t   # optional pin point next to each valley


def fusion_bases(T7):
    """(nz, R, 3, 2) V base for the Fusion tooth profiles: p1, a point BASE_DEPTH mm below the chord midpoint (inner side),
    p2. p1, p2 are the valley points of the outer surface (unchanged); the base only closes the profile, it is not visible."""
    p1, p2, ap = T7[:, :, 0], T7[:, :, 5], T7[:, :, 6]
    un = ap - 0.5 * (p1 + p2); un = un / np.linalg.norm(un, axis=-1, keepdims=True)
    mid = 0.5 * (p1 + p2) - BASE_DEPTH * un
    return np.stack([p1, mid, p2], 2)


def base_at(T7, Tl):
    """point on the tooth's base polyline (6 points, equal steps in the layout coordinate) at across-rib position Tl."""
    x = np.clip(Tl * 5.0, 0, 5 - 1e-9); j = np.floor(x).astype(int); fr = (x - j)[..., None]
    B = T7[:, :, :6]; zi = np.arange(B.shape[0])[:, None, None]; ri = np.arange(B.shape[1])[None, :, None]
    return B[zi, ri, j] * (1 - fr) + B[zi, ri, j + 1] * fr


# ------------------------------------------------------------------------------------------------ Fusion export
SCRIPT = r'''"""
Fusion script generated by models/M17_Extra/model.py — {ID}: {TITLE}
Do not edit the table by hand; re-export from the model instead.
MODE 'tooth' (default, fast): every tooth = V base (p1 -> point {DEPTH} mm under the tooth -> p2, 2 lines) + ONE smooth tooth
spline p1 -> crest -> p2 ({NPT} + 1 points), one small loft per tooth ({R} lofts). Even and odd teeth are drawn in separate
sketches, so neighbouring teeth never touch inside a sketch. A loft that fails is retried in pieces (split in halves down to
2 sections). Everything is written to {ID}_build_log.txt next to this script.
MODE 'ring': ONE closed spline through {NP} points per section, one loft (no seams) -- very slow in Fusion (20+ min).
"""
import adsk.core, adsk.fusion, traceback, os, time

MODE = 'tooth'
# per section: (z mm, [points around the lamp, world mm])
SECTIONS = {SECTIONS}
BASES = {BASES}
R, NPT = {R}, {NPT}
try:
    LOG = os.path.join(os.path.dirname(os.path.realpath(__file__)), '{ID}_build_log.txt')
except NameError:
    LOG = os.path.join(os.path.expanduser('~'), '{ID}_build_log.txt')


def run(context):
    ui = None; log = []; t0 = time.time()
    def say(m):
        log.append(m)
        try:
            open(LOG, 'w').write(chr(10).join(log) + chr(10))
        except:
            pass
    try:
        app = adsk.core.Application.get(); ui = app.userInterface
        root = adsk.fusion.Design.cast(app.activeProduct).rootComponent
        P3 = lambda p: adsk.core.Point3D.create(p[0] / 10.0, p[1] / 10.0, 0)
        say('{ID} build, MODE ' + MODE + ', ' + str(len(SECTIONS)) + ' sections, ' + str(R) + ' teeth')
        stacks = [[] for _ in range(1 if MODE == 'ring' else R)]
        for si, ((z, pts), (_, bases)) in enumerate(zip(SECTIONS, BASES)):
            pi = root.constructionPlanes.createInput()
            pi.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(z / 10.0))
            plane = root.constructionPlanes.add(pi); plane.isLightBulbOn = False
            if MODE == 'tooth':
                for par in (0, 1):                       # even / odd teeth in separate sketches
                    sk = root.sketches.add(plane); sk.isLightBulbOn = False; sk.isComputeDeferred = True
                    fs = sk.sketchCurves.sketchFittedSplines; lines = sk.sketchCurves.sketchLines
                    ks = list(range(par, R, 2)); cents = []
                    for k in ks:
                        b = bases[k]
                        bl = [lines.addByTwoPoints(P3(b[0]), P3(b[1]))]
                        for j in range(2, len(b)): bl.append(lines.addByTwoPoints(bl[-1].endSketchPoint, P3(b[j])))
                        c = adsk.core.ObjectCollection.create(); c.add(bl[0].startSketchPoint)
                        for p in pts[k * NPT + 1:(k + 1) * NPT]: c.add(P3(p))
                        c.add(bl[-1].endSketchPoint); fs.add(c)
                        q = pts[k * NPT:(k + 1) * NPT] + [b[1]]
                        xs = [p[0] for p in q]; ys = [p[1] for p in q]
                        cents.append(((min(xs) + max(xs)) / 20.0, (min(ys) + max(ys)) / 20.0))
                    sk.isComputeDeferred = False
                    profs = []
                    for pr in sk.profiles:
                        bb = pr.boundingBox
                        profs.append(((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, pr))
                    if len(profs) != len(ks):
                        say('section %d z %.1f %s: %d profiles for %d teeth' % (si, z, 'odd' if par else 'even', len(profs), len(ks)))
                    for k, (cx, cy) in zip(ks, cents):  # match each tooth to its profile by bounding-box centre
                        best = min(profs, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
                        d = ((best[0] - cx) ** 2 + (best[1] - cy) ** 2) ** 0.5 * 10
                        if d > 0.5: say('section %d z %.1f tooth %d: nearest profile %.2f mm off' % (si, z, k, d))
                        stacks[k].append(best[2])
            else:
                sk = root.sketches.add(plane); sk.isLightBulbOn = False; sk.isComputeDeferred = True
                c = adsk.core.ObjectCollection.create()
                for p in pts: c.add(P3(p))
                s = sk.sketchCurves.sketchFittedSplines.add(c); s.isClosed = True
                sk.isComputeDeferred = False
                stacks[0].append(max(sk.profiles, key=lambda pr: pr.areaProperties().area))
        say('sketches done in %.0f s' % (time.time() - t0))
        lofts = root.features.loftFeatures

        def build(k, secs, i0):                          # loft; on failure split in halves (shared section) down to 2 sections
            li = lofts.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation); li.isSolid = True
            for pr in secs: li.loftSections.add(pr)
            try:
                lofts.add(li); return 1, 0
            except Exception as e:
                msg = str(e).strip().splitlines()[-1][:160] if str(e).strip() else 'error'
                if len(secs) <= 2:
                    say('tooth %d sections %d-%d (z %.1f-%.1f): FAILED: %s' % (k, i0, i0 + len(secs) - 1, SECTIONS[i0][0], SECTIONS[i0 + len(secs) - 1][0], msg))
                    return 0, 1
                say('tooth %d sections %d-%d: loft failed (%s) -> split' % (k, i0, i0 + len(secs) - 1, msg))
                m = len(secs) // 2
                a = build(k, secs[:m + 1], i0); b = build(k, secs[m:], i0 + m)
                return a[0] + b[0], a[1] + b[1]

        whole = 0; split = []; holes = []
        for k, st in enumerate(stacks):
            ok, bad = build(k, st, 0)
            if ok == 1 and bad == 0: whole += 1
            else: split.append(k)
            if bad: holes.append(k)
        say('lofts done in %.0f s: %d of %d teeth in one loft, %d split into pieces %s, teeth with a missing piece: %s'
            % (time.time() - t0, whole, len(stacks), len(split), split, holes or 'none'))
        ui.messageBox('{ID} (%s mode): %d of %d teeth in one loft; split: %s; missing pieces: %s.%sLog: %s%sRun DumpCanvas to measure.'
                      % (MODE, whole, len(stacks), split or 'none', holes or 'none', chr(10), LOG, chr(10)))
    except:
        say('Failed: ' + traceback.format_exc())
        if ui: ui.messageBox('Failed:' + chr(10) + traceback.format_exc())
'''


def section_points(p=None):
    if p is None:
        p = json.load(open(os.path.join(HERE, 'E0_fit', 'params.json')))['values']
    sh = oriented_shape(p)
    zs = np.asarray(G.section_heights(sh, SETTINGS), float)
    T7, gm = design_teeth(sh, zs)
    XY = surface_xy(T7, gm)                                 # (nsec, R, NPT, 2), teeth in order around the lamp
    return zs, XY.reshape(len(zs), -1, 2), T7.shape[1]


def export_fusion(p=None):
    zs, PTS, R = section_points(p)
    if p is None:
        p = json.load(open(os.path.join(HERE, 'E0_fit', 'params.json')))['values']
    T7, _ = design_teeth(oriented_shape(p), zs)
    r5 = lambda a: (round(float(a[0]), 4), round(float(a[1]), 4))
    nl = chr(10)
    secs = [f"    ({round(float(z), 4)}, {[r5(q) for q in PTS[i]]!r})" for i, z in enumerate(zs)]
    FB = fusion_bases(T7)
    bases = [f"    ({round(float(z), 4)}, {[[r5(q) for q in FB[i, k]] for k in range(R)]!r})" for i, z in enumerate(zs)]
    code = SCRIPT.format(ID=ID, TITLE=TITLE, R=R, NPT=NPT, DEPTH=BASE_DEPTH, NP=PTS.shape[1], NSEC=len(zs),
                         SECTIONS="[" + nl + ("," + nl).join(secs) + "," + nl + "]",
                         BASES="[" + nl + ("," + nl).join(bases) + "," + nl + "]")
    out = os.path.join(HERE, 'fusion', ID); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, f'{ID}.py'), 'w', encoding='utf-8').write(code)
    json.dump({"autodeskProduct": "Fusion", "type": "script", "author": "", "description": {"": ""}, "version": "",
               "supportedOS": "windows|mac", "editEnabled": True}, open(os.path.join(out, f'{ID}.manifest'), 'w'), indent=1)
    return os.path.join(out, f'{ID}.py')
