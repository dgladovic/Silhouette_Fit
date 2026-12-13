"""Groove-pair line model: lines at t = +-g/2 around the valley (sharp surface for visibility), measured rib drift applied
(scale a). Scan a global phase; best phase per (quarter x height band) per view, as in quarter_phase.py."""
import os, sys, time, warnings, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rounded as RD, drift_test as DT, quarter_phase as QP
from scan_rounded import SH, ST, cam, views
PH = np.round(np.arange(-24, 24) / 48, 4)


def prof(g):
    return dict(RD.SHARP, M=8, creases=('tlines',), tlines=[-g / 2, g / 2])


def job(args):
    g, a, ph = args
    f = lambda z: ph + a * np.interp(z, DT.ZK, DT.DK)
    out = {}
    for v, (V, D, th) in views().items():
        Rr = RD.render(SH, ST, v, cam, prof(g), V=V, phase=f)
        out[v] = (RD.metric(Rr, D, th)['f1'], QP.zf1(Rr, D, th))
    return g, a, ph, out


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    cases = [(0.2, 1.0), (0.2, 0.0)]
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(job, [(g, a, ph) for g, a in cases for ph in PH]))
    for g, a in cases:
        rr = [r for r in R if r[0] == g and r[1] == a]
        print(f"\n=== pair g {g}, drift scale a {a}")
        for v in ('front', 'v34'):
            tot = np.array([r[3][v][0] for r in rr]); M = np.array([r[3][v][1] for r in rr])
            print(f" {v}: whole-view best F1 {tot.max():.1f} @ {PH[int(np.argmax(tot))]:+.3f}")
            for q in range(4):
                cells = []
                for h in range(3):
                    k = q * 3 + h
                    if np.all(np.isnan(M[:, k])): cells.append("        --        "); continue
                    i = int(np.nanargmax(M[:, k])); cells.append(f"{PH[i]:+.3f} ({M[i, k]:4.1f})")
                print(f"   quarter {q}: z0-63 {cells[0]}  z63-127 {cells[1]}  z127-190 {cells[2]}")
    print(f"done in {time.time() - t0:.0f} s")
