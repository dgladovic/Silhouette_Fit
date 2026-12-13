"""Is the rib layout 4-fold symmetric?  Scan a global rib phase; score drawn lines per (lamp quarter x height band),
quarter taken from the model's surface coordinate at the line pixel (rib index // N). A different best phase per quarter
(e.g. steps of 1/4 rib) -> the rib count is not a multiple of 4."""
import os, sys, time, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, rounded as RD
from scan_rounded import SH, ST, cam, views
PH = np.round(np.arange(-24, 24) / 48, 4)
ZB = ((0, 63), (63, 127), (127, 190))


def zf1(Rr, D, th):
    V = Rr['V']; H, W = V['img'].shape; mmpx = V['mm_per_px']; K = RD.K; N = Rr['R'] // 4
    dt_m = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dt_d = cv2.distanceTransform(1 - D['dark'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    s_img = Rr['sbuf'][::K, ::K][:H, :W]                           # surface coordinate at image px
    def zone(rr, cc):
        z = V['z_of_row'](rr) if V['z_of_row'] is not None else Rr['zimg'][rr, cc]
        s = s_img[rr, cc]; q = np.where(np.isfinite(s), (np.nan_to_num(s) // N).astype(int) % 4, -1)
        hb = np.full(len(rr), -1)
        for i, (a, b) in enumerate(ZB): hb[(z >= a) & (z < b)] = i
        return np.where((q >= 0) & (hb >= 0), q * 3 + hb, -1)
    dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int); zd = zone(r, c)
    yy, xx = np.nonzero(Rr['inner_img']); zm = zone(yy, xx)
    out = []
    for k in range(12):
        a = zd == k; b = zm == k
        if a.sum() < 150 or b.sum() < 150: out.append(np.nan); continue
        rec = np.mean(dt_m[r[a], c[a]] <= th) * 100; pre = np.mean(dt_d[yy[b], xx[b]] <= th) * 100
        out.append(2 * rec * pre / (rec + pre) if rec + pre else 0)
    return out


def job(ph):
    return {v: zf1(RD.render(SH, ST, v, cam, RD.SHARP, V=V, phase=float(ph)), D, th) for v, (V, D, th) in views().items()}


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, PH))
    for view in ('front', 'v34'):
        M = np.array([r[view] for r in R])
        print(f"\n{view}: best phase per quarter x height (F1 best / at 0)")
        for q in range(4):
            row = []
            for h in range(3):
                k = q * 3 + h
                if np.all(np.isnan(M[:, k])): row.append("        --          "); continue
                i = int(np.nanargmax(M[:, k])); row.append(f"{PH[i]:+.3f} ({M[i, k]:4.1f}/{M[24, k]:4.1f})")
            print(f"  quarter {q}:  z0-63 {row[0]}   z63-127 {row[1]}   z127-190 {row[2]}")
    np.save(os.path.join(HERE, 'quarter_phase.npy'), np.array([[r[v] for v in ('front', 'v34')] for r in R]))
    print(f"done in {time.time() - t0:.0f} s")
