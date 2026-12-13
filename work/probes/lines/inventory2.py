"""Per-segment line inventory with the current line rules (env ICP_PEN_MM, ICP_FACING): along front rows (central 70 %),
model groove lines and contour lines matched (<= 0.7 mm) / extra, drawn lines missed; extra groove lines split by whether
they are a merged pair (wide run) or a single groove edge, and by the gap to the nearest drawn line."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1').items(): os.environ.setdefault(k, v)
import icp_field as IF, line_count as LC
e = json.load(open(sys.argv[1])); Rf, mf = IF.run_view('front', np.array(e['F']), e['g'], 0.0, np.array(e['GW']))
V, D, th = IF.views()['front']; mm = V['mm_per_px']; tol = 0.7 / mm; H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H))
cr, co = Rf['cr_kept'], Rf['co_kept']


def cen(row):
    idx = np.nonzero(row)[0]
    if not len(idx): return np.zeros(0)
    br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])


S = {j: dict(dr=0, miss=0, g_ok=0, g_x=0, c_ok=0, c_x=0, gapx=[]) for j in range(19)}
for r in range(0, H, 2):
    if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
    cc = np.nonzero(D['mask'][r])[0]
    if len(cc) < 24: continue
    a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
    d = cen(D['dark'][r, lo:hi]); model = [(x, 'g') for x in cen(cr[r, lo:hi])] + [(x, 'c') for x in cen(co[r, lo:hi])]
    s = S[int(zr[r] // 10)]; s['dr'] += len(d); used = np.zeros(len(d), bool)
    for x, t in sorted(model, key=lambda m: np.min(np.abs(d - m[0])) if len(d) else 1e9):
        hit = False
        if len(d):
            dist = np.abs(d - x); dist[used] = 1e9; i = int(np.argmin(dist)); hit = dist[i] <= tol
            if hit: used[i] = True
        s[('g_' if t == 'g' else 'c_') + ('ok' if hit else 'x')] += 1
        if not hit and len(d): s['gapx'].append(np.min(np.abs(d - x)) * mm)
    s['miss'] += int((~used).sum())
print("seg  drawn | groove ok extra | contour ok extra | drawn missed | extra lines: median gap to nearest drawn line (mm)")
for j in range(19):
    s = S[j]
    print(f"S{j+1:02d} {s['dr']:5d} | {s['g_ok']:5d} {s['g_x']:5d} | {s['c_ok']:5d} {s['c_x']:5d} | {s['miss']:5d} ({s['miss']/max(s['dr'],1)*100:3.0f} %) | {np.median(s['gapx']) if s['gapx'] else float('nan'):.2f}")
