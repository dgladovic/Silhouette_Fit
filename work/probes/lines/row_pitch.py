"""Along single front rows: drawn line spacing (mm on screen) vs the model's rib pitch on screen (mm per rib from the surface
coordinate gradient), in 8 bins across the central 70 %. Ratio pitch/spacing = lines per rib along the row."""
import os, json, numpy as np, warnings
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
V, D, th = IF.views()['front']; K = RD.K; mm = V['mm_per_px']
Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, IF.prof(g, GW=GW), V=V, teeth=IF.teeth(F, 0.0))
sb = Rr['sbuf']; H, W = D['mask'].shape; zr = V['z_of_row'](np.arange(H))
for z0 in (15, 45, 85, 115, 165, 185):
    rows = np.nonzero((zr >= z0 - 3) & (zr < z0 + 3))[0]
    sp = [[] for _ in range(8)]; pt = [[] for _ in range(8)]
    for r in rows:
        cc = np.nonzero(D['mask'][r])[0]; a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a)
        lo, hi = mid - 0.7 * hw, mid + 0.7 * hw
        idx = np.nonzero(D['dark'][r, int(lo):int(hi)])[0]
        br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; cen = int(lo) + 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
        for x0, x1 in zip(cen[:-1], cen[1:]):
            k = int(np.clip((0.5 * (x0 + x1) - lo) / (hi - lo) * 8, 0, 7)); sp[k].append((x1 - x0) * mm)
        xs = np.arange(int(lo), int(hi)); s = sb[r * K, xs * K].astype(float)
        dsdx = np.abs(np.gradient(s)); dsdx[dsdx > 1] = np.nan
        for k in range(8):
            m = (xs >= lo + k * (hi - lo) / 8) & (xs < lo + (k + 1) * (hi - lo) / 8); pt[k].append(mm / np.nanmedian(dsdx[m]))
    S = np.array([np.median(x) for x in sp]); P = np.array([np.nanmedian(x) for x in pt])
    print(f"z {z0:3d}: drawn spacing mm  " + ' '.join(f"{v:4.2f}" for v in S))
    print(f"       model rib pitch mm " + ' '.join(f"{v:4.2f}" for v in P))
    print(f"       lines per rib      " + ' '.join(f"{v:4.2f}" for v in P / S))
