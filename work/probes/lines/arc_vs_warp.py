"""Equal arc length (Grasshopper Divide Curve) vs M14's spacing warp, no layout field: rib phase scan, rounded smooth groove
ribs (g 0.3, hs 0.3, p 4, sigma 0.06). Line count + correspondence FIRST, then F1 (front), 3/4 F1 at the best front phase."""
import copy, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC
from scan_rounded import SH, ST, cam, views
PR = dict(g=0.3, hs=0.3, p=4.0, creases=('shoulder',), contours=True, M=8, sigma=0.06)


def match(Rr, D, V, tol=0.7):
    """% of drawn line centres (rows, central 70 %) with a model line centre within tol mm along the row."""
    H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); hit = tot = 0; seg = np.zeros((19, 2))
    for r in range(0, H, 3):
        if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
        cc = np.nonzero(D['mask'][r])[0]
        if len(cc) < 24: continue
        a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
        def cen(row):
            idx = np.nonzero(row)[0]
            if not len(idx): return np.zeros(0)
            br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
        d, m = cen(D['dark'][r, lo:hi]), cen(Rr['inner_img'][r, lo:hi])
        if not len(d): continue
        h = (np.min(np.abs(d[:, None] - m[None, :]), 1) * V['mm_per_px'] <= tol) if len(m) else np.zeros(len(d), bool)
        j = int(zr[r] // 10); seg[j] += (h.sum(), len(d))
    return seg[:, 0].sum() / seg[:, 1].sum() * 100, seg[:, 0] / np.maximum(seg[:, 1], 1) * 100


for name, warp in (('M14 warp', SH.rib_spacing), ('equal arc', None)):
    sh = copy.copy(SH); sh.rib_spacing = warp
    VF, DF, _ = views()['front']; best = None
    for ph in np.arange(-0.5, 0.5, 1 / 16):
        Rr = RD.render(sh, ST, 'front', cam, PR, V=VF, phase=float(ph)); m = RD.metric(Rr, DF, 0.5)
        if best is None or m['f1'] > best[1]['f1']: best = (ph, m, Rr)
    ph, m, Rr = best; c = LC.gate(Rr, DF, VF); mt, mseg = match(Rr, DF, VF)
    V3, D3, t3 = views()['v34']; m3 = RD.metric(RD.render(sh, ST, 'v34', cam, PR, V=V3, phase=float(ph) + 0.26), D3, t3)
    print(f"{name:10s} best phase {ph:+.3f}: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | MATCH {mt:4.1f} % | front F1 {m['f1']:.1f} | 3/4 F1 {m3['f1']:.1f}")
    print("     match % per seg: " + ' '.join(f"{v:.0f}" for v in mseg)); print("     count ok per seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
