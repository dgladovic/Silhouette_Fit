"""Apply the measured drift map (drift_map.py: drawn - model rib phase per 10 mm x 4-rib cell, equal-arc rib units) to a
layout field: every knot (u, z) is located on the lamp (its valley point -> equal-arc coordinate c), the smoothed phase
correction at (z, c) is added to F. Cells with weak drawn coherence get no correction."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1').items(): os.environ.setdefault(k, v)
from scipy.ndimage import gaussian_filter
import icp_field as IF
from place_rule import coords
SRC, MAP, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; SIG = float(os.environ.get('DRIFT_SIG', 0.7)); RMIN = float(os.environ.get('DRIFT_RMIN', 0.25))
e = json.load(open(SRC)); F = np.array(e['F']); d = np.load(MAP)
Q = d['Md'] / d['Mm']; Wt = np.where(np.isfinite(Q) & (d['R'] >= RMIN), d['R'], 0.0); Q = np.where(Wt > 0, Q / np.abs(Q), 0)
pad = lambda A: np.concatenate([A[:, -3:], A, A[:, :3]], 1)                    # periodic around the lamp (23 bins)
Qs = (gaussian_filter(pad(Q.real * Wt), SIG) + 1j * gaussian_filter(pad(Q.imag * Wt), SIG))[:, 3:-3]; Ws = gaussian_filter(pad(Wt), SIG)[:, 3:-3]
corr = np.where(Ws > 0.08, np.angle(Qs) / (2 * np.pi), 0.0)                    # (19 z bands, 23 c bins)
T = IF.teeth(F, 0.0); nzz = len(IF.Z); added = np.zeros_like(F)
for j, zk in enumerate(IF.ZK):
    zi = int(np.argmin(np.abs(IF.Z - zk))); P, col, C = coords(float(IF.Z[zi]))
    for i, uk in enumerate(IF.UK):
        p = T[zi, int(uk) % IF.R, 0]; c = C['arc'][np.argmin(np.sum((P - p) ** 2, 1))] % 92
        zb = np.clip((zk - 5) / 10, 0, 18); b0 = int(np.floor(zb)); b1 = min(b0 + 1, 18); w = zb - b0
        cb = int(c // 4) % 23
        added[i, j] = (1 - w) * corr[b0, cb] + w * corr[b1, cb]
F2 = F + float(os.environ.get('DRIFT_SCALE', 1.0)) * added
print(f"correction: mean |{np.abs(added).mean():.3f}| max {np.abs(added).max():.3f} rib; knots changed > 0.1: {(np.abs(added) > 0.1).mean()*100:.0f} %")
e['F'] = F2.tolist(); e['drift_from'] = MAP; json.dump(e, open(OUT, 'w'))
