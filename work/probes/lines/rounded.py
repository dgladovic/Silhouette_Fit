"""Rounded-rib line renderer (idea 1, 2026-12-01).

Hypothesis (photos 2/4 + viewdep.py): the ribs are SCALLOPS (wide rounded crest, narrow groove), and the drawn lines are
what a CAD line drawing (Rhino Make2D style) shows: visible CREASES (groove shoulders / groove bottom) plus OCCLUDING
CONTOURS (where a rounded crest turns away from the camera; view-dependent).

Rib cross-section, per tooth of the kernel layout (t = 0 / 1 at the kernel valleys p1 / p2, 0.5 at the apex):
    P(t) = p1 + t (p2 - p1) + H_rel * h(t) * (apex - mid)
    groove  0 <= t < w (w = g/2):   h = hs * t / w                       (V groove, bottom at the valley)
    crest   w <= t <= 0.5:          h = hs + (1 - hs) * (1 - u^p),  u = (0.5 - t) / (0.5 - w)
    mirrored for t > 0.5.   g = 0, hs = 0, p = 1  ->  the current sharp triangle tooth.
prof = dict(g, hs, p, Hrel=1.0, creases=('shoulder', 'bottom', 'ridge'), contours=True, M=crest strips per half)

render(...) returns a line image (image resolution), the z of every line pixel, and the z buffer, so the same two-sided
metric as lines.metric can be computed (metric(...) below, same definitions: recall = drawn points within d of a model
line, precision = model line pixels within d of a dark drawn pixel, F1).
"""
import os, sys, copy, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, geometry as G

K = L.K
SHARP = dict(g=0.0, hs=0.0, p=1.0, Hrel=1.0, creases=('bottom', 'ridge'), contours=True, M=4)


def profile(prof):
    """t samples (0..1) and normalised heights h(t); crease t values by kind."""
    if prof.get('asym'):                                      # asymmetric TRIANGLE: valley t = 0, apex at t = a0 (= g)
        a0 = float(prof['g']); t = np.unique(np.r_[np.linspace(0, a0, 5), np.linspace(a0, 1, 9)])
        h = np.where(t <= a0, t / a0, (1 - t) / (1 - a0))
        return t, h, dict(bottom=[0.0], apex=[a0], ridge=[a0])
    g, hs, p, M = prof['g'], prof['hs'], prof['p'], int(prof.get('M', 6))
    w = g / 2
    sig = float(prof.get('sigma', 0.0))                      # >0: smooth tooth (corners of the piecewise profile rounded)
    tg = np.linspace(0.0, w, 5 if sig > 0 else 3)[:-1] if w > 0 else np.zeros(0)
    tc = w + (0.5 - w) * (1 - np.cos(np.linspace(0, np.pi / 2, M + 1)))      # denser near the crest top
    t_half = np.r_[tg, tc]
    h_half = np.where(t_half < w, hs * t_half / max(w, 1e-9), 0.0)
    u = np.clip((0.5 - t_half) / (0.5 - w), 0, 1)
    h_half = np.where(t_half >= w, hs + (1 - hs) * (1 - u ** p), h_half)
    if sig > 0:
        h_half = smooth_h(t_half, w, hs, p, sig)
    t = np.r_[t_half, 1 - t_half[::-1][1:]]
    h = np.r_[h_half, h_half[::-1][1:]]
    cr = dict(bottom=[0.0], shoulder=([w, 1 - w] if w > 0 else []), ridge=([0.5] if p <= 1.0 + 1e-9 else []))
    if prof.get('tlines'):                                   # free line positions across the rib (drawn as creases)
        tl = [float(x) % 1.0 for x in prof['tlines']]
        tn = np.unique(np.r_[t, tl]); h = np.interp(tn, t, h); t = tn; cr['tlines'] = tl
    return t, h, cr


