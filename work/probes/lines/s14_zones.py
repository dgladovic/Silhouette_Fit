"""S13-S15 3/4 recall by thirds of the image row, M14 vs M15 at several 3/4-only shifts; also which quarter is visible."""
import os, sys, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rounded as RD
from s14_34 import m15, V, D, th, SH, ST, cam
from diag34 import zone_of
import diag34
diag34.ZB = ((120, 130), (130, 140), (140, 150))


def zrec(Rr):
    mmpx = V['mm_per_px']
    dt = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int)
    K = Rr['zbuf'].shape[0] // V['img'].shape[0]
    dz = Rr['zbuf'][np.clip(r * K, 0, Rr['zbuf'].shape[0] - 1), np.clip(c * K, 0, Rr['zbuf'].shape[1] - 1)]
    zd = zone_of(r, c, np.nan_to_num(dz, nan=-1), D['mask'])
    sb = Rr['sbuf'][np.clip(r * K, 0, Rr['sbuf'].shape[0] - 1), np.clip(c * K, 0, Rr['sbuf'].shape[1] - 1)]
    out = []
    for k in range(9):
        a = zd == k
        q = np.floor(np.nan_to_num(sb[a], nan=-1) / 23).astype(int)
        qs = ''.join(str(x) for x in sorted(set(q[q >= 0] % 4)))
        out.append((np.mean(dt[r[a], c[a]] <= th) * 100 if a.any() else 0, a.sum(), qs))
    return out


rows = {'M14': zrec(RD.render(SH, ST, 'v34', cam, RD.SHARP, V=V, phase=0.0))}
for dl in (-0.125, -0.0625, 0.0, 0.0625, 0.125, 0.25, 0.3125):
    rows[f"M15 {dl:+.3f}"] = zrec(m15(dl))
nm = [f"z{a}-{b} {s}" for a, b in diag34.ZB for s in ('L', 'C', 'R')]
print(f"{'':12s}" + ''.join(f"{n:>13s}" for n in nm))
for k, v in rows.items():
    print(f"{k:12s}" + ''.join(f"{x[0]:7.0f}({x[1]:4d})" for x in v))
print('quarters seen:', [x[2] for x in rows['M15 +0.000']])
