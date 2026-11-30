"""Step 10: full-height twist correction on M14: twist(z) + Catmull-Rom correction on knots every 19 mm (z = 0 fixed at 0,
10 free values, degrees). Everything else = M14. Objective: front rib lines, 9 equal zones.
Guards: traced ribs <= M14 + 0.03 mm, 3/4 lines >= 50 %, outlines <= M11 + 0.03 mm."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step9 as S9
S6, S4, S3, L = S9.S6, S9.S4, S9.S3, S9.L
import curves as C
from study import Shape

KZ = list(np.arange(0.0, 190.01, 19.0))
SH = S9.SH14


def shape(d):
    vals = np.r_[0.0, d]
    out = Shape(SH.r0, (lambda z: SH.twist(z) + C.catmull_keys(KZ, vals, np.asarray(z, float))), SH.rho, SH.zt, getattr(SH, 'uth', None))
    out.rib_phase = SH.rib_phase; out.rib_spacing = SH.rib_spacing
    return out


def score(d, keep=False):
    sh = shape(d)
    Rf = L.render(sh, S9.ST, 'front', V=S3.VF); Mf = L.metric(Rf, S3.DF, 0.3)
    R3 = L.render(sh, S9.ST, 'v34', S9.cam, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, 0.6)
    r = dict(cells=S6.zone_cells(Rf, Mf), front=Mf, v34=M3, traced=S9.traced(sh), out=S9.outlines(sh))
    if keep:
        r.update(Rf=Rf, M5=L.metric(Rf, S3.DF, 0.5))
    return r


BASE = {}


def objective(d):
    if not BASE:
        S4.init_base(); BASE['traced'] = score(np.zeros(len(KZ) - 1))['traced']
    if np.any(np.abs(d) > 2.0):
        return 100.0
    r = score(d)
    pen = 50.0 * max(0.0, r['traced'] - BASE['traced'] - 0.03)
    pen += 30.0 * (max(0.0, r['out'][0] - S4.BASE_OUT[0] - S6.OUT_TOL) + max(0.0, r['out'][1] - S4.BASE_OUT[1] - S6.OUT_TOL))
    pen += max(0.0, S6.FLOOR34 - r['v34']['tot']['contained'])
    return -float(np.mean(r['cells'])) + pen + 0.5 * float(np.sum(C.second_diff(np.r_[0.0, d]) ** 2))


def run(x0):
    simplex = np.array([x0] + [x0 + e for e in np.diag([0.15] * len(x0))])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=200, xatol=1e-3, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); n = len(KZ) - 1
    rng = np.random.default_rng(1)
    starts = [np.zeros(n), np.full(n, 0.1), np.full(n, -0.1), rng.normal(0, 0.1, n)]
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, starts), key=lambda r: r[1])
    for x, f, k in res:
        print(f"  -> objective {-f:.1f}  twist correction (deg) at z {KZ[1]:.0f}..190: {np.round(x, 2)}  nfev {k}", flush=True)
    S4.init_base()
    b = score(np.zeros(n), keep=True); f = score(res[0][0], keep=True)
    names = [f"z {a}-{c} {zn}" for a, c in S6.ZB for zn in ('centre', 'middle', 'sides')]
    print("\ncell                   M14     twist-corrected")
    for nm, a, c in zip(names, b['cells'], f['cells']):
        print(f"{nm:22s} {a:6.1f}  {c:6.1f}")
    print(f"mean cell {np.mean(b['cells']):.1f} -> {np.mean(f['cells']):.1f} %; front contained @0.3 mm {b['front']['tot']['contained']:.1f} -> "
          f"{f['front']['tot']['contained']:.1f} %, @0.5 mm {b['M5']['tot']['contained']:.1f} -> {f['M5']['tot']['contained']:.1f} %")
    print(f"guards: traced ribs {b['traced']:.3f} -> {f['traced']:.3f} mm; 3/4 lines {b['v34']['tot']['contained']:.1f} -> {f['v34']['tot']['contained']:.1f} %; "
          f"outline front {b['out'][0]:.3f} -> {f['out'][0]:.3f}, 3/4 {b['out'][1]:.3f} -> {f['out'][1]:.3f} mm")
    print("per segment @0.3 mm:", ' '.join(f"{s['contained']:.0f}" for s in f['front']['seg']))
    json.dump(dict(knots=KZ, corr=[0.0] + list(map(float, res[0][0])), cells_before=b['cells'], cells=f['cells'], front=f['front']['tot'],
                   front05=f['M5']['tot'], v34=f['v34']['tot'], traced=(b['traced'], f['traced'])),
              open(os.path.join(HERE, 'step10_result.json'), 'w'), indent=1)
    print(f"done in {time.time() - t0:.0f} s")
