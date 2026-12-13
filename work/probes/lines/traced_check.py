"""
Traced-rib check for M14, M15, M16 (+ the snap-fit field icp_field_snap_r2.json), REVIEW_2026-12-13.md step A1.

The kernel's traced-rib metric (score.model_ribs, spread exclusions = kernel v1) follows each drawn rib from its start point
on the bottom rim (z0 = 2.15 mm) along the model rib through that point, and compares x with the drawn line every 2 mm.
M15/M16 move every rib along the section by the layout field d(k, z) (rib units). Here the rib identity is kept: the drawn
start point sits in model tooth k at fraction s at z0; above, the path stays at fraction s of tooth k, i.e. layout coordinate
    U(z) = b_k(z) + s * (b_k+1(z) - b_k(z)),   b_k = k + d(k, z)
on the M14 base polyline (the same base curve the kernel uses). With d = 0 this must reproduce the kernel's M14 number.

Also: rib-unit offset = how many ribs the drawn line is away from the model rib at that height (0 = same rib, ~±1 = the
drawn line is the model's neighbouring rib); skipped where the ribs crowd at the silhouette (x pitch < 1.5 mm per rib).

python work/probes/lines/traced_check.py      -> traced_check.json, traced_check.png (same folder)
"""
import os, sys, json, importlib.util
import numpy as np
from scipy.interpolate import CubicSpline

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import geometry as G
import score as S


