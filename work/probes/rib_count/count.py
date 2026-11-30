"""Count drawn rib lines in the front and 3/4 drawings and convert to ribs per quarter using M11's fitted surface.
For each sampled image row: dark-line peaks along a stretch of the shade that faces the camera; the same stretch is
mapped (through M11 + camera) to quarter-arc fractions f; ribs per quarter = peaks / |Δf|."""
import sys, os, json, numpy as np, cv2
from scipy.signal import find_peaks
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study as S, score as SC, geometry as G, targets as T, plots as PL
from bases import TH

m, p, cam = S.load_E0(os.path.join(ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p)
Z = np.arange(5.0, 186.0, 0.5); tb = G.Tables(sh, Z)
NT = 2400; th_all = np.linspace(0, 2 * np.pi, NT, endpoint=False)
pts, fr = [], []
for i, z in enumerate(Z):                          # bare base surface (no teeth), all 4 quarters, quarter-arc fraction f
    loc = np.mod(th_all, np.pi / 2); q = np.floor(th_all / (np.pi / 2))
    rho = np.interp(loc, TH, tb.rho[i]); S_ = np.interp(loc, TH, tb.S[i]) / tb.S[i][-1]
    a = th_all + np.radians(tb.rot[i]); r = tb.r0[i] * rho
    pts.append(np.c_[r * np.cos(a), r * np.sin(a), np.full(NT, z)]); fr.append(q + S_)
P = np.concatenate(pts); F = np.concatenate(fr)


def peaks(profile):
    prof = cv2.GaussianBlur(profile.astype(np.float32).reshape(1, -1), (3, 1), 0).ravel()
    pk, _ = find_peaks(prof, prominence=25, distance=2)
    return pk


def unwrap_span(f):
    f = np.unwrap(f * 2 * np.pi / 4) * 4 / (2 * np.pi)
    return abs(f[-1] - f[0])


res = {}
# ---- front: rows at given z, columns where the surface faces the camera (y < 0), |x| < 0.55 * half width
img, col, row = PL._front_px()
out = []
for z in (25, 40, 55, 70, 140, 160):
    sel = (np.abs(P[:, 2] - z) < 0.26) & (P[:, 1] < 0)
    x, f = P[sel, 0], F[sel]
    o = np.argsort(x); x, f = x[o], f[o]
    w = T.half_width(np.array([z]))[0] * 0.55
    xs = np.linspace(-w, w, 400); fs = np.interp(xs, x, np.unwrap(f * np.pi / 2) * 2 / np.pi)
    r_ = int(round(float(row(z)))); c0, c1 = int(col(-w)), int(col(w))
    prof = 255 - img[r_ - 1:r_ + 2, min(c0, c1):max(c0, c1)].mean(0)
    n = len(peaks(prof)); span = abs(fs[-1] - fs[0])
    out.append(dict(z=z, lines=n, quarter_span=round(span, 3), per_quarter=round(n / span, 1)))
res['front'] = out
# ---- 3/4: z-buffer projection, then rows through the front face
v = T.view34(); src = cv2.imread(os.path.join(T.TDIR, 'view34', 'image.png'), cv2.IMREAD_UNCHANGED)
if src.shape[2] == 4:
    a_ = src[:, :, 3:4].astype(float) / 255; src = (src[:, :, :3] * a_ + 255 * (1 - a_)).astype(np.uint8)
g34 = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
uv = SC.project(P, cam)
az, el = np.radians(cam[0]), np.radians(cam[1])
y1 = P[:, 0] * np.sin(az) + P[:, 1] * np.cos(az); depth = y1 * np.cos(el) - (P[:, 2] - 95) * np.sin(el)
ci, ri = np.round(uv[:, 0]).astype(int), np.round(uv[:, 1]).astype(int)
H, W = g34.shape; ok = (ci >= 0) & (ci < W) & (ri >= 0) & (ri < H)
zb = np.full((H, W), np.inf); fb = np.full((H, W), np.nan)
o = np.argsort(-depth[ok])                         # far first, near overwrites
for c, r_, d, f in zip(ci[ok][o], ri[ok][o], depth[ok][o], F[ok][o]):
    zb[r_, c] = d; fb[r_, c] = f
out = []
for r_ in (220, 280, 340, 400, 460):
    cols = np.where(np.isfinite(fb[r_]))[0]
    if len(cols) < 20: continue
    c0, c1 = cols.min() + int(0.25 * (cols.max() - cols.min())), cols.max() - int(0.25 * (cols.max() - cols.min()))
    seg = fb[r_, c0:c1]; good = np.isfinite(seg)
    span = unwrap_span(seg[good])
    prof = 255 - g34[r_ - 1:r_ + 2, c0:c1].astype(float).mean(0)
    n = len(peaks(prof))
    out.append(dict(row=r_, lines=n, quarter_span=round(span, 3), per_quarter=round(n / span, 1) if span > 0.05 else None))
res['view34'] = out
print(json.dumps(res, indent=1))
json.dump(res, open(os.path.join(os.path.dirname(__file__), 'rib_count.json'), 'w'), indent=1)
