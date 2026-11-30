"""Step 11: JOINT fit on M14 (active). Free: twist (k1, k2, max_angle), base v/s at 4 heights, orientation, rib phase,
spacing profile (4), apex height H = 18 parameters. Radius fixed (outline already passes).
Objective: front two-sided F1 at 0.5 mm (quality bar: >= 80 %, user 2026-12-01).
Guards: traced ribs <= M14 + 0.03 mm, front / 3/4 OUTLINE <= M11 + 0.03 mm, model constraints.
The 3/4 rib lines are checked at the end (boundary check)."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step9 as S9
S6, S4, S3, L = S9.S6, S9.S4, S9.S3, S9.L
import study as S, score as SC

M, P0, cam = S9.M14, np.array(S9.P14, float), S9.cam
FREE = ['k1', 'k2', 'max_angle', 'v@0', 'v@63', 'v@127', 'v@190', 's@0', 's@63', 's@127', 's@190', 'orient_deg',
        'rib_phase', 'sp_c1', 'sp_s1', 'sp_c2', 'sp_s2']
IDX = [M.NAMES.index(n) for n in FREE]
H0 = M.SETTINGS['H']
SCALE = np.array([0.02, 0.02, 0.3, 0.006, 0.006, 0.006, 0.006, 0.5, 0.5, 0.5, 0.5, 0.2, 0.05, 0.08, 0.08, 0.08, 0.08, 0.15])


def build(x):
    p = P0.copy(); p[IDX] = x[:-1]
    return p, dict(M.SETTINGS, H=float(x[-1]))


def score(x, full=False):
    p, st = build(x)
    sh = M.shape(p)
    Rf = L.render(sh, st, 'front', V=S3.VF)
    r = dict(m05=L.metric(Rf, S3.DF, 0.5)['tot'], traced=S9.traced(sh), out=S9.outlines(sh), p=p, st=st)
    if full:
        r['m03'] = L.metric(Rf, S3.DF, 0.3)
        r['seg05'] = [s['contained'] for s in L.metric(Rf, S3.DF, 0.5)['seg']]
        R3 = L.render(sh, st, 'v34', cam, V=S3.V3_0); r['v34'] = L.metric(R3, S3.D3_0, 0.6)['tot']
        r['kernel'] = SC.evaluate(sh, st, built=True, camera=cam)['tot']; r['Rf'] = Rf
    return r


BASE = {}


def objective(x):
    if not BASE:
        S4.init_base(); BASE['traced'] = score(np.r_[P0[IDX], H0])['traced']
    p, st = build(x)
    if M.constraints(p) or not (0.8 < x[-1] < 4.0):
        return 100.0
    r = score(x)
    pen = 50.0 * max(0.0, r['traced'] - BASE['traced'] - 0.03)
    pen += 30.0 * (max(0.0, r['out'][0] - S4.BASE_OUT[0] - S6.OUT_TOL) + max(0.0, r['out'][1] - S4.BASE_OUT[1] - S6.OUT_TOL))
    return -r['m05']['f1'] + pen


def run(args):
    x0, seed = args
    rng = np.random.default_rng(seed)
    simplex = np.array([x0] + [x0 + e * (1 if rng.random() > 0.5 else -1) for e in np.diag(SCALE)])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=260, xatol=1e-4, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    x0 = np.r_[P0[IDX], H0]
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, [(x0, s) for s in range(4)]), key=lambda r: r[1])
    for x, f, n in res:
        print(f"  -> F1@0.5 {-f:.1f} %  nfev {n}", flush=True)
    S4.init_base()
    b = score(x0, full=True); f = score(res[0][0], full=True)
    print(f"\nF1 @0.5 mm: M14 {b['m05']['f1']:.1f} -> joint {f['m05']['f1']:.1f} %  (recall {b['m05']['contained']:.1f} -> {f['m05']['contained']:.1f}, "
          f"precision {b['m05']['precision']:.1f} -> {f['m05']['precision']:.1f})")
    print(f"F1 @0.3 mm: M14 {b['m03']['tot']['f1']:.1f} -> joint {f['m03']['tot']['f1']:.1f} %")
    print("per segment recall @0.5:", ' '.join(f"{v:.0f}" for v in f['seg05']))
    print(f"guards: traced ribs {b['traced']:.3f} -> {f['traced']:.3f} mm; outline front {b['out'][0]:.3f} -> {f['out'][0]:.3f}, 3/4 {b['out'][1]:.3f} -> {f['out'][1]:.3f} mm; "
          f"3/4 rib lines {b['v34']['contained']:.1f} -> {f['v34']['contained']:.1f} % (F1 {b['v34']['f1']:.1f} -> {f['v34']['f1']:.1f})")
    print(f"kernel checks: front {b['kernel']['front_pass']} -> {f['kernel']['front_pass']}/19, 3/4 {b['kernel']['v34_pass']} -> {f['kernel']['v34_pass']}/19")
    ch = {n: (round(float(P0[i]), 4), round(float(f['p'][i]), 4)) for n, i in zip(FREE, IDX)}; ch['H'] = (H0, round(float(res[0][0][-1]), 4))
    print("changes:", ch)
    out = os.path.join(L.ROOT, 'work', 'candidates', time.strftime('%Y%m%d-%H%M') + '_M14_joint')
    os.makedirs(out, exist_ok=True)
    json.dump(dict(base='models/M14_rhino_ribspacing/E0_fit/params.json', names=list(M.NAMES), values=list(map(float, f['p'])), H=float(res[0][0][-1]),
                   changes=ch, f1_05=(b['m05']['f1'], f['m05']['f1']), f1_03=(b['m03']['tot']['f1'], f['m03']['tot']['f1']),
                   traced=(b['traced'], f['traced']), outline=(b['out'], f['out']), v34=(b['v34'], f['v34']),
                   kernel=(b['kernel'], f['kernel']), command='python work/probes/lines/step11.py'),
              open(os.path.join(out, 'candidate.json'), 'w'), indent=1)
    col, row = L.PL._front_px()[1:]
    cx0, cx1 = sorted([float(col(-95)), float(col(95))])
    for tag, (za, zb) in (('upper', (60, 190)), ('lower', (0, 70))):
        r0, r1 = sorted([float(row(zb)), float(row(za))])
        L.bands(f['Rf'], os.path.join(out, f'bands_{tag}.png'), f'M14 joint fit z {za}-{zb}', crop=(cx0, r0, cx1, r1))
    print(f"candidate: {os.path.relpath(out, L.ROOT)}   done in {time.time() - t0:.0f} s")
