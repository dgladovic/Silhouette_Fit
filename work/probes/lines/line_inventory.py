"""Per-segment inventory of lines along front rows (central 70 %): model lines by type (groove line, merged groove line,
contour) matched / extra, and drawn lines missed. Match = row positions within 0.5 mm (greedy, nearest first)."""
import numpy as np, warnings
warnings.filterwarnings('ignore')
import line_count as LC, contour_rule as CR
vd = CR.views_data('icp_field_pen146.json'); V, D, th, Rr, cr, outl, (yy, xx, J, pos) = vd['front']
FA = np.load('contour_facing_front.npy')
import cv2
Rc_raw = None
co = np.zeros_like(cr); co[yy, xx] = True
co_f = np.zeros(cr.shape); co_f[yy, xx] = np.nan_to_num(FA, nan=0)
mm = V['mm_per_px']; tol = float(__import__("os").environ.get("INV_TOL", 0.5)) / mm; H, W = cr.shape; zr = V['z_of_row'](np.arange(H))


def centres(row):
    idx = np.nonzero(row)[0]
    if not len(idx): return np.zeros(0)
    br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]
    return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])


S = {j: dict(dr=0, dr_miss=0, g_ok=0, g_x=0, c_ok=0, c_x=0, cf_x=[], cf_ok=[]) for j in range(19)}
for r in range(0, H, 2):
    if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
    c = np.nonzero(D['mask'][r])[0]
    if len(c) < 24: continue
    a, b = c.min() + 6, c.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
    d = centres(D['dark'][r, lo:hi]); g = centres(cr[r, lo:hi]); k = centres(co[r, lo:hi] & ~cr[r, lo:hi])
    model = [(x, 'g') for x in g] + [(x, 'c') for x in k]
    used = np.zeros(len(d), bool); s = S[int(zr[r] // 10)]; s['dr'] += len(d)
    for x, t in sorted(model, key=lambda m: np.min(np.abs(d - m[0])) if len(d) else 1e9):
        if len(d):
            dist = np.abs(d - x); dist[used] = 1e9; i = int(np.argmin(dist))
            hit = dist[i] <= tol
        else: hit = False
        if hit: used[i] = True
        s[('g_' if t == 'g' else 'c_') + ('ok' if hit else 'x')] += 1
        if t == 'c': s['cf_ok' if hit else 'cf_x'].append(co_f[r, lo + int(round(x))])
    s['dr_miss'] += int((~used).sum())
print("seg   drawn | groove ok extra | contour ok extra | drawn missed | facing of contours ok / extra (median)")
for j in range(19):
    s = S[j]; n = max(s['dr'], 1)
    print(f"S{j+1:02d}  {s['dr']:5d} | {s['g_ok']:5d} {s['g_x']:5d} | {s['c_ok']:5d} {s['c_x']:5d} | {s['dr_miss']:5d} ({s['dr_miss']/n*100:3.0f} %) | "
          f"{np.median(s['cf_ok']) if s['cf_ok'] else float('nan'):.2f} / {np.median(s['cf_x']) if s['cf_x'] else float('nan'):.2f}")