def piece_h(t, w, hs, p):
    """piecewise reference profile (straight groove wall to the shoulder, round crest), t in [0, 1], symmetric."""
    tt = np.minimum(t % 1.0, 1 - t % 1.0)
    u = np.clip((0.5 - tt) / (0.5 - w), 0, 1)
    return np.where(tt < w, hs * tt / max(w, 1e-9), hs + (1 - hs) * (1 - u ** p))


def smooth_h(t, w, hs, p, sig):
    """smooth tooth: the piecewise profile convolved (periodic, period 1 rib) with a Gaussian of width sig (rib units),
    renormalised to 0..1. C-infinity, flat at the valley and at the crest, rounded rims; max curvature stays near t = w."""
    tf = np.arange(2000) / 2000.0
    hf = gaussian_filter1d(piece_h(tf, w, hs, p), sig * 2000, mode='wrap')
    hf = (hf - hf.min()) / (hf.max() - hf.min())
    return np.interp(np.asarray(t) % 1.0, np.r_[tf, 1.0], np.r_[hf, hf[0]])


def remap_power(t, w0, w):
    """smooth monotone remap of the across-rib coordinate moving t = w0 to w (per tooth), symmetric about 0.5."""
    gam = np.log(2 * w) / np.log(2 * w0)
    tt = np.minimum(t, 1 - t); loc = 0.5 * (2 * tt) ** gam
    return np.where(t <= 0.5, loc, 1 - loc)


def surface(shape, st, prof, Z, phase=0.0, teeth=None):
    """(nz, R, nt, 3) world points of the whole surface (R = 4N ribs), plus the profile."""
    def shifted(ph):
        if not callable(ph) and not ph:
            return shape
        f = shape.rib_phase; sh = copy.copy(shape)
        sh.rib_phase = (lambda z, f=f: f(z) + ph(z)) if callable(ph) else (lambda z, f=f: f(z) + ph)
        return sh
    if teeth is not None:
        A = teeth                                                                  # (nz, R, 7, 2) given layout
    else:
        phs = list(phase) if isinstance(phase, (list, tuple)) else [phase] * 4      # one phase per quarter allowed
        cache = {}
        for q in range(4):
            key = id(phs[q]) if callable(phs[q]) else phs[q]
            if key not in cache: cache[key] = G.points(shifted(phs[q]), Z, st, built=True)
        A = np.concatenate([cache[id(phs[q]) if callable(phs[q]) else phs[q]] @ G.QROT[q].T for q in range(4)], axis=1)
    p1, p2, ap = A[:, :, 0], A[:, :, 5], A[:, :, 6]
    t, h, cr = profile(prof)
    T = np.broadcast_to(t[None, None, :], p1.shape[:2] + (len(t),))
    if prof.get('gmap') is not None:                         # local groove width per (z, rib): remap t, keep h per sample
        w0 = prof['g'] / 2; w = (np.asarray(prof['gmap']) / 2)[..., None]
        tt = np.minimum(t, 1 - t)[None, None, :]
        if prof.get('asym'):                                  # move the apex a0 -> local a (piecewise linear)
            a0 = prof['g']; a = np.asarray(prof['gmap'])[..., None]; tt3 = t[None, None, :]
            T = np.where(tt3 <= a0, tt3 * a / a0, a + (tt3 - a0) * (1 - a) / (1 - a0))
        elif prof.get('sigma'):
            T = remap_power(t[None, None, :], w0, w)
        else:
            loc = np.where(tt <= w0, tt * w / w0, w + (tt - w0) * (0.5 - w) / (0.5 - w0))
            T = np.where(t[None, None, :] <= 0.5, loc, 1 - loc)
    nrm = (ap - 0.5 * (p1 + p2)) * prof.get('Hrel', 1.0)
    if prof.get('arcbase') is not None:                      # M16 fix: height from the base curve, + clearance (mm)
        x = np.clip(np.broadcast_to(T, p1.shape[:2] + (len(t),)) * 5.0, 0, 5 - 1e-9); j = np.floor(x).astype(int); fr = (x - j)[..., None]
        zi = np.arange(A.shape[0])[:, None, None]; ri = np.arange(A.shape[1])[None, :, None]
        base = A[zi, ri, j] * (1 - fr) + A[zi, ri, j + 1] * fr
        un = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True)
        xy = base + h[None, None, :, None] * nrm[:, :, None] + float(prof['arcbase']) * np.sin(np.pi * T)[..., None] * un[:, :, None]
    else:
        xy = p1[:, :, None] + T[..., None] * (p2 - p1)[:, :, None] + h[None, None, :, None] * nrm[:, :, None]
    P = np.concatenate([xy, np.broadcast_to(Z[:, None, None, None], xy.shape[:-1] + (1,))], -1)
    return P, (t, T), cr, A.shape[1]


