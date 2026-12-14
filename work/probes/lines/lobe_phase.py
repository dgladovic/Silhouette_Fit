"""Do the remaining misfits follow the LOBE position (tip vs neck)? For every drawn line point assigned to a model line (D2):
lobe phase = (r - r_min) / (r_max - r_min) of the M14 section at that rib and height (0 = neck, 1 = lobe tip). Per height band
and lobe-phase bin: position residual (both edges together, ribs x 100) and groove-width residual (+ edge minus - edge).
Also the model's own tooth width (chord) vs lobe phase, and the drawn line spacing per bin. usage: lobe_phase.py FIELD.json"""
import os, sys, numpy as np
os.environ.setdefault('SNAP_MERGE', '1')
import snap_fit as S
from axis_check import load
IF = S.IF; F, GW, g, d34 = load(sys.argv[1]); Rr, m = IF.run_view('front', F, g, 0.0, GW)
s, z, res, kind, wres = S.assign(Rr, GW)
A = IF.A0; ra = np.linalg.norm(A[:, :, 6], axis=-1)                                   # (nz, R) apex radius
ph = (ra - ra.min(1, keepdims=True)) / (ra.max(1, keepdims=True) - ra.min(1, keepdims=True))
iz = np.clip(np.round(z / (IF.Z[1] - IF.Z[0])).astype(int), 0, len(IF.Z) - 1); ir = np.round(s).astype(int) % IF.R
p = ph[iz, ir]; gl = np.clip(IF.field_at(GW, s, z), *IF.GWLIM)
bands = [(0, 40, 'bottom 0-40'), (40, 120, 'waist 40-120'), (120, 160, 'upper 120-160'), (160, 190, 'top 160-190')]
pb = [0, 0.25, 0.5, 0.75, 1.01]; nm = ['neck', 'n-mid', 't-mid', 'tip']
f = lambda v: '    --' if np.isnan(v) else f"{v:+6.1f}"
print('position residual (ribs x100)                     | groove-width residual (ribs x100)                 | model groove width GW (ribs x100)')
print('band            ' + ' '.join(f"{n:>6s}" for n in nm) + '         | ' + ' '.join(f"{n:>6s}" for n in nm) + '        | ' + ' '.join(f"{n:>6s}" for n in nm))
for z0, z1, name in bands:
    a1, a2, a3 = [], [], []
    for lo, hi in zip(pb[:-1], pb[1:]):
        q = (z >= z0) & (z < z1) & (p >= lo) & (p < hi) & np.isfinite(res)
        a1.append(np.median(res[q]) * 100 if q.sum() > 100 else np.nan)
        qp, qm = q & (kind > 0), q & (kind < 0)
        a2.append((np.median(res[qp]) - np.median(res[qm])) * 100 if qp.sum() > 50 and qm.sum() > 50 else np.nan)
        a3.append(np.median(gl[q]) * 100 if q.sum() > 100 else np.nan)
    print(f"{name:15s} " + ' '.join(map(f, a1)) + '         | ' + ' '.join(map(f, a2)) + '        | ' + ' '.join(map(f, a3)))
# correlation over all points (per traced cell is not needed for a first look)
q = np.isfinite(res); qp, qm = q & (kind > 0), q & (kind < 0)
print('points per phase bin:', [int(((p >= lo) & (p < hi) & q).sum()) for lo, hi in zip(pb[:-1], pb[1:])])
