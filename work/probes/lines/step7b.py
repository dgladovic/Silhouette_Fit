"""Step 7b: step 7 + a third spacing harmonic and a longer search, started from the step-7 result. Same objective/guards."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step7 as S7
S6, S4, S3, L, X = S7.S6, S7.S4, S7.S3, S7.L, S7.X


def cfg_of(x):
    return dict(N=23, dist='arc', H=float(x[1]), phase=float(x[0]), warp=tuple(float(v) for v in x[2:]))


S7.cfg_of = cfg_of


def run(args):
    x0, sc, maxfev = args
    S4.init_base()
    simplex = np.array([x0] + [x0 + e for e in np.diag(sc)])
    r = minimize(S7.objective, x0, method='Nelder-Mead', options=dict(maxfev=maxfev, xatol=1e-3, fatol=0.03, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); S4.init_base()
    s7 = json.load(open(os.path.join(HERE, 'step7_result.json')))
    c = s7['cfg']; x7 = np.r_[c['phase'], c['H'], list(c['warp']) + [0.0, 0.0]]
    starts = [(x7, [0.05, 0.15, 0.12, 0.12, 0.12, 0.12, 0.12, 0.12]), (x7, [0.1, 0.3, 0.25, 0.25, 0.2, 0.2, 0.2, 0.2]),
              (x7 + np.r_[0, 0, 0, 0, 0, 0, 0.15, 0], [0.05, 0.15, 0.12, 0.12, 0.12, 0.12, 0.12, 0.12]),
              (x7 + np.r_[0, 0, 0, 0, 0, 0, -0.15, 0], [0.05, 0.15, 0.12, 0.12, 0.12, 0.12, 0.12, 0.12])]
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, [(x, sc, 300) for x, sc in starts]), key=lambda r: r[1])
    for x, f, n in res:
        print(f"  -> mean cell {-f:.1f} %  phase {x[0]:.3f} H {x[1]:.2f} warp {np.round(x[2:], 3)}  nfev {n}", flush=True)
    fin = S7.score(res[0][0], keep=True)
    print("\ncell                   step7    step7b")
    for nm, a, b in zip(s7['names'], s7['cells']['step7'], fin['cells']):
        print(f"{nm:22s} {a:6.1f}   {b:6.1f}")
    print(f"mean cell: step7 {np.mean(s7['cells']['step7']):.1f} -> step7b {np.mean(fin['cells']):.1f} %;  front contained {fin['front']['tot']['contained']:.1f} %, "
          f"drawn->model {fin['front']['tot']['drawn_to_model']:.2f} mm; 3/4 lines {fin['v34']['tot']['contained']:.1f} %; outline front {fin['of']:.3f}, 3/4 {fin['ov']:.3f} mm")
    sp = X.spacing_map(fin['cfg']['warp']); g = np.linspace(0, 1, 401); width = np.gradient(sp(g), g)
    print("relative rib width (tip -> crease -> tip, 1 = uniform):", ' '.join(f"{width[int(round(v * 400))]:.2f}" for v in np.linspace(0, 1, 9)))
    print("layout:", fin['cfg'])
    json.dump(dict(cfg=fin['cfg'], cells=fin['cells'], names=s7['names'], front=fin['front']['tot'], v34=fin['v34']['tot'],
                   outline=(fin['of'], fin['ov'])), open(os.path.join(HERE, 'step7b_result.json'), 'w'), indent=1)
    col, row = L.PL._front_px()[1:]
    cx0, cx1 = sorted([float(col(-95)), float(col(95))])
    for tag, (za, zb) in (('upper', (60, 190)), ('lower', (0, 70))):
        r0, r1 = sorted([float(row(zb)), float(row(za))])
        L.bands(fin['Rf'], os.path.join(HERE, f'step7b_front_bands_{tag}.png'), f'step 7b front z {za}-{zb}', crop=(cx0, r0, cx1, r1))
    L.bands(fin['R3'], os.path.join(HERE, 'step7b_v34_bands.png'), 'step 7b 3/4')
    print(f"done in {time.time() - t0:.0f} s")
