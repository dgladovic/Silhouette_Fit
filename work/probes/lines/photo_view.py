"""Photo as a third view (2026-12-13): reference/2.webp through the calibrated camera (work/probes/photos/camera_2.json).
Groove detection is unreliable on the white lamp, so the photo is used through its brightness pattern: along each image row
the photo brightness is resampled against the model surface coordinate s (rib units), shading removed (1.5-rib Gaussian), and
the f = 1 cycle/rib component is taken in windows of WIN ribs. Its phase gives the groove offset photo - model (ribs; grooves =
brightness minima; + = the model valleys must move to +s), its amplitude a weight.
  cells(F, GW)   -> (S, W) knot-grid corrections and weights for the ICP layout update
  score(F, GW)   -> dict(phase_ok %, mean |offset|, per-segment |offset|): photo agreement, for the fit score / gate."""
import os, sys, json, numpy as np, cv2, warnings
warnings.filterwarnings('ignore')
from scipy.ndimage import gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD
sys.path.insert(0, os.path.join(ROOT, 'models', '_common')); import score as SC
cam = json.load(open(os.path.join(ROOT, 'work', 'probes', 'photos', os.environ.get('PHOTO_CAM', 'camera_2.json'))))['cam']
_im = cv2.imread(os.path.join(ROOT, 'reference', '2.webp'), cv2.IMREAD_UNCHANGED)
GRAY = cv2.cvtColor(_im[..., :3], cv2.COLOR_BGR2GRAY).astype(float)
_az, _el = np.radians(cam[0]), np.radians(cam[1])
V = dict(img=GRAY.astype(np.uint8), proj=lambda P: SC.project(P, cam), mm_per_px=1.0 / cam[2], z_of_row=None,
         depth=lambda P: (P[..., 0] * np.sin(_az) + P[..., 1] * np.cos(_az)) * np.cos(_el) - (P[..., 2] - 95) * np.sin(_el))
WIN = float(os.environ.get('PHOTO_WIN', 4.0)); SIGN = float(os.environ.get('PHOTO_SIGN', 1.0))


def render(F, GW, g):
    pr = dict(IF.prof(g, GW=GW), creases=('bottom',), contours=False)
    return RD.render(IF.SH, IF.ST, 'v34', IF.cam, pr, V=V, teeth=IF.teeth(F, 0.0))


def windows(Rr):
    """list of (s_centre, z, offset_ribs, weight) from all usable rows."""
    K = RD.K; zb = Rr['zbuf'][::K, ::K]; sb = Rr['sbuf'][::K, ::K].astype(float); out = []
    for r in range(0, GRAY.shape[0], 2):
        c = np.nonzero(np.isfinite(sb[r]))[0]
        if len(c) < 100: continue
        lo, hi = c.min() + 20, c.max() - 20
        s = sb[r, lo:hi]; v = GRAY[r, lo:hi]; z = zb[r, lo:hi]; ok = np.isfinite(s) & np.isfinite(z)
        if ok.sum() < 60: continue
        su = np.unwrap(s[ok] * 2 * np.pi / 92) * 92 / (2 * np.pi); vv = v[ok]; zz = z[ok]
        brk = np.r_[0, np.nonzero(np.abs(np.diff(su)) > 0.8)[0] + 1, len(su)]        # split at occlusion jumps
        for a, b in zip(brk[:-1], brk[1:]):
            if b - a < 40: continue
            o = np.argsort(su[a:b]); ss, vs, zs = su[a:b][o], vv[a:b][o], zz[a:b][o]
            if ss[-1] - ss[0] < WIN: continue
            grid = np.arange(ss[0], ss[-1], 0.02); vi = np.interp(grid, ss, vs); vi = vi - gaussian_filter1d(vi, 75)
            zi = np.interp(grid, ss, zs)
            for w0 in np.arange(grid[0], grid[-1] - WIN + 1e-9, WIN / 2):
                m = (grid >= w0) & (grid < w0 + WIN)
                c1 = np.sum(np.exp(-2j * np.pi * grid[m]) * vi[m]); amp = np.abs(c1) / m.sum()
                off = SIGN * (((-np.angle(c1) / (2 * np.pi) + 0.5) + 0.5) % 1.0 - 0.5)    # groove (brightness min) - model valley
                out.append((w0 + WIN / 2, float(np.median(zi[m])), off, amp))
    return np.array(out)


