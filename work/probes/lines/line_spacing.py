"""Spacing between neighbouring drawn lines along a front row, in model rib units (surface coordinate at the line centres),
central 70 %. Per segment: histogram + median; lines per rib = 1 / median spacing."""
import os, json, numpy as np, warnings
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
V, D, th = IF.views()['front']; K = RD.K
Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, IF.prof(g, GW=GW), V=V, teeth=IF.teeth(F, 0.0))
sb = Rr['sbuf']; H, W = D['mask'].shape; zr = V['z_of_row'](np.arange(H)); SP = {j: [] for j in range(19)}; PX = {j: [] for j in range(19)}
for r in range(0, H, 2):
    if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
    cc = np.nonzero(D['mask'][r])[0]
    if len(cc) < 24: continue
    a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
    idx = np.nonzero(D['dark'][r, lo:hi])[0]
    if len(idx) < 3: continue
    br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; cen = lo + 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
    s = sb[r * K, np.round(cen * K).astype(int)].astype(float)
    ds = np.diff(s); ds = np.where(ds > 46, ds - 92, np.where(ds < -46, ds + 92, ds)); ds = np.abs(ds)
    good = np.isfinite(ds) & (ds < 2.5); SP[int(zr[r] // 10)] += list(ds[good]); PX[int(zr[r] // 10)] += list(np.diff(cen)[good] * V['mm_per_px'])
bins = np.linspace(0, 1.6, 17)
print("spacing (ribs) bins: " + ' '.join(f"{x:.1f}" for x in bins[:-1:2]))
for j in range(19):
    a = np.array(SP[j]); h, _ = np.histogram(a, bins); h = h / max(h.max(), 1)
    bar = ''.join(' .:-=+*#%@'[min(9, int(v * 9.99))] for v in h)
    print(f"S{j+1:02d} |{bar}| median {np.median(a):.2f} rib = {np.median(PX[j]):.2f} mm on screen, mean {a.mean():.2f}  -> lines per rib {1/np.mean(a):.2f}")
