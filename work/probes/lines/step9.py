"""Step 9: waist corrections on M14 (active). Local bumps on M14's shape: twist at z 90/100/110, valley radius v and valley
angle s at z 85/100/115 (extension model work/candidates/20261129-2300_M11_S10_scripts/ext.py on M11's E0 = M14's shape),
with M14's rib layout (arcN, phase, spacing profile, H) on top.
Objective: front rib lines, 9 equally weighted zones. Guards: traced ribs (kernel rib-path check) <= M14 + 0.03 mm,
3/4 lines >= 50 %, outlines <= M11 + 0.03 mm. Also reports containment at 0.5 mm."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'work', 'candidates', '20261129-2300_M11_S10_scripts'))
import step6 as S6
S4, S3, L = S6.S4, S6.S3, S6.L
import study as S, score as SC, geometry as G
import ext as E

M14, P14, cam = S.load_E0(os.path.join(ROOT, 'models', 'M14_rhino_ribspacing'))
ST = M14.SETTINGS
SH14 = M14.shape(P14)
XT = E.Ext(['v', 's', 't'])
_n11 = len(XT.pb) - 1                                    # M11 params without the orientation offset
assert np.allclose(XT.pb[:_n11], P14[:_n11]) and np.isclose(XT.pb[-1], P14[-1]), 'M14 shape must equal M11 E0'
RIBS = SC.rib_set('score', True)


def shape(q):
    sh = XT.shape(q)
    sh.rib_phase = SH14.rib_phase; sh.rib_spacing = SH14.rib_spacing
    return sh


def traced(sh):
    e = []
    for (x0, z0, zc, xd, ok), (xm, vis) in zip(RIBS, SC.model_ribs(sh, ST, RIBS, True)):
        mm = ok & vis; e += list(np.abs(xm - xd)[mm])
    return float(np.mean(e))


def outlines(sh):
    Z = np.arange(0.0, 190.01, 1.0); import targets as T
    f = float(np.abs(G.full_outline(G.points(sh, Z, ST, True)) - T.half_width(Z)).mean())
    v = float(np.abs(SC.v34_residual(SC.points3d(sh, ST, True), cam)[0]).mean())
    return f, v


def score(q, keep=False):
    sh = shape(q)
    Rf = L.render(sh, ST, 'front', V=S3.VF); Mf = L.metric(Rf, S3.DF, 0.3)
    R3 = L.render(sh, ST, 'v34', cam, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, 0.6)
    r = dict(cells=S6.zone_cells(Rf, Mf), front=Mf, v34=M3, traced=traced(sh), out=outlines(sh))
    if keep:
        r.update(Rf=Rf, R3=R3, M5=L.metric(Rf, S3.DF, 0.5))
    return r


BASE = {}


def objective(q):
    if not BASE:
        S4.init_base(); b = score(np.zeros(9)); BASE.update(traced=b['traced'])
    if XT.constraints(q):
        return 100.0
    r = score(q)
    pen = 50.0 * max(0.0, r['traced'] - BASE['traced'] - 0.03)
    pen += 30.0 * (max(0.0, r['out'][0] - S4.BASE_OUT[0] - S6.OUT_TOL) + max(0.0, r['out'][1] - S4.BASE_OUT[1] - S6.OUT_TOL))
    pen += max(0.0, S6.FLOOR34 - r['v34']['tot']['contained'])
    return -float(np.mean(r['cells'])) + pen + float(np.sum(np.asarray(XT.penalty(q)) ** 2))


def run(x0):
    sc = [0.01, 0.01, 0.01, 0.6, 0.6, 0.6, 0.4, 0.4, 0.4]
    simplex = np.array([x0] + [x0 + e for e in np.diag(sc)])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=170, xatol=1e-4, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    starts = [np.zeros(9), np.r_[np.zeros(6), 0.3, 0.3, 0.3], np.r_[np.zeros(6), -0.3, -0.3, -0.3], np.r_[0.01, 0.01, 0.01, np.zeros(6)]]
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, starts), key=lambda r: r[1])
    for x, f, n in res:
        print(f"  -> objective {-f:.1f}  dv {np.round(x[:3], 4)} ds {np.round(x[3:6], 2)} dtw {np.round(x[6:], 2)}  nfev {n}", flush=True)
    S4.init_base()
    b = score(np.zeros(9), keep=True); f = score(res[0][0], keep=True)
    names = [f"z {a}-{c} {zn}" for a, c in S6.ZB for zn in ('centre', 'middle', 'sides')]
    print("\ncell                   M14     waist-corrected")
    for nm, a, c in zip(names, b['cells'], f['cells']):
        print(f"{nm:22s} {a:6.1f}  {c:6.1f}")
    print(f"mean cell {np.mean(b['cells']):.1f} -> {np.mean(f['cells']):.1f} %;  front contained @0.3 mm {b['front']['tot']['contained']:.1f} -> "
          f"{f['front']['tot']['contained']:.1f} %, @0.5 mm {b['M5']['tot']['contained']:.1f} -> {f['M5']['tot']['contained']:.1f} %")
    print(f"guards: traced ribs {b['traced']:.3f} -> {f['traced']:.3f} mm; 3/4 lines {b['v34']['tot']['contained']:.1f} -> {f['v34']['tot']['contained']:.1f} %; "
          f"outline front {b['out'][0]:.3f} -> {f['out'][0]:.3f}, 3/4 {b['out'][1]:.3f} -> {f['out'][1]:.3f} mm")
    print("per segment @0.3 mm:", ' '.join(f"{s['contained']:.0f}" for s in f['front']['seg']))
    json.dump(dict(q=list(map(float, res[0][0])), names=XT.NAMES, cells_before=b['cells'], cells=f['cells'],
                   front=f['front']['tot'], front05=f['M5']['tot'], v34=f['v34']['tot'], traced=(b['traced'], f['traced']), outline=(b['out'], f['out'])),
              open(os.path.join(HERE, 'step9_result.json'), 'w'), indent=1)
    col, row = L.PL._front_px()[1:]
    cx0, cx1 = sorted([float(col(-95)), float(col(95))]); r0, r1 = sorted([float(row(130)), float(row(55))])
    L.bands(f['Rf'], os.path.join(HERE, 'step9_front_bands_waist.png'), 'step 9 waist-corrected z 55-130', crop=(cx0, r0, cx1, r1))
    L.bands(b['Rf'], os.path.join(HERE, 'step9_M14_bands_waist.png'), 'M14 z 55-130', crop=(cx0, r0, cx1, r1))
    print(f"done in {time.time() - t0:.0f} s")