def facing(P, V, view, cam):
    """(nz, R) how much the rib's base surface faces the camera (1 = head on, 0 = grazing), from chord x height tangent."""
    p1, p2 = P[:, :, 0], P[:, :, -1]; mid = 0.5 * (p1 + p2)
    T1 = p2 - p1; T2 = np.gradient(mid, axis=0)
    n = np.cross(T1, T2); rad = np.concatenate([mid[..., :2], np.zeros(mid.shape[:-1] + (1,))], -1)
    n *= np.sign(np.sum(n * rad, -1, keepdims=True)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if view == 'front':
        vdir = np.array([0.0, 1.0, 0.0])
    else:
        az, el = np.radians(cam[0]), np.radians(cam[1])
        vdir = np.array([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), -np.sin(el)])
    return -(n @ vdir)


def render(shape, st, view, cam, prof, V=None, phase=0.0, teeth=None):
    V = V or L.view_setup(view, cam)
    H, W = V['img'].shape; HK, WK = H * K, W * K
    Z = np.arange(0.0, 190.0 + 1e-9, L.DZ)
    P, (t, T), cr, R = surface(shape, st, prof, Z, phase, teeth)
    nz, _, nt, _ = P.shape
    # quads between consecutive heights and consecutive profile samples
    q = np.stack([P[:-1, :, :-1], P[:-1, :, 1:], P[1:, :, 1:], P[1:, :, :-1]], 3).reshape(-1, 4, 3)
    ri = np.broadcast_to(np.arange(R)[None, :, None], (nz - 1, R, nt - 1)).reshape(-1)
    tm = ((T[:-1, :, :-1] + T[:-1, :, 1:]) / 2).reshape(-1)
    zm = np.broadcast_to(((Z[:-1] + Z[1:]) / 2)[:, None, None], (nz - 1, R, nt - 1)).reshape(-1)
    uv = V['proj'](q) * K; d = V['depth'](q).mean(1)
    pts = np.round(uv * 4).astype(np.int32)
    qbuf = np.full((HK, WK), -1, np.int32)
    for k in np.argsort(-d):                                                    # painter: far -> near
        cv2.fillPoly(qbuf, [pts[k]], int(k), shift=2)
    cov = qbuf >= 0
    sbuf = np.where(cov, ri[qbuf] + tm[qbuf], np.nan).astype(np.float32)         # surface coordinate around (ribs)
    zbuf = np.where(cov, zm[qbuf], np.nan).astype(np.float32)
    # ---- occluding contours + outline: neighbouring buffer pixels that are not neighbours on the surface
    edge = np.zeros((HK, WK), bool); outl = np.zeros((HK, WK), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a_s, b_s = sbuf[:HK - dy, :WK - dx], sbuf[dy:, dx:]
        a_z, b_z = zbuf[:HK - dy, :WK - dx], zbuf[dy:, dx:]
        ds = np.abs(a_s - b_s); ds = np.minimum(ds, R - ds)
        jump = (ds > prof.get('ds_thr', 0.35)) | (np.abs(a_z - b_z) > 2.0)
        both = np.isfinite(a_s) & np.isfinite(b_s)
        o = ~both & (np.isfinite(a_s) | np.isfinite(b_s))                        # outline (surface / background)
        jump &= both
        if not prof.get('contours', True):
            jump[:] = False
        edge[:HK - dy, :WK - dx] |= jump; edge[dy:, dx:] |= jump
        outl[:HK - dy, :WK - dx] |= o; outl[dy:, dx:] |= o
    # ---- visible creases: polylines over z, visible where the buffer shows that place of that rib
    cimg = np.zeros((HK, WK), np.uint8)
    for kind in prof.get('creases', ()):
        for tc in cr.get(kind, []):
            j = int(np.argmin(np.abs(t - tc)))                       # exact: tlines are inserted in t
            pts3 = P[:, :, j]                                                    # (nz, R, 3)
            uvl = V['proj'](pts3) * K                                            # (nz, R, 2)
            c = np.clip(np.round(uvl).astype(int), 0, [WK - 1, HK - 1])
            target = np.arange(R)[None, :] + T[:, :, j]
            ftau = prof.get('facing_max', {}).get(round(float(t[j]), 4))      # draw this line only where facing < tau
            vis = np.zeros(c.shape[:2], bool)
            for ox in (-2, 0, 2):
                for oy in (-2, 0, 2):
                    cc = np.clip(c + [ox, oy], 0, [WK - 1, HK - 1])
                    s = sbuf[cc[..., 1], cc[..., 0]]
                    dd = np.abs(s - target); dd = np.minimum(dd, R - dd)
                    vis |= np.isfinite(s) & (dd < 0.12)
            if ftau is not None:
                vis &= facing(P, V, view, cam) < ftau
            for r in range(R):
                v = vis[:, r]; u = uvl[:, r]
                for i in np.nonzero(v[:-1] & v[1:])[0]:
                    cv2.line(cimg, tuple(np.round(u[i]).astype(int)), tuple(np.round(u[i + 1]).astype(int)), 1, 1)
    pool = lambda b: b.reshape(H, K, W, K).any(axis=(1, 3))     # image px = line if any of its K x K buffer px is
    inner = pool(edge | (cimg > 0)); lim = inner | pool(outl)
    zimg = np.nanmean(zbuf.reshape(H, K, W, K), axis=(1, 3)) if np.isfinite(zbuf).any() else None
    return dict(V=V, lines_img=lim, inner_img=inner, zimg=zimg, zbuf=zbuf, sbuf=sbuf, R=R)


def metric(Rr, D, contained_mm):
    V = Rr['V']; H, W = V['img'].shape; mmpx = V['mm_per_px']
    ml = Rr['lines_img'].astype(np.uint8)
    dt_model = cv2.distanceTransform(1 - ml, cv2.DIST_L2, 3) * mmpx
    dt_drawn = cv2.distanceTransform(1 - D['dark'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int)
    dz = V['z_of_row'](r) if V['z_of_row'] is not None else Rr['zbuf'][np.clip(r * K, 0, H * K - 1), np.clip(c * K, 0, W * K - 1)]
    ok = np.isfinite(dz)
    rec = float(np.mean(dt_model[r[ok], c[ok]] <= contained_mm) * 100)
    yy, xx = np.nonzero(Rr['inner_img'])                     # precision on the rib lines only (as lines.metric)
    zl = Rr['zimg'][yy, xx]; inside = np.isfinite(zl) & (zl >= 0.5) & (zl <= 189.5)
    prec = float(np.mean(dt_drawn[yy[inside], xx[inside]] <= contained_mm) * 100)
    seg = []
    for j in range(19):
        a = ok & (dz >= 10 * j) & (dz < 10 * j + 10)
        seg.append(float(np.mean(dt_model[r[a], c[a]] <= contained_mm) * 100) if a.any() else None)
    return dict(recall=rec, precision=prec, f1=2 * rec * prec / (rec + prec) if rec + prec else 0.0, seg=seg)
