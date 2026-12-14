"""S13-S17 count check: drawn lines per row from the dark mask (old) vs contrast peaks (standard) vs model (fit), and the
dark strokes that hold 2+ peaks (thick strokes). usage: thick_check.py FIELD.json"""
import sys, numpy as np, cv2
from axis_check import IF, LC, load
V, D, _ = IF.views()['front']; img = np.asarray(V['img']).astype(int)
F, GW, g, d34 = load(sys.argv[1]); Rr, _ = IF.run_view('front', F, g, 0.0, GW); M = np.asarray(Rr['inner_img'])
H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); P = D['points'].astype(int)
pk = np.zeros(D['mask'].shape, bool); pk[P[:, 1], P[:, 0]] = True
print('seg  drawn(dark) drawn(peaks) model | dark strokes: width px median, share with 2+ peaks, 2+ peak strokes per row | model-peaks per row')
for sgi in range(11, 19):
    rows = [r for r in range(H) if np.isfinite(zr[r]) and 10 * sgi <= zr[r] < 10 * sgi + 10 and D['mask'][r].sum() > 30]
    nd, npk, nm, widths, multi, signed = [], [], [], [], 0, []
    for r in rows:
        c = np.nonzero(D['mask'][r])[0]; a, b = c.min() + LC.MARGIN, c.max() - LC.MARGIN; mid, hw = 0.5 * (a + b), 0.5 * (b - a)
        lo, hi = int(mid - LC.CENTRAL * hw), int(mid + LC.CENTRAL * hw)
        nd.append(LC.runs(D['dark_thr'][r, lo:hi + 1])); npk.append(LC.runs(D['dark'][r, lo:hi + 1])); nm.append(LC.runs(M[r, lo:hi + 1]))
        dk = D['dark_thr'][r, lo:hi + 1]; idx = np.nonzero(dk)[0]
        if len(idx):
            br = np.nonzero(np.diff(idx) > 1)[0]; st, en = np.r_[idx[0], idx[br + 1]], np.r_[idx[br], idx[-1]]
            for s_, e_ in zip(st, en):
                widths.append(e_ - s_ + 1); k = pk[r, lo + s_ - 1:lo + e_ + 2].sum(); multi += k >= 2
    nd, npk, nm = map(np.array, (nd, npk, nm))
    print(f"S{sgi+1:02d}  {np.median(nd):5.1f}      {np.median(npk):5.1f}      {np.median(nm):5.1f} | {np.median(widths):4.0f}   {multi/len(widths)*100:5.1f} %   {multi/len(rows):4.1f} | "
          f"{np.mean(nm - npk):+5.2f} (|d|<=1 {np.mean(np.abs(nm - npk) <= 1)*100:.0f} %)   model-dark {np.mean(nm - nd):+5.2f}")
