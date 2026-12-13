"""Where across the rib do the drawn front lines sit, per segment? t = model surface coordinate mod 1 at each drawn point
(0 = valley / groove centre, 0.5 = crest), central 70 % of the row, layout icp_field_pen146.json (smooth tooth)."""
import os, json, numpy as np, warnings
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD
e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
V, D, th = IF.views()['front']; K = RD.K
Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, IF.prof(g, GW=GW), V=V, teeth=IF.teeth(F, 0.0))
dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int)
s = Rr['sbuf'][np.clip(r * K, 0, Rr['sbuf'].shape[0] - 1), np.clip(c * K, 0, Rr['sbuf'].shape[1] - 1)].astype(float)
z = V['z_of_row'](r)
ext = np.full((D['mask'].shape[0], 2), np.nan)
for rr in np.unique(r):
    cc = np.nonzero(D['mask'][rr])[0]
    if len(cc): ext[rr] = cc.min(), cc.max()
pos = np.abs(c - ext[r].mean(1)) / np.maximum(0.5 * (ext[r, 1] - ext[r, 0]), 1)
ok = np.isfinite(s) & np.isfinite(z) & (pos < 0.7)
gm = np.clip(IF.field_at(GW, s, z), *IF.GWLIM)
t = ((s % 1.0) + 0.5) % 1.0 - 0.5                     # -0.5..0.5, 0 = valley
np.savez('rib_position.npz', t=t[ok], z=z[ok], s=s[ok], gm=gm[ok])
bins = np.linspace(-0.5, 0.5, 21); cen = 0.5 * (bins[1:] + bins[:-1])
print("t bins (0 = groove centre, +-0.5 = crest):  " + ' '.join(f"{x:+.2f}"[1:] if x >= 0 else f"{x:+.2f}" for x in cen[::2]))
for j in range(19):
    m = ok & (z >= 10 * j) & (z < 10 * j + 10)
    h, _ = np.histogram(t[m], bins); h = h / h.max()
    bar = ''.join(' .:-=+*#%@'[min(9, int(v * 9.99))] for v in h)
    print(f"S{j+1:02d}  median groove width {np.median(gm[m]):.2f}  |{bar}|  n {m.sum()}")
