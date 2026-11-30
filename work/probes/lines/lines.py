"""
Line renderer + line metric (step 1 of the 'ribs in their bands' approach, 2026-11-30).

The drawings are hidden-line renders of the ribbed surface: every rib (triangle tooth) shows its two base lines
(valleys, shared with the neighbours) and its ridge line (apex). Thickness only means lines overlap.
This module renders the model the same way and compares line against line:

  render(shape, st, view)  -> per-tooth valley / ridge polylines in image px, visible flags (hidden-line removal through a
                              tooth-id buffer), silhouette mask, tooth-id buffer, z buffer
  metric(...)              -> per 10 mm segment: model->drawn and drawn->model mean distance (mm), and the share of
                              drawn line points within 0.3 mm of a model line ('contained')
Views: 'front' (orthographic, camera at -Y, front canvas calibration) and 'v34' (the model's fitted 3/4 camera).
"""
import os, sys, numpy as np, cv2
from scipy.signal import find_peaks
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study as S, score as SC, geometry as G, targets as T, plots as PL

K = 2                      # render buffers at K x image resolution
DZ = 0.5                   # mm between rendered heights


# ------------------------------------------------------------------------------------------------ views
def view_setup(view, cam=None):
    if view == 'front':
        img, col, row = PL._front_px()
        c = T.front()['calib']
        proj = lambda P: np.stack([col(P[..., 0]), row(P[..., 2])], -1)
        depth = lambda P: P[..., 1]                                   # camera at -Y: larger y = farther
        mm_per_px = 0.5 * (c['mm_per_px_x'] + c['mm_per_px_z'])
        z_of_row = lambda r: c['PLANE_Z'] + c['V_OFF'] + c['H_MM'] * (1 - (np.asarray(r, float) + 0.5) / img.shape[0])
        return dict(img=img, proj=proj, depth=depth, mm_per_px=mm_per_px, z_of_row=z_of_row)
    src = cv2.imread(os.path.join(T.TDIR, 'view34', 'image.png'), cv2.IMREAD_UNCHANGED)
    if src.shape[2] == 4:
        a = src[:, :, 3:4].astype(float) / 255; src = (src[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
    img = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
    az, el = np.radians(cam[0]), np.radians(cam[1])
    proj = lambda P: SC.project(P, cam)
    depth = lambda P: (P[..., 0] * np.sin(az) + P[..., 1] * np.cos(az)) * np.cos(el) - (P[..., 2] - 95) * np.sin(el)
    return dict(img=img, proj=proj, depth=depth, mm_per_px=1.0 / cam[2], z_of_row=None)


# ------------------------------------------------------------------------------------------------ model render
def render(shape, st, view, cam=None, teeth=None, V=None):
    """teeth: optional function Z -> (nz, T, 7, 2) world points of ALL teeth around (overrides the kernel layout)."""
    V = V or view_setup(view, cam)
    H, W = V['img'].shape
    Z = np.arange(0.0, 190.0 + 1e-9, DZ)
    if teeth is None:
        Q = G.points(shape, Z, st, built=True)                     # (nz, N, 7, 2) one quarter
        A = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1)   # (nz, 4N, 7, 2), tooth t = q*N + i
    else:
        A = teeth(Z)
    N = A.shape[1] // 4
    P3 = lambda xy: np.concatenate([xy, np.broadcast_to(Z[:, None], xy.shape[:-1])[..., None]], -1)
    p1, ap, p2 = P3(A[:, :, 0]), P3(A[:, :, 6]), P3(A[:, :, 5])      # (nz, 4N, 3)
    # faces: two flanks per tooth between consecutive heights
    quads, qid, qz = [], [], []
    for a, b in ((p1, ap), (ap, p2)):
        q4 = np.stack([a[:-1], b[:-1], b[1:], a[1:]], 2)             # (nz-1, 4N, 4, 3)
        quads.append(q4.reshape(-1, 4, 3))
        qid.append(np.broadcast_to(np.arange(A.shape[1])[None, :], q4.shape[:2]).reshape(-1))
        qz.append(np.broadcast_to(((Z[:-1] + Z[1:]) / 2)[:, None], q4.shape[:2]).reshape(-1))
    quads, qid, qz = np.concatenate(quads), np.concatenate(qid), np.concatenate(qz)
    uv = V['proj'](quads) * K
    d = V['depth'](quads).mean(1)
    N4 = A.shape[1]
    idbuf = np.full((H * K, W * K), -1, np.int32); zbuf = np.full((H * K, W * K), np.nan, np.float32)
    for k in np.argsort(-d):                                          # painter: far -> near
        pts = np.round(uv[k] * 4).astype(np.int32)
        cv2.fillPoly(idbuf, [pts], int(qid[k]), shift=2)
        cv2.fillPoly(zbuf, [pts], float(qz[k]), shift=2)
    sil = cv2.morphologyEx((idbuf >= 0).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0

    def visible(poly_uv, allowed):
        """per-point visibility: the id buffer around the point shows one of the allowed teeth."""
        c = np.clip(np.round(poly_uv * K).astype(int), 0, [W * K - 1, H * K - 1])
        out = np.zeros(len(c), bool)
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                cc = np.clip(c + [dx, dy], 0, [W * K - 1, H * K - 1])
                w = idbuf[cc[:, 1], cc[:, 0]]
                out |= np.isin(w, allowed)
        return out
    lines = []                                                        # (type, tooth, uv (nz,2), z, visible)
    NT = A.shape[1]
    for t in range(NT):
        prev = (t - 1) % NT
        for typ, pts, allowed in (('valley', p1[:, t], [prev, t]), ('ridge', ap[:, t], [t])):
            uvl = V['proj'](pts)
            lines.append((typ, t, uvl, Z, visible(uvl, allowed)))
    return dict(V=V, lines=lines, idbuf=idbuf, zbuf=zbuf, sil=sil, N=N)


# ------------------------------------------------------------------------------------------------ drawn lines
def drawn(view, V):
    img = V['img']; H, W = img.shape
    if view == 'front':
        rows = np.arange(H); z = V['z_of_row'](rows)
        hw = T.half_width(np.clip(z, 0, 190))
        c = T.front()['calib']
        ok_row = (z >= 0.5) & (z <= 189.5)
        mask = np.zeros_like(img, bool)
        for r in np.nonzero(ok_row)[0]:
            x0 = c['axis_col_px'] - (hw[r] + 0.8) / c['mm_per_px_x']; x1 = c['axis_col_px'] + (hw[r] + 0.8) / c['mm_per_px_x']
            mask[r, int(max(min(x0, x1), 0)):int(min(max(x0, x1), W))] = True
    else:
        dark = (img < 140).astype(np.uint8)
        closed = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        ff = closed.copy(); cv2.floodFill(ff, np.zeros((H + 2, W + 2), np.uint8), (0, 0), 2)
        m = (ff != 2).astype(np.uint8)
        n, lab, st_, _ = cv2.connectedComponentsWithStats(m)
        mask = lab == 1 + np.argmax(st_[1:, 4])
        mask[586:] = False; mask[:40] = False
        mask = cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    pts = []
    for r in range(H):
        cols = np.nonzero(mask[r])[0]
        if len(cols) < 3: continue
        prof = 255 - img[r, cols.min():cols.max() + 1].astype(float)
        pk, _ = find_peaks(prof, prominence=25, distance=2)
        pts += [(cols.min() + c, r) for c in pk]
    pts = np.array(pts, float)
    darkmask = (img < 128) & mask
    return dict(points=pts, mask=mask, dark=darkmask)


# ------------------------------------------------------------------------------------------------ metric
def metric(R, D, contained_mm=0.3):
    V = R['V']; H, W = V['img'].shape; mmpx = V['mm_per_px']
    # model line image (visible parts + silhouette) at image resolution
    mlines = np.zeros((H, W), np.uint8)
    msamples = []
    for typ, t, uv, z, vis in R['lines']:
        for a, b, va, vb, za in zip(uv[:-1], uv[1:], vis[:-1], vis[1:], z[:-1]):
            if va and vb:
                cv2.line(mlines, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), 1, 1)
                msamples.append((a[0], a[1], za))
    sil = cv2.resize(R['sil'].astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
    mlines |= sil
    msamples = np.array(msamples)
    dt_model = cv2.distanceTransform(1 - mlines, cv2.DIST_L2, 3) * mmpx
    dt_drawn = cv2.distanceTransform(1 - D['dark'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    # z of every drawn point: front from the row, 3/4 from the model z buffer
    dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int)
    if V['z_of_row'] is not None:
        dz = V['z_of_row'](r)
    else:
        zb = R['zbuf'][np.clip(r * K, 0, H * K - 1), np.clip(c * K, 0, W * K - 1)]
        dz = zb
    d_dm = dt_model[r, c]
    mc = np.clip(np.round(msamples[:, :2]).astype(int), 0, [W - 1, H - 1])
    d_md = dt_drawn[mc[:, 1], mc[:, 0]]
    seg = []
    for j in range(19):
        z0, z1 = 10 * j, 10 * j + 10
        a = (dz >= z0) & (dz < z1) & np.isfinite(dz); b = (msamples[:, 2] >= z0) & (msamples[:, 2] < z1)
        seg.append(dict(id=f"S{j + 1:02d}", drawn_to_model=float(d_dm[a].mean()) if a.any() else None,
                        model_to_drawn=float(d_md[b].mean()) if b.any() else None,
                        contained=float(np.mean(d_dm[a] <= contained_mm) * 100) if a.any() else None, n=int(a.sum())))
    ok = np.isfinite(dz)
    rec = float(np.mean(d_dm[ok] <= contained_mm) * 100)                 # recall: drawn lines with a model line nearby
    prec = float(np.mean(d_md <= contained_mm) * 100)                    # precision: model lines with a drawn line nearby
    tot = dict(drawn_to_model=float(d_dm[ok].mean()), model_to_drawn=float(d_md.mean()), contained=rec,
               precision=prec, f1=float(2 * rec * prec / (rec + prec)) if rec + prec > 0 else 0.0)
    return dict(seg=seg, tot=tot, mlines=mlines, dt_model=dt_model)


# ------------------------------------------------------------------------------------------------ overlay
def overlay(R, D, path, title, crop=None, scale=1.0):
    V = R['V']; img = V['img']; H, W = img.shape
    S_ = K
    base = cv2.resize(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), (W * S_, H * S_), interpolation=cv2.INTER_NEAREST)
    out = (base.astype(float) * 0.5 + 255 * 0.5).astype(np.uint8)
    out[R['sil']] = (0, 140, 0)
    for typ, t, uv, z, vis in R['lines']:
        colr = (220, 80, 0) if typ == 'valley' else (0, 0, 225)          # valley blue, ridge red
        for a, b, va, vb in zip(uv[:-1], uv[1:], vis[:-1], vis[1:]):
            if va and vb:
                cv2.line(out, tuple(np.round(a * S_).astype(int)), tuple(np.round(b * S_).astype(int)), colr, 1, cv2.LINE_AA)
    if crop is not None:
        x0, y0, x1, y1 = crop
        out = out[int(y0 * S_):int(y1 * S_), int(x0 * S_):int(x1 * S_)]
    if scale != 1.0:
        out = cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    bar = np.full((34, out.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title + "   grey = drawing, BLUE = model valley (base) lines, RED = model ridge (apex) lines, GREEN = model silhouette",
                (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(path, np.vstack([bar, out]))


# ------------------------------------------------------------------------------------------------ coloured bands
def bands(R, path, title, crop=None):
    import colorsys
    V = R['V']; img = V['img']; H, W = img.shape
    idb = R['idbuf']; NT = int(idb.max()) + 1; N = NT // 4
    base = cv2.resize(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), (W * K, H * K), interpolation=cv2.INTER_NEAREST).astype(float)
    over = base.copy()

    def colour(t):
        q, i = divmod(t, N); h = (i * 0.618034) % 1.0
        r, g, b = colorsys.hls_to_rgb(h, (0.42, 0.55, 0.36, 0.62)[q % 4], 0.85)
        return int(b * 255), int(g * 255), int(r * 255)
    for t in range(NT):
        over[idb == t] = colour(t)
    out = 0.55 * over + 0.45 * base
    dark = cv2.resize(img, (W * K, H * K), interpolation=cv2.INTER_NEAREST) < 110
    out[dark] *= 0.3
    out = out.astype(np.uint8)
    for t in range(NT):
        ys, xs = np.nonzero(idb == t)
        if len(ys) < 400:
            continue
        k = np.argmin((ys - np.median(ys)) ** 2 + (xs - np.median(xs)) ** 2); q, i = divmod(t, N)
        for c_, th in (((255, 255, 255), 3), ((0, 0, 0), 1)):
            cv2.putText(out, f"{q + 1}-{i + 1:02d}", (int(xs[k]) - 14, int(ys[k]) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, c_, th, cv2.LINE_AA)
    if crop is not None:
        x0, y0, x1, y1 = crop
        out = out[int(y0 * K):int(y1 * K), int(x0 * K):int(x1 * K)]
    bar = np.full((30, out.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title + "   one colour per rib (both flanks), numbered quarter-rib; dark = drawn lines",
                (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(path, np.vstack([bar, out]))
