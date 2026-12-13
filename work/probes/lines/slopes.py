"""Local slope ds/dz (ribs per 100 mm) of the drawn lines in M14 surface coordinates, front vs 3/4, per region.
Same slope in both views -> the rib path (twist of the ribs) differs; different slopes -> depth / camera."""
import os, sys, warnings, numpy as np
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ribmap as RM

SC = 30.0                                     # 1 rib ~ 30 'mm' in the neighbour search (keeps lines apart)


def slopes(s, z):
    P = np.c_[s * SC, z]; T = cKDTree(P); out = np.full(len(s), np.nan)
    for i, nb in enumerate(T.query_ball_point(P, 4.0)):
        if len(nb) < 8: continue
        q = P[nb]; dz = q[:, 1] - q[:, 1].mean()
        if dz.std() < 1.0: continue
        out[i] = np.polyfit(q[:, 1], q[:, 0] / SC, 1)[0] * 100
    return out


if __name__ == '__main__':
    S = {v: RM.mapped(v)[:2] for v in ('front', 'v34')}
    sl = {v: slopes(*S[v]) for v in S}
    sb = np.arange(0, 93, 11.5); zb = np.arange(0, 191, 30)
    print("median slope (ribs / 100 mm, + = s grows with z); cells with >= 300 points;  front | 3/4")
    print("   s-range   " + "".join(f"  z{a:3.0f}-{b:3.0f}    " for a, b in zip(zb[:-1], zb[1:])))
    for a, b in zip(sb[:-1], sb[1:]):
        row = f"{a:5.1f}-{b:5.1f} "
        for za, zz in zip(zb[:-1], zb[1:]):
            cell = []
            for v in ('front', 'v34'):
                s, z = S[v]; m = (s >= a) & (s < b) & (z >= za) & (z < zz) & np.isfinite(sl[v])
                cell.append(f"{np.median(sl[v][m]):+5.2f}" if m.sum() >= 300 else "  -  ")
            row += f" {cell[0]}|{cell[1]}  "
        print(row)
    np.savez(os.path.join(HERE, 'slopes.npz'), **{f"{v}_{k}": a for v in S for k, a in zip(('s', 'z', 'slope'), (*S[v], sl[v]))})
