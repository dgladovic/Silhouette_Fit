"""Joint fit of the groove-pair line model on both drawings:
params: per-quarter rib phase (4), drift scale a (measured D(z)), pair width g, 3/4 view offset d34 (rib units, = a tiny
lamp rotation in the 3/4 camera). Objective: front F1@0.5 + 3/4 F1@0.6. M14 surface otherwise unchanged."""
import os, sys, json, time, warnings, numpy as np
from scipy.optimize import minimize
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rounded as RD, drift_test as DT
from scan_rounded import SH, ST, cam, views
NAMES = ['ph0', 'ph1', 'ph2', 'ph3', 'a', 'g', 'd34']


def evaluate(x, keep=False):
    ph, a, g, d34 = x[:4], x[4], x[5], x[6]
    prof = dict(RD.SHARP, M=8, creases=('tlines',), tlines=[-g / 2, g / 2])
    out = {}
    for v, (V, D, th) in views().items():
        off = d34 if v == 'v34' else 0.0
        fs = [(lambda z, c=float(ph[q]) + off: c + a * np.interp(z, DT.ZK, DT.DK)) for q in range(4)]
        Rr = RD.render(SH, ST, v, cam, prof, V=V, phase=fs)
        out[v] = RD.metric(Rr, D, th)
        if keep: out[v + '_R'] = Rr
    return out


def objective(x):
    if not (0.05 < x[5] < 0.45 and -0.5 < x[4] < 2.5): return 0.0
    m = evaluate(x); return -(m['front']['f1'] + m['v34']['f1'])


def run(x0):
    simplex = np.array([x0] + [x0 + e for e in np.diag([0.08, 0.08, 0.08, 0.08, 0.2, 0.05, 0.08])])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=140, xatol=1e-3, fatol=0.1, initial_simplex=simplex))
    return list(map(float, r.x)), float(r.fun)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    x0 = np.array([-0.30, -0.47, 0.19, -0.03, 1.0, 0.2, 0.24])          # from pair_quarter.py
    base = evaluate(np.array([0, 0, 0, 0, 0, 0.2, 0]))
    m0 = evaluate(x0)
    print(f"pair, no drift, one phase:  front {base['front']['f1']:.1f}  3/4 {base['v34']['f1']:.1f}")
    print(f"start (measured):           front {m0['front']['f1']:.1f}  3/4 {m0['v34']['f1']:.1f}", flush=True)
    starts = [x0, x0 + [0, 0, 0, 0, 0, -0.05, 0], x0 + [0.5, 0, 0, 0, 0, 0, 0], x0 + [0, 0, 0, 0, 0, 0.05, 0]]
    with ProcessPoolExecutor(4) as ex: res = sorted(ex.map(run, starts), key=lambda r: r[1])
    x = np.array(res[0][0]); m = evaluate(x)
    print("fitted:", {n: round(v, 3) for n, v in zip(NAMES, x)})
    for v in ('front', 'v34'):
        print(f"  {v}: F1 {m[v]['f1']:.1f} (recall {m[v]['recall']:.1f}, precision {m[v]['precision']:.1f})  per segment recall: " +
              ' '.join('--' if s is None else f"{s:.0f}" for s in m[v]['seg']))
    json.dump(dict(names=NAMES, x=list(x), runs=res, front=m['front'], v34=m['v34']), open(os.path.join(HERE, 'pair_fit.json'), 'w'), indent=1)
    print(f"done in {time.time() - t0:.0f} s")