def load(folder):
    spec = importlib.util.spec_from_file_location(folder, os.path.join(ROOT, 'models', folder, 'model.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


import study
# M14 through the study loader: it appends the kernel-v3 global orientation (orient_deg, last of the 29 values, -0.72 deg).
# Calling model.shape(p) directly drops it (lamp turned by 0.72 deg -> traced-rib error 0.50 instead of 0.31 mm).
# The fields were fitted on the oriented surface (icp_field.py <- scan_rounded.py <- score.load_E0).
M14 = study.load_model(os.path.join(ROOT, 'models', 'M14_rhino_ribspacing'))
M15 = load('M15_groove_field'); M16 = load('M16_smooth_groove')
p = np.array(json.load(open(os.path.join(ROOT, 'models', 'M14_rhino_ribspacing', 'E0_fit', 'params.json')))['values'])
assert len(p) == len(M14.NAMES) and M14.NAMES[-1] == 'orient_deg'
for mf in ('M15_groove_field', 'M16_smooth_groove'):
    q = np.array(json.load(open(os.path.join(ROOT, 'models', mf, 'E0_fit', 'params.json')))['values'])
    assert np.abs(q - p).max() == 0, mf + ' surface params differ from M14'
sh = M14.shape(p); st = M14.SETTINGS
R = 4 * int(st['N'])


# ------------------------------------------------------------------------------------------------ layout fields d(k, z)
def c2_field(path):
    """generic C2 field as in M16.field_at (periodic cubic in u, cubic in z, 1/4 rib x 1 mm grid, bilinear lookup)."""
    f = json.load(open(path)); A = np.array(f['F'], float); UK = np.array(f['UK'], float); ZK = np.array(f['ZK'], float)
    du = UK[1] - UK[0]; FU, FZ = 0.25, 1.0
    uk = np.r_[UK, UK[-1] + du]; Ap = np.concatenate([A, A[:1]], 0)
    uf = np.arange(0, R, FU); zf = np.arange(0, ZK[-1] + 1e-9, FZ)
    Gf = CubicSpline(ZK, CubicSpline(uk, Ap, axis=0, bc_type='periodic')(uf), axis=1)(zf)
    nuf, nzf = Gf.shape

    def at(u, z):
        fu = (np.asarray(u, float) % R) / FU; i0 = np.floor(fu).astype(int); a = fu - i0; i1 = (i0 + 1) % nuf; i0 %= nuf
        fz = np.clip(np.asarray(z, float) / FZ, 0, nzf - 1 - 1e-9); j0 = np.floor(fz).astype(int); b = fz - j0
        return Gf[i0, j0] * (1 - a) * (1 - b) + Gf[i1, j0] * a * (1 - b) + Gf[i0, j0 + 1] * (1 - a) * b + Gf[i1, j0 + 1] * a * b
    return at


SNAP = os.path.join(HERE, 'icp_field_snap_r2.json')
MODELS = {
    'M14': lambda k, z: np.zeros(np.broadcast(k, z).shape),
    'M15': lambda k, z: M15._bilinear(M15.field()['F'], k, z, R),
    'M16': lambda k, z: M16.field_at('F', k, z, R),
}
if os.path.exists(SNAP):
    MODELS['snap_r2'] = c2_field(SNAP)

# ------------------------------------------------------------------------------------------------ geometry
ribs = S.rib_set('score', True)                      # (x0, z0, zc, xd, ok): kernel v1 exclusions (tracer spread > 1 mm)
z0s = sorted({float(r[1]) for r in ribs})
allz = np.unique(np.concatenate([r[2] for r in ribs]))
zs_built = np.asarray(G.section_heights(sh, st), float)
Z = np.unique(np.r_[z0s, allz, zs_built])
zi_of = {float(z): i for i, z in enumerate(Z)}

Q0 = G.points(sh, Z, st, built=False)
A0 = np.concatenate([Q0 @ G.QROT[q].T for q in range(4)], axis=1)
assert A0.shape[1] == R
B = A0[:, :, :5].reshape(len(Z), R * 5, 2)          # M14 base polyline, 5 equal layout steps per rib


def pos(zi, U):
    x = np.asarray(U, float) * 5.0; i0 = np.floor(x).astype(int); fr = (x - i0)[..., None]
    zi = np.asarray(zi)
    return B[zi, i0 % (R * 5)] * (1 - fr) + B[zi, (i0 + 1) % (R * 5)] * fr


UD = np.arange(0, R, 0.002)

# kernel reference (M14, exact): start points and checkpoints
kern = S.model_ribs(sh, st, ribs, built=False)
starts = []
for (x0, z0, zc, xd, ok) in ribs:
    q, inv = G.rib_start(sh, st, x0, z0)
    tb = G.Tables(sh, [z0]); xs, ys = G.rib_xy(tb, st, q, inv)
    P = pos(zi_of[float(z0)], UD); d2 = np.hypot(P[:, 0] - xs[0], P[:, 1] - ys[0])
    i = int(np.argmin(d2)); assert d2[i] < 0.05, ('start not on base polyline', x0, d2[i])
    starts.append(float(UD[i]))


def path(dfun, U0, z0, zq):
    """model rib through layout coordinate U0 at z0, followed at constant tooth fraction; x, y, U at heights zq."""
    k = np.arange(R + 1)
    b0 = k + dfun(k, np.full(R + 1, z0))
    w = b0[1:] - b0[:-1]
    rel = (U0 - b0[:-1]) % R
    kk = int(np.nonzero(rel < w)[0][0]); s = rel[kk] / w[kk]
    zi = np.array([zi_of[float(z)] for z in zq])
    bk = kk + dfun(np.full(len(zq), kk), zq); bk1 = kk + 1 + dfun(np.full(len(zq), kk + 1), zq)
    U = bk + s * (bk1 - bk)
    P = pos(zi, U)
    return P[:, 0], P[:, 1], U, (kk, s)


def rib_offset(zq, U, xd):
    """drawn x -> layout coordinate on the visible front near U; returns (offset in ribs, local x pitch mm/rib)."""
    off, pitch = np.full(len(zq), np.nan), np.full(len(zq), np.nan)
    du = np.arange(-3, 3.0001, 0.01)
    for j, (z, u, x) in enumerate(zip(zq, U, xd)):
        P = pos(np.full(len(du), zi_of[float(z)]), u + du)
        g = P[:, 0] - x; vis = P[:, 1] < 0
        c = np.nonzero((np.sign(g[:-1]) != np.sign(g[1:])) & vis[:-1] & vis[1:])[0]
        i_m = len(du) // 2
        pitch[j] = abs(P[i_m + 5, 0] - P[i_m - 5, 0]) / 0.1
        if len(c):
            ci = c[np.argmin(np.abs(du[c]))]
            off[j] = du[ci] - g[ci] * (du[ci + 1] - du[ci]) / (g[ci + 1] - g[ci])
    return off, pitch


res = {}
for name, dfun in MODELS.items():
    rows = []
    for ri, ((x0, z0, zc, xd, ok), U0) in enumerate(zip(ribs, starts)):
        xm, ym, U, (kk, s) = path(dfun, U0, z0, zc)
        xb, yb, _, _ = path(dfun, U0, z0, zs_built)                  # as built: sections + cubic spline in z (kernel 'built')
        xbm = CubicSpline(zs_built, xb)(zc); ybm = CubicSpline(zs_built, yb)(zc)
        off, pitch = rib_offset(zc, U, xd)
        rows.append(dict(x0=float(x0), k=kk, s=float(s), z=zc, xd=xd, ok=ok, xm=xm, vis=ym < 0, xb=xbm, visb=ybm < 0,
                         off=off, pitch=pitch, U=U))
    res[name] = rows

# sanity: d = 0 path == kernel M14
dmax = max(np.abs(r['xm'] - km[0]).max() for r, km in zip(res['M14'], kern))
print(f"M14 check vs kernel model_ribs: max |dx| = {dmax:.4f} mm")


# ------------------------------------------------------------------------------------------------ metrics
def collect(name, common=None, built=False):
    z, e, x0, off, pit = [], [], [], [], []
    for i, r in enumerate(res[name]):
        vis = r['visb'] if built else r['vis']
        m = r['ok'] & (common[i] if common is not None else vis)
        xm = r['xb'] if built else r['xm']
        z += list(r['z'][m]); e += list((xm - r['xd'])[m]); x0 += [r['x0']] * int(m.sum())
        off += list(r['off'][m]); pit += list(r['pitch'][m])
    return np.array(z), np.array(e), np.array(x0), np.array(off), np.array(pit)


common = [np.all([res[n][i]['vis'] for n in res], 0) for i in range(len(ribs))]
out = dict(note='REVIEW_2026-12-13.md step A1: kernel traced-rib metric with the layout field applied (rib identity kept '
                'from the bottom rim). Errors in mm (model x - drawn x, front view); off = rib-unit offset of the drawn line '
                'from the model rib (|pitch| >= 1.5 mm/rib only).', check_vs_kernel_mm=float(dmax), models={})
SEG = [(f"S{j+1:02d}", 10 * j, 10 * j + 10) for j in range(19)]
for name in res:
    z, e, x0, off, pit = collect(name, common)
    zo, eo, *_ = collect(name)                                       # own visibility (as the kernel)
    zb, eb, *_ = collect(name, built=True)
    good = np.isfinite(off) & (pit >= 1.5)
    seg = []
    for sid, a, b in SEG:
        m = (z >= a) & (z < b); mo = m & good
        seg.append(dict(id=sid, n=int(m.sum()),
                        mean=float(np.abs(e[m]).mean()) if m.any() else None,
                        within1=float(np.mean(np.abs(e[m]) <= 1) * 100) if m.any() else None,
                        max=float(np.abs(e[m]).max()) if m.any() else None,
                        bias=float(e[m].mean()) if m.any() else None,
                        off_med=float(np.median(off[mo])) if mo.any() else None,
                        off_absmax=float(np.abs(off[mo]).max()) if mo.any() else None))
    up = z >= 90
    per_rib = []
    for r in res[name]:
        m = r['ok'] & r['vis']; mu = m & (r['z'] >= 90)
        g = m & np.isfinite(r['off']) & (r['pitch'] >= 1.5) & (r['z'] >= 90)
        per_rib.append(dict(x0=round(r['x0'], 2), k=r['k'], s=round(r['s'], 3), z_top=float(r['z'][m].max()) if m.any() else None,
                            mean=float(np.abs((r['xm'] - r['xd'])[m]).mean()) if m.any() else None,
                            mean_upper=float(np.abs((r['xm'] - r['xd'])[mu]).mean()) if mu.any() else None,
                            off_upper_med=float(np.median(r['off'][g])) if g.any() else None))
    out['models'][name] = dict(
        tot=dict(n=int(len(e)), mean=float(np.abs(e).mean()), within1=float(np.mean(np.abs(e) <= 1) * 100),
                 max=float(np.abs(e).max()), mean_lower=float(np.abs(e[~up]).mean()), mean_upper=float(np.abs(e[up]).mean()),
                 within1_upper=float(np.mean(np.abs(e[up]) <= 1) * 100),
                 own_vis_mean=float(np.abs(eo).mean()), own_vis_n=int(len(eo)), built_mean=float(np.abs(eb).mean()),
                 off_med_upper=float(np.median(off[good & up])), off_abs_p90_upper=float(np.percentile(np.abs(off[good & up]), 90))),
        seg=seg, ribs=per_rib)
json.dump(out, open(os.path.join(HERE, 'traced_check.json'), 'w'), indent=1)

# ------------------------------------------------------------------------------------------------ report
names = list(res)
print(f"\ncommon checkpoints (visible in all models, tracer spread <= 1 mm): n = {out['models']['M14']['tot']['n']}")
print('| Seg | ' + ' | '.join(f'{n} mean / <=1mm' for n in names) + ' | ' + ' | '.join(f'{n} off' for n in names[1:]) + ' |')
for j in range(19):
    cells = []
    for n in names:
        s = out['models'][n]['seg'][j]
        cells.append('—' if s['mean'] is None else f"{s['mean']:.2f} / {s['within1']:.0f} %")
    offs = []
    for n in names[1:]:
        s = out['models'][n]['seg'][j]
        offs.append('—' if s['off_med'] is None else f"{s['off_med']:+.2f}")
    print(f"| {SEG[j][0]} (n {out['models']['M14']['seg'][j]['n']}) | " + ' | '.join(cells) + ' | ' + ' | '.join(offs) + ' |')
for n in names:
    t = out['models'][n]['tot']
    print(f"{n:8s} all {t['mean']:.2f} mm, <=1 mm {t['within1']:.0f} %, max {t['max']:.2f} | z<90 {t['mean_lower']:.2f} | "
          f"z>=90 {t['mean_upper']:.2f} (<=1 mm {t['within1_upper']:.0f} %) | own-vis {t['own_vis_mean']:.2f} (n {t['own_vis_n']}) | "
          f"built {t['built_mean']:.2f} | rib offset z>=90 median {t['off_med_upper']:+.2f}, p90 |off| {t['off_abs_p90_upper']:.2f}")
print('\nper drawn rib, mean |err| z>=90 (mm) / median rib offset z>=90:')
print('x0      ' + '  '.join(f'{n:>16s}' for n in names))
for i in range(len(ribs)):
    cells = []
    for n in names:
        r = out['models'][n]['ribs'][i]
        cells.append('               —' if r['mean_upper'] is None else
                     f"{r['mean_upper']:6.2f} / {(r['off_upper_med'] if r['off_upper_med'] is not None else float('nan')):+5.2f}")
    print(f"{out['models']['M14']['ribs'][i]['x0']:7.2f} " + '  '.join(f'{c:>16s}' for c in cells))

# ------------------------------------------------------------------------------------------------ figure
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cv2
sys.path.insert(0, ROOT)
import measure_canvas as mc
img = cv2.imread(mc.IMG, 0)
cal = json.load(open(os.path.join(ROOT, 'targets', 'front', 'calibration.json')))
col = lambda x: cal['axis_col_px'] + np.asarray(x) / cal['mm_per_px_x']
fig, axs = plt.subplots(1, 2, figsize=(16, 11), gridspec_kw=dict(width_ratios=[1.25, 1]))
ax = axs[0]
ax.imshow(img, cmap='gray', alpha=0.55)
colors = dict(M14='tab:blue', M15='tab:orange', M16='tab:red', snap_r2='tab:purple')
for n in names:
    for r in res[n]:
        m = r['vis']
        ax.plot(col(np.where(m, r['xm'], np.nan)), mc.z_to_row(r['z']), '-', lw=1.0, color=colors[n], label=n if r is res[n][0] else None)
for r in res['M14']:
    m = r['ok']
    ax.plot(col(np.where(m, r['xd'], np.nan)), mc.z_to_row(r['z']), ':', lw=1.6, color='lime', label='drawn (traced)' if r is res['M14'][0] else None)
ax.set_xlim(col(-95), col(95)); ax.set_ylim(mc.z_to_row(-3), mc.z_to_row(192))
ax.set_title('traced drawn ribs (green dots) vs model rib through the same rim point'); ax.legend(loc='lower right'); ax.axis('off')
ax = axs[1]
zc = np.array([(a + b) / 2 for _, a, b in SEG])
for n in names:
    v = [s['mean'] if s['mean'] is not None else np.nan for s in out['models'][n]['seg']]
    ax.plot(v, zc, 'o-', color=colors[n], label=f"{n} ({out['models'][n]['tot']['mean']:.2f} mm)")
ax.axvline(1.0, color='gray', ls='--', lw=0.8); ax.set_xlabel('mean |model x - drawn x| (mm), common checkpoints'); ax.set_ylabel('z (mm)')
ax.set_title('traced-rib error per 10 mm segment'); ax.grid(alpha=0.3); ax.legend()
plt.tight_layout(); plt.savefig(os.path.join(HERE, 'traced_check.png'), dpi=110)
print('\nwrote traced_check.json, traced_check.png')
