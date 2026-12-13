"""Why does the 3/4 drawing prefer a ~0.42 rib phase shift (front: 0)?  Best phase per zone (3 heights x left / centre /
right of the image row), sharp M14 teeth, fine phase grid. Constant best phase over the zones -> a layout offset;
a left-right trend -> rotation / camera azimuth; a height trend -> twist or camera elevation."""
import os, sys, time, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, rounded as RD
from scan_rounded import SH, ST, cam, views

PH = np.round(np.arange(-24, 24) / 48, 4)
ZB = ((0, 63), (63, 127), (127, 190))


def zone_of(rows, cols, z, mask):
    ext = np.full((mask.shape[0], 2), np.nan)
    for r in range(mask.shape[0]):
        c = np.nonzero(mask[r])[0]
        if len(c): ext[r] = c.min(), c.max()
    fr = (cols - ext[rows, 0]) / np.maximum(ext[rows, 1] - ext[rows, 0], 1)
    lr = np.clip((fr * 3).astype(int), 0, 2)
    hb = np.full(len(z), -1)
    for i, (a, b) in enumerate(ZB):
        hb[(z >= a) & (z < b)] = i
    return np.where(np.isfinite(fr) & (hb >= 0), hb * 3 + lr, -1)


def zone_f1(Rr, D, th):
    V = Rr['V']; H, W = V['img'].shape; mmpx = V['mm_per_px']
    dt_m = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dt_d = cv2.distanceTransform(1 - D['dark'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int)
    dz = V['z_of_row'](r) if V['z_of_row'] is not None else Rr['zimg'][r, c]
    zd = zone_of(r, c, np.nan_to_num(dz, nan=-1), D['mask'])
    yy, xx = np.nonzero(Rr['inner_img']); zl = Rr['zimg'][yy, xx]
    zl = V['z_of_row'](yy) if V['z_of_row'] is not None else zl
    zm = zone_of(yy, xx, np.nan_to_num(zl, nan=-1), D['mask'])
    out = []
    for k in range(9):
        a = zd == k; b = zm == k
        rec = np.mean(dt_m[r[a], c[a]] <= th) * 100 if a.any() else 0
        pre = np.mean(dt_d[yy[b], xx[b]] <= th) * 100 if b.any() else 0
        out.append(2 * rec * pre / (rec + pre) if rec + pre else 0)
    return out


def job(ph):
    res = {}
    for view, (V, D, th) in views().items():
        res[view] = zone_f1(RD.render(SH, ST, view, cam, RD.SHARP, V=V, phase=float(ph)), D, th)
    return res


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(job, PH))
    names = [f"z {a:3d}-{b:3d} {s}" for a, b in ZB for s in ('left', 'centre', 'right')]
    for view in ('front', 'v34'):
        M = np.array([r[view] for r in R])                    # (phase, zone)
        print(f"\n{view}: best phase per zone (F1 at best / at phase 0)")
        for k, nm in enumerate(names):
            i = int(np.argmax(M[:, k])); i0 = int(np.argmin(np.abs(PH)))
            print(f"  {nm:22s} best {PH[i]:+.3f} rib  F1 {M[i, k]:5.1f} / {M[i0, k]:5.1f}   curve: " +
                  ' '.join(f"{v:3.0f}" for v in M[::4, k]))
    np.save(os.path.join(HERE, 'diag34.npy'), np.array([[r[v] for v in ('front', 'v34')] for r in R]))
    print(f"\ncurve = F1 at phases {PH[::4]}\ndone in {time.time() - t0:.0f} s")
