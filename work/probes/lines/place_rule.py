"""Which rib-placement rule generated the drawing? (Grasshopper: Divide Curve = equal arc length; Divide Domain / evaluate at
uniform parameter = equal NURBS u; polar array = equal angle; M14 = arc length through its fitted spacing warp.)
For front rows at many heights: drawn line centres (central 70 %) -> back-projected onto the visible part of the model's
cross-section at that height -> position in each rule's coordinate (in ribs, N = 23 per quarter). Every 2nd line = 1 rib
(2 lines per rib). The right rule makes that spacing EVEN along the row: robust spread (MAD / median) per rule, and the
median spacing (1.0 = the rib count matches)."""
import sys, numpy as np, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '../../../models/_common')
import geometry as G, line_count as LC
from bases import TH, arc_table
from scan_rounded import SH, ST, views
V, D, th = views()['front']; H, W = D['mask'].shape; zr = V['z_of_row'](np.arange(H)); N = int(ST['N'])
inv_warp = G.spacing_map(SH.rib_spacing)[1]


def coords(z):
    rho = np.asarray(SH.rho(np.array([z])), float)[0]; r0 = float(np.asarray(SH.r0(np.array([z]))).ravel()[0])
    rot = np.radians(float(np.asarray(SH.twist(np.array([z]))).ravel()[0]))
    S = arc_table(rho[None])[0]; arcf = S / S[-1]
    uth = np.asarray(SH.uth(np.array([z])), float)[0]; ug = np.linspace(0, 1, len(uth)); u_of_th = np.interp(TH, uth, ug)
    rules = dict(arc=arcf, angle=TH / TH[-1], m14=inv_warp(arcf), nurbs_u=u_of_th)
    pts, cc = [], {k: [] for k in rules}
    for q in range(4):
        a = TH + rot + q * np.pi / 2; rr = r0 * rho
        pts.append(np.stack([rr * np.cos(a), rr * np.sin(a)], -1))
        for k, f in rules.items(): cc[k].append(q + f)
    P = np.concatenate(pts); C = {k: np.concatenate(v) * N for k, v in cc.items()}
    col = V['proj'](np.stack([P[:, 0], P[:, 1], np.full(len(P), z)], -1))[:, 0]
    return P, col, C


def visible_lookup(P, col, C, cx):
    """coordinate (each rule) of the visible (smallest y = nearest the front camera) section point at image column cx."""
    out = {k: np.full(len(cx), np.nan) for k in C}
    for i, x in enumerate(cx):
        m = np.abs(col - x) < 0.6
        if not m.any(): continue
        j = np.nonzero(m)[0][np.argmin(P[m, 1])]
        for k in C: out[k][i] = C[k][j]
    return out



if __name__ == '__main__':
    res = {}
    for z0 in range(5, 190, 10):
        rows = np.nonzero((zr >= z0 - 1.5) & (zr < z0 + 1.5))[0]; d2 = {}
        for r in rows[::2]:
            P, col, C = coords(float(zr[r]))
            cc = np.nonzero(D['mask'][r])[0]; a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a)
            lo, hi = int(mid - 0.7 * hw), int(mid + 0.7 * hw)
            idx = np.nonzero(D['dark'][r, lo:hi])[0]
            if len(idx) < 4: continue
            br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; cen = lo + 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
            vc = visible_lookup(P, col, C, cen)
            for k, v in vc.items():
                dd = np.abs(v[2:] - v[:-2]); dd = np.where(dd > 46, 92 - dd, dd)
                d2.setdefault(k, []).extend(list(dd[np.isfinite(dd)]))
        out = []
        for k, v in d2.items():
            v = np.array(v); med = np.median(v); keep = v < 2 * med; v = v[keep]; med = np.median(v)
            out.append((k, med, np.median(np.abs(v - med)) / med))
        res[z0] = out
        print(f"z {z0:3d}: " + '  '.join(f"{k:7s} spacing {m:4.2f} rib spread {s*100:4.1f} %" for k, m, s in out), flush=True)
    print("\nmean spread over heights: " + '  '.join(f"{k} {np.mean([o[2] for z in res for o in res[z] if o[0] == k])*100:.1f} %" for k in ('arc', 'angle', 'm14', 'nurbs_u')))
