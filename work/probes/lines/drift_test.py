"""Rib drift from the measured slopes (slopes.py): phase(z) = c + a * D(z), D = integral of the median front slope."""
import os, sys, warnings, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rounded as RD
from scan_rounded import SH, ST, cam, views

ZK = np.array([0, 30, 60, 90, 120, 150, 180, 190.0])
SL = np.array([-0.05, -0.3, -0.3, -0.35, -0.55, -0.5, -0.5])          # ribs / 100 mm per z band (front medians)
DK = np.r_[0, np.cumsum(SL * np.diff(ZK) / 100)]


def job(args):
    a, c = args
    ph = lambda z: c + a * np.interp(z, ZK, DK)
    return a, c, {v: RD.metric(RD.render(SH, ST, v, cam, RD.SHARP, V=V, phase=ph), D, th)['f1'] for v, (V, D, th) in views().items()}


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    print("D(z) knots:", np.round(DK, 3))
    grid = [(a, c) for a in (-1.0, 0.0, 0.5, 1.0, 1.5) for c in np.round(np.arange(-6, 7) / 24, 4)]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, grid))
    for a in (-1.0, 0.0, 0.5, 1.0, 1.5):
        rr = [r for r in R if r[0] == a]
        f = np.array([r[2]['front'] for r in rr]); v = np.array([r[2]['v34'] for r in rr]); cs = [r[1] for r in rr]
        k = int(np.argmax(f + v))
        print(f"a {a:+.1f}: front best {f.max():5.1f} @ {cs[int(np.argmax(f))]:+.3f} | 3/4 best {v.max():5.1f} @ {cs[int(np.argmax(v))]:+.3f} | joint @ {cs[k]:+.3f}: {f[k]:5.1f} / {v[k]:5.1f}")
