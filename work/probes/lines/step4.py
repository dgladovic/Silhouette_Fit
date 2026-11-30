"""Step 4 (plan step 2): free the rib layout (phase, drift, width distribution beta, apex height H) and then M11's twist
(k1, k2, max_angle) and base shape (v, s knots), fitted to BOTH drawings' lines, 3/4 camera FIXED (kernel v5 value).
Outline guard: any increase of the front or 3/4 OUTLINE mean error over M11 is penalised (30 % per mm).
Stage A: layout only (6 params). Stage B: layout + twist + base (17 params), started from stage A."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step3 as S3
L, X = S3.L, S3.X
import score as SC, geometry as G, targets as T

m, p0, cam = S3.m, np.array(S3.p, float), S3.cam0
NAMES = list(m.NAMES); st = m.SETTINGS
TW = ['k1', 'k2', 'max_angle']; BASE = ['v@0', 'v@63', 'v@127', 'v@190', 's@0', 's@63', 's@127', 's@190']
ZO = np.arange(0.0, 190.01, 1.0)
PEN = 30.0


def outline_errors(sh, teeth):
    A = teeth(ZO)                                                       # (nz, 4N, 7, 2) all teeth
    f = float(np.abs(G.full_outline(A) - T.half_width(ZO)).mean())
    Z3 = SC.Z_34
    A3 = teeth(Z3).reshape(len(Z3), -1, 2)
    P3 = np.concatenate([A3, np.broadcast_to(Z3[:, None, None], A3.shape[:2] + (1,))], -1).reshape(-1, 3)
    v = float(np.abs(SC.v34_residual(P3, cam)[0]).mean())
    return f, v


def build(x, stage):
    phase, d1, d2, d3, beta, H = x[:6]
    p = p0.copy()
    if stage == 'B':
        for n, val in zip(TW + BASE, x[6:]):
            p[NAMES.index(n)] = val
    sh = m.shape(p)
    cfg = dict(N=23, dist='mix', beta=float(beta), H=float(H), phase=float(phase), drift=[0.0, float(d1), float(d2), float(d3)])
    return sh, cfg, p


BASE_OUT = None


def objective(x, stage):
    sh, cfg, p = build(x, stage)
    if stage == 'B' and m.constraints(p):
        return 100.0
    teeth = X.make(sh, st, **cfg)
    Rf = L.render(sh, st, 'front', teeth=teeth, V=S3.VF); Mf = L.metric(Rf, S3.DF, S3.TH_C['front'])
    R3 = L.render(sh, st, 'v34', cam, teeth=teeth, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, S3.TH_C['v34'])
    of, ov = outline_errors(sh, teeth)
    pen = PEN * (max(0.0, of - BASE_OUT[0]) + max(0.0, ov - BASE_OUT[1]))
    return -(Mf['tot']['contained'] + M3['tot']['contained']) / 2 + pen


def init_base():
    global BASE_OUT
    sh = m.shape(p0)
    BASE_OUT = outline_errors(sh, X.make(sh, st, N=23, dist='param', H=2.0, phase=0.0))
    return BASE_OUT


def run(args):
    x0, stage, scales, maxfev = args
    init_base()
    simplex = np.array([x0] + [x0 + e for e in np.diag(scales)])
    r = minimize(objective, x0, args=(stage,), method='Nelder-Mead',
                 options=dict(maxfev=maxfev, xatol=1e-3, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); init_base()
    print(f"M11 outline mean error: front {BASE_OUT[0]:.3f} mm, 3/4 {BASE_OUT[1]:.3f} mm (guard)", flush=True)
    s3b = json.load(open(os.path.join(HERE, 'step3b_result.json')))['cfg']
    s3 = json.load(open(os.path.join(HERE, 'step3_result.json')))['cfg']
    starts = []
    for c in (s3b, s3):                                                  # combined-best and front-best layouts
        for beta in (0.0, 0.5, 1.0):
            starts.append(np.array([c['phase'], *c['drift'][1:], beta, 2.0]))
    scA = [0.12, 0.12, 0.15, 0.2, 0.3, 0.4]
    with ProcessPoolExecutor(6) as ex:
        resA = list(ex.map(run, [(x, 'A', scA, 160) for x in starts]))
    resA.sort(key=lambda r: r[1])
    for x, f, n in resA:
        print(f"  A: {-f:.1f}  x = {np.round(x, 3)}  nfev {n}", flush=True)
    print(f"stage A done ({time.time() - t0:.0f} s)", flush=True)
    tw0 = [p0[NAMES.index(n)] for n in TW + BASE]
    scB = scA + [0.03, 0.03, 0.4] + [0.006] * 4 + [0.6] * 4
    startsB = [np.r_[resA[k][0], tw0] for k in range(3)]
    with ProcessPoolExecutor(3) as ex:
        resB = list(ex.map(run, [(x, 'B', scB, 420) for x in startsB]))
    resB.sort(key=lambda r: r[1])
    for x, f, n in resB:
        print(f"  B: {-f:.1f}  nfev {n}", flush=True)
    xb = resB[0][0]
    sh, cfg, pb = build(xb, 'B')
    teeth = X.make(sh, st, **cfg)
    Rf = L.render(sh, st, 'front', teeth=teeth, V=S3.VF); Mf = L.metric(Rf, S3.DF, S3.TH_C['front'])
    R3 = L.render(sh, st, 'v34', cam, teeth=teeth, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, S3.TH_C['v34'])
    of, ov = outline_errors(sh, teeth)
    # also the standard kernel scores of the new shape (front outline/rib paths, 3/4 outline) with M11's own teeth settings
    k = SC.evaluate(sh, st, built=True, camera=cam)
    base_cfg = S3.evaluate(dict(N=23, dist='param', H=2.0, phase=0.0), cam, S3.V3_0, S3.D3_0)
    seg = lambda M: [s['contained'] for s in M['seg']]
    res = dict(stageA_best=dict(x=list(map(float, resA[0][0])), score=float(-resA[0][1])), cfg=cfg,
               params=dict(zip(NAMES, map(float, pb))), changed={n: (float(p0[NAMES.index(n)]), float(pb[NAMES.index(n)])) for n in TW + BASE},
               outline_front=(BASE_OUT[0], of), outline_v34=(BASE_OUT[1], ov),
               kernel_scores=dict(front_pass=k['tot']['front_pass'], v34_pass=k['tot']['v34_pass'], sil_max=k['tot']['sil_max'], v34_mean=k['tot']['v34_mean']),
               before=dict(front=base_cfg['front']['tot'], v34=base_cfg['v34']['tot'], seg_front=seg(base_cfg['front']), seg_v34=seg(base_cfg['v34'])),
               after=dict(front=Mf['tot'], v34=M3['tot'], seg_front=seg(Mf), seg_v34=seg(M3)))
    json.dump(res, open(os.path.join(HERE, 'step4_result.json'), 'w'), indent=1)
    f = lambda v: '-' if v is None else f"{v:.0f}"
    print("\nsegment   front contained %  M11 -> step4   |   3/4 contained %  M11 -> step4")
    for j in range(19):
        print(f"S{j + 1:02d}      {f(res['before']['seg_front'][j]):>4} -> {f(res['after']['seg_front'][j]):>4}        |   "
              f"{f(res['before']['seg_v34'][j]):>4} -> {f(res['after']['seg_v34'][j]):>4}")
    print(f"TOTAL front {res['before']['front']['contained']:.1f} -> {Mf['tot']['contained']:.1f} %, drawn->model "
          f"{res['before']['front']['drawn_to_model']:.2f} -> {Mf['tot']['drawn_to_model']:.2f} mm | 3/4 {res['before']['v34']['contained']:.1f} -> "
          f"{M3['tot']['contained']:.1f} %")
    print(f"layout: phase {cfg['phase']:.3f}, drift {np.round(cfg['drift'], 3)}, beta {cfg['beta']:.3f} (0 = arc, 1 = angle), H {cfg['H']:.2f} mm")
    print("twist/base changes:", {n: (round(a, 3), round(b, 3)) for n, (a, b) in res['changed'].items()})
    print(f"OUTLINE mean: front {BASE_OUT[0]:.3f} -> {of:.3f} mm, 3/4 {BASE_OUT[1]:.3f} -> {ov:.3f} mm | kernel scores (M11 teeth): "
          f"front {k['tot']['front_pass']}/19, 3/4 {k['tot']['v34_pass']}/19")
    col, row = L.PL._front_px()[1:]
    L.overlay(Rf, S3.DF, os.path.join(HERE, 'step4_front_lines.png'), 'step 4 front')
    L.overlay(R3, S3.D3_0, os.path.join(HERE, 'step4_v34_lines.png'), 'step 4 3/4')
    L.bands(Rf, os.path.join(HERE, 'step4_front_bands.png'), 'step 4 front')
    L.bands(R3, os.path.join(HERE, 'step4_v34_bands.png'), 'step 4 3/4')
    for name, (x0, x1, z0, z1) in {'foot': (-60, 60, 0, 45), 'waist': (20, 115, 75, 115), 'neck': (-55, 55, 145, 190)}.items():
        cx0, cx1 = sorted([float(col(x0)), float(col(x1))]); r0, r1 = sorted([float(row(z1)), float(row(z0))])
        L.overlay(Rf, S3.DF, os.path.join(HERE, f'step4_front_{name}_lines.png'), f'step 4 front {name}', crop=(cx0, r0, cx1, r1))
    print(f"done in {time.time() - t0:.0f} s")
