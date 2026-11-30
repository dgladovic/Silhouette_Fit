"""Colour every model rib (tooth) of the active model over both drawings: one colour per rib (both flanks), numbered q-ii,
legend on the right. Painter's algorithm with an id buffer, so labels sit only on visible parts."""
import sys, os, colorsys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study as S, score as SC, geometry as G, targets as T, plots as PL

mid = sys.argv[1] if len(sys.argv) > 1 else 'M11_rhino_nurbs'
m, p, cam = S.load_E0(os.path.join(ROOT, 'models', mid)); sh = m.shape(p); st = m.SETTINGS
N = int(st['N']); Z = np.arange(0.0, 190.01, 1.0)
Q = G.points(sh, Z, st, built=True)                                   # (nz, N, 7, 2) one quarter
quads, ids = [], []
for q in range(4):
    R = G.QROT[q]; A = Q @ R.T                                        # quarter q
    for i in range(N):
        tid = q * N + i
        p1, ap, p2 = A[:, i, 0], A[:, i, 6], A[:, i, 5]
        for a, b in ((p1, ap), (ap, p2)):                             # the two flanks
            for j in range(len(Z) - 1):
                quads.append([(*a[j], Z[j]), (*b[j], Z[j]), (*b[j + 1], Z[j + 1]), (*a[j + 1], Z[j + 1])]); ids.append(tid)
quads = np.array(quads); ids = np.array(ids)


def colour(tid):
    q, i = divmod(tid, N)
    h = (i * 0.618034) % 1.0                                          # spread hues; quarters differ in lightness
    r, g, b = colorsys.hls_to_rgb(h, (0.42, 0.55, 0.36, 0.62)[q], 0.85)
    return int(b * 255), int(g * 255), int(r * 255)


def render(img_gray, uvfun, depthfun, title, path):
    H, W = img_gray.shape
    uv = uvfun(quads.reshape(-1, 3)).reshape(len(quads), 4, 2)
    d = depthfun(quads.reshape(-1, 3)).reshape(len(quads), 4).mean(1)
    idbuf = np.full((H, W), -1, np.int32)
    for k in np.argsort(-d):                                          # far to near
        cv2.fillPoly(idbuf, [np.round(uv[k] * 4).astype(np.int32)], int(ids[k]), shift=2)
    base = cv2.cvtColor(img_gray, cv2.COLOR_GRAY2BGR).astype(float)
    over = base.copy()
    vis_ids = [t for t in np.unique(idbuf) if t >= 0]
    for t in vis_ids:
        over[idbuf == t] = colour(t)
    out = (0.55 * over + 0.45 * base)
    dark = img_gray < 110                                             # keep the drawn lines visible on top
    out[dark] = out[dark] * 0.35
    out = out.astype(np.uint8)
    scale = max(1.0, 900 / H)
    out = cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST); idb = cv2.resize(idbuf, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    fs = 0.32 * max(1.0, out.shape[0] / 900)
    for t in vis_ids:
        ys, xs = np.nonzero(idb == t)
        if len(ys) < 60 * scale * scale: continue
        k = np.argmin((ys - np.median(ys)) ** 2 + (xs - np.median(xs)) ** 2)       # a visible pixel near the middle
        q, i = divmod(t, N); lab = f"{q + 1}-{i + 1:02d}"
        cv2.putText(out, lab, (int(xs[k]) - 12, int(ys[k]) + 4), cv2.FONT_HERSHEY_SIMPLEX, fs, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(out, lab, (int(xs[k]) - 12, int(ys[k]) + 4), cv2.FONT_HERSHEY_SIMPLEX, fs, (0, 0, 0), 1, cv2.LINE_AA)
    rows = 4 * N; lh = max(14, int(out.shape[0] / (N + 3)))
    leg = np.full((out.shape[0], 4 * 78 + 20, 3), 255, np.uint8)
    cv2.putText(leg, "rib = quarter-index", (10, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    for t in range(rows):
        q, i = divmod(t, N); x0 = 10 + q * 78; y0 = 30 + i * lh
        cv2.rectangle(leg, (x0, y0), (x0 + 22, y0 + lh - 4), colour(t), -1)
        cv2.putText(leg, f"{q + 1}-{i + 1:02d}" + ("" if t in vis_ids else " -"), (x0 + 26, y0 + lh - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 1, cv2.LINE_AA)
    full = np.hstack([out, leg])
    cv2.putText(full, title, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(path, full); print(path, f"{len(vis_ids)} ribs visible")


# front drawing: orthographic, camera at -Y (depth = y)
img, col, row = PL._front_px()
render(img, lambda P: np.c_[col(P[:, 0]), row(P[:, 2])], lambda P: P[:, 1],
       f"{m.ID} ribs on the FRONT drawing ({N} per quarter, {4 * N} total; '-' in legend = hidden)", os.path.join(HERE, f'{m.ID}_front_ribs.png'))
# 3/4 drawing: the model's fitted camera
src = cv2.imread(os.path.join(T.TDIR, 'view34', 'image.png'), cv2.IMREAD_UNCHANGED)
if src.shape[2] == 4:
    a = src[:, :, 3:4].astype(float) / 255; src = (src[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
g = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
az, el = np.radians(cam[0]), np.radians(cam[1])
dep = lambda P: (P[:, 0] * np.sin(az) + P[:, 1] * np.cos(az)) * np.cos(el) - (P[:, 2] - 95) * np.sin(el)
render(g, lambda P: SC.project(P, cam), dep, f"{m.ID} ribs on the 3/4 drawing", os.path.join(HERE, f'{m.ID}_v34_ribs.png'))
