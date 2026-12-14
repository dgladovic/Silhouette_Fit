"""Which parameter should vary where? Residual of every drawn line point to the model line it is assigned to (snap_fit's
whole-line assignment), signed along the surface (ribs), per segment and across the width (x / half-width bins).
Signatures: same shift at all x = TWIST/rotation of the section; centre vs sides differ = spacing / depth (sides see the
groove walls); left vs right opposite = tooth TILT / asymmetry (occlusion of one wall); edges moving apart = groove WIDTH.
usage: residual_split.py FIELD.json"""
import os, sys, numpy as np
os.environ.setdefault('SNAP_MERGE', '1')
import snap_fit as S
from axis_check import load
IF = S.IF; F, GW, g, d34 = load(sys.argv[1]); Rr, m = IF.run_view('front', F, g, 0.0, GW)
s, z, res, kind, wres = S.assign(Rr, GW)
# x position of each used point: recompute via sbuf lookup is lossy; instead redo assign bookkeeping on the drawn points
rr = np.clip(S.PR * S.K, 0, Rr['sbuf'].shape[0] - 1); cc = np.clip(S.PC * S.K, 0, Rr['sbuf'].shape[1] - 1)
sp = Rr['sbuf'][rr, cc].astype(float)
xh = (S.PC - S._mid[S.PR]) / np.array([0.5 * (np.nonzero(S.D['mask'][r])[0].max() - np.nonzero(S.D['mask'][r])[0].min()) if S.D['mask'][r].any() else np.nan for r in range(S.D['mask'].shape[0])])[S.PR]
# map used points back: match by (s, z) exact values
key = dict(((round(a, 6), round(b, 6)), i) for i, (a, b) in enumerate(zip(sp, S.ZP)) if np.isfinite(a) and np.isfinite(b))
xi = np.array([xh[key.get((round(a, 6), round(b, 6)), 0)] for a, b in zip(s, z)])
bins = [-0.75, -0.45, -0.15, 0.15, 0.45, 0.75]; names = ['left', 'l-mid', 'centre', 'r-mid', 'right']
pitch = None
print('median signed residual (ribs x 100) of crease-assigned points  |  groove-width residual (+ = edges apart) ')
print('seg   ' + ' '.join(f"{n:>7s}" for n in names) + '  | ' + ' '.join(f"{n:>7s}" for n in names))
for k in range(19):
    sel = (z >= 10 * k) & (z < 10 * k + 10) & np.isfinite(res)
    row1, row2 = [], []
    for a, b in zip(bins[:-1], bins[1:]):
        q = sel & (xi >= a) & (xi < b); row1.append(np.median(res[q]) * 100 if q.sum() > 50 else np.nan)
        qp, qm = q & (kind > 0), q & (kind < 0)
        row2.append((np.median(res[qp]) - np.median(res[qm])) * 100 if qp.sum() > 30 and qm.sum() > 30 else np.nan)
    f = lambda v: '     --' if np.isnan(v) else f"{v:+7.1f}"
    print(f"S{k+1:02d}  " + ' '.join(map(f, row1)) + '  | ' + ' '.join(map(f, row2)))
