"""Why is the line match not 100 %? Every drawn line centre (front rows, central 70 %) of M16 as built without a model line
within 0.7 mm along the row, classified by distance to the nearest model line, mark darkness / width, position, and whether
the row has fewer model lines than drawn ones (missing line) or not (misplaced line)."""
import os, sys, json, importlib.util, warnings, numpy as np
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2', ICP_FACING='0.6').items(): os.environ.setdefault(k, v)
import icp_field as IF, line_count as LC, lines as L
spec = importlib.util.spec_from_file_location('m16', os.path.join(L.ROOT, 'models', 'M16_smooth_groove', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); f = M.field()
IF.teeth = lambda F, extra=0.0: M.built_teeth(IF.SH, IF.Z, extra)[0]; IF.gmap = lambda GW: M.built_teeth(IF.SH, IF.Z, 0.0)[1]
Rf, mf = IF.run_view('front', None, f['g_ref'], 0.0, np.zeros(1))
V, D, _ = IF.views()['front']; mm = V['mm_per_px']; G = V['img'].astype(float); H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H))
recs = []
def runs(row):
    idx = np.nonzero(row)[0]
    if not len(idx): return np.zeros((0, 2), int)
    br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; return np.stack([np.r_[idx[0], idx[br + 1]], np.r_[idx[br], idx[-1]]], 1)
for r in range(0, H, 3):
    if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
    cc = np.nonzero(D['mask'][r])[0]
    if len(cc) < 24: continue
    a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
    dr = runs(D['dark'][r, lo:hi]) + lo; mr = runs(np.asarray(Rf['inner_img'])[r, lo:hi]) + lo
    dc = dr.mean(1); mc = mr.mean(1) if len(mr) else np.zeros(0)
    for (x0, x1), c in zip(dr, dc):
        dist = np.min(np.abs(mc - c)) * mm if len(mc) else 99
        recs.append((zr[r], abs(c - mid) / hw, dist, G[r, x0:x1 + 1].min(), (x1 - x0 + 1), len(mc) - len(dc)))
A = np.array(recs); miss = A[:, 2] > 0.7
print(f"drawn line centres {len(A)}, unmatched {miss.sum()} ({miss.mean()*100:.1f} %)")
def tab(name, v, edges, m=miss):
    print(f"\n{name}: share of ALL unmatched, and miss rate inside the bin")
    for a0, b0 in zip(edges[:-1], edges[1:]):
        k = (v >= a0) & (v < b0)
        if k.sum() > 20: print(f"  {a0:7.2f}..{b0:7.2f}: {np.sum(k & m)/m.sum()*100:5.1f} % of misses | miss rate {np.mean(m[k])*100:5.1f} % (n {k.sum()})")
tab('distance to nearest model line (mm)', A[:, 2], [0.7, 1.0, 1.5, 2.0, 3.0, 99], m=miss)
tab('darkness of the drawn mark (min grey, 0 black .. 255 white)', A[:, 3], [0, 40, 80, 120, 160, 256])
tab('width of the drawn mark (px)', A[:, 4], [1, 3, 4, 6, 10, 200])
tab('height z (mm)', A[:, 0], np.arange(0, 200, 20))
tab('position across row', A[:, 1], [0, 0.2, 0.4, 0.55, 0.7])
tab('row: model lines - drawn lines', A[:, 5], [-20, -2, 0, 1, 3, 20])
np.save('match_diag.npy', A)