def cells(F, GW, g, Rr=None):
    Rr = Rr if Rr is not None else render(F, GW, g); w = windows(Rr)
    if not len(w): return np.zeros((len(IF.UK), len(IF.ZK))), np.zeros((len(IF.UK), len(IF.ZK)))
    iu = np.round(w[:, 0] / IF.DU).astype(int) % len(IF.UK); iz = np.clip(np.round(w[:, 1] / IF.DZK).astype(int), 0, len(IF.ZK) - 1)
    C = np.zeros((len(IF.UK), len(IF.ZK)), complex); W = np.zeros_like(C, dtype=float)
    np.add.at(C, (iu, iz), w[:, 3] * np.exp(2j * np.pi * w[:, 2])); np.add.at(W, (iu, iz), w[:, 3])
    S = np.where(np.abs(C) > 0, np.angle(C) / (2 * np.pi), 0.0); R = np.abs(C) / np.maximum(W, 1e-9)
    return S, np.where(R > 0.3, W, 0.0)                                   # only coherent cells


def score(F, GW, g, Rr=None):
    Rr = Rr if Rr is not None else render(F, GW, g); w = windows(Rr)
    a = np.abs(w[:, 2]); wt = w[:, 3]; seg = []
    for j in range(19):
        m = (w[:, 1] >= 10 * j) & (w[:, 1] < 10 * j + 10)
        seg.append(float(np.average(a[m], weights=wt[m])) if m.sum() > 3 else None)
    return dict(phase_ok=float(np.average(a < 0.15, weights=wt) * 100), mean_abs=float(np.average(a, weights=wt)), seg=seg, n=len(w))


if __name__ == '__main__':
    e = json.load(open(os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else 'icp_field_pen146.json')))
    F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
    for sh in (0.0, 0.2):                                                # sign check: shift the model valleys by +0.2 rib
        s = score(F + sh, GW, g); w = windows(render(F + sh, GW, g))
        print(f"model shifted {sh:+.1f}: photo ok {s['phase_ok']:.0f} %  mean |off| {s['mean_abs']:.3f}  mean signed offset {np.average(w[:,2], weights=w[:,3]):+.3f}  windows {s['n']}")
        print("   |offset| per seg: " + ' '.join('--' if v is None else f"{v:.2f}" for v in s['seg']), flush=True)


def score_cells(F, GW, g, Rr=None, du=4, dz=10):
    """cell-level photo agreement (cells du ribs x dz mm, circular mean over many rows; only coherent cells R > 0.5):
    phase_ok = % of cell weight with |offset| < 0.15 rib, mean |offset| (ribs), per-segment mean |offset|."""
    Rr = Rr if Rr is not None else render(F, GW, g); w = windows(Rr)
    iu = (w[:, 0] % 92 // du).astype(int); iz = np.clip((w[:, 1] // dz).astype(int), 0, 18); C = {}
    for a, b, o, amp in zip(iu, iz, w[:, 2], w[:, 3]): C.setdefault((a, b), []).append(amp * np.exp(2j * np.pi * o))
    rows = []
    for (a, b), v in C.items():
        if len(v) < 8: continue
        sv = np.sum(v); R = np.abs(sv) / np.sum(np.abs(v))
        if R > 0.5: rows.append((b, abs(np.angle(sv) / (2 * np.pi)), len(v)))
    rows = np.array(rows); seg = []
    for j in range(19):
        m = rows[:, 0] == j; seg.append(float(np.average(rows[m, 1], weights=rows[m, 2])) if m.any() else None)
    return dict(phase_ok=float(np.average(rows[:, 1] < 0.15, weights=rows[:, 2]) * 100), mean_abs=float(np.average(rows[:, 1], weights=rows[:, 2])), seg=seg)
