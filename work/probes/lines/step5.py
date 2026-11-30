"""Step 5: FRONT drawing = reference for rib lines (user decision 2026-11-30). 3/4 camera fixed (kernel v5).
Objective: front 'contained' (rib lines within 0.3 mm). Guards (penalties): 3/4 contained may not drop > 5 points below
M11's layout; front and 3/4 OUTLINE mean errors may not exceed M11's (30 % per mm).
  python step5.py 1   stage 1: layout (phase, drift d1..d3, H), arc width distribution          -> step5_stage1.json
  python step5.py 2   stage 2: + twist (k1, k2, max_angle) + base (v, s at 4 heights)           -> step5_result.json + images"""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step4 as S4
S3, L, X = S4.S3, S4.L, S4.X
m, p0, cam, NAMES, st = S4.m, S4.p0, S4.cam, S4.NAMES, S4.st
TWB = S4.TW + S4.BASE
GUARD34 = 5.0


def build(x):
    phase, d1, d2, d3, H = x[:5]
    p = p0.copy()
    for n, val in zip(TWB, x[5:]):
        p[NAMES.index(n)] = val
    cfg = dict(N=23, dist='arc', H=float(H), phase=float(phase), drift=[0.0, float(d1), float(d2), float(d3)])
    return m.shape(p), cfg, p


REF = {}


def init():
    if not REF:
        S4.init_base()
        b = S3.evaluate(dict(N=23, dist='param', H=2.0, phase=0.0), cam, S3.V3_0, S3.D3_0)
        REF.update(out=S4.BASE_OUT, v34=b['v34']['tot']['contained'], front=b['front']['tot']['contained'])


def score(x, keep=False):
    sh, cfg, p = build(x)
    if m.constraints(p):
        return None
    teeth = X.make(sh, st, **cfg)
    Rf = L.render(sh, st, 'front', teeth=teeth, V=S3.VF); Mf = L.metric(Rf, S3.DF, S3.TH_C['front'])
    R3 = L.render(sh, st, 'v34', cam, teeth=teeth, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, S3.TH_C['v34'])
    of, ov = S4.outline_errors(sh, teeth)
    r = dict(front=Mf, v34=M3, of=of, ov=ov, cfg=cfg, p=p)
    if keep:
        r.update(Rf=Rf, R3=R3)
    return r


def objective(x):
    init()
    r = score(x)
    if r is None:
        return 100.0
    pen = 30.0 * (max(0.0, r['of'] - REF['out'][0]) + max(0.0, r['ov'] - REF['out'][1]))
    pen += max(0.0, (REF['v34'] - GUARD34) - r['v34']['tot']['contained'])
    return -r['front']['tot']['contained'] + pen


def run(args):
    x0, scales, maxfev = args
    init()
    simplex = np.array([x0] + [x0 + e for e in np.diag(scales)])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=maxfev, xatol=1e-3, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


SC1 = [0.1, 0.1, 0.15, 0.2, 0.3]
TWB0 = [float(p0[NAMES.index(n)]) for n in TWB]

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    stage = sys.argv[1] if len(sys.argv) > 1 else '1'
    t0 = time.time(); init()
    print(f"M11 reference: front contained {REF['front']:.1f} %, 3/4 {REF['v34']:.1f} % (guard >= {REF['v34'] - GUARD34:.1f}), "
          f"outline front {REF['out'][0]:.3f} / 3/4 {REF['out'][1]:.3f} mm", flush=True)
    if stage == '1':
        s3 = json.load(open(os.path.join(HERE, 'step3_result.json')))['cfg']
        starts = [np.array([s3['phase'] + dp, *s3['drift'][1:], 2.0]) for dp in (0.0, -0.1, 0.1, 0.25, -0.25, 0.5)]
        with ProcessPoolExecutor(6) as ex:
            res = sorted(ex.map(run, [(np.r_[x, TWB0], SC1 + [0] * len(TWB), 150) for x in starts]), key=lambda r: r[1])
        for x, f, n in res:
            print(f"  stage 1: objective {-f:.1f}  layout {np.round(x[:5], 3)}  nfev {n}", flush=True)
        json.dump(dict(x=list(map(float, res[0][0])), objective=float(-res[0][1]), all=[[list(map(float, r[0])), float(-r[1])] for r in res]),
                  open(os.path.join(HERE, 'step5_stage1.json'), 'w'), indent=1)
        print(f"stage 1 done ({time.time() - t0:.0f} s)")
    else:
        s1 = json.load(open(os.path.join(HERE, 'step5_stage1.json')))
        starts = [np.array(a[0]) for a in s1['all'][:3]]
        sc = SC1 + [0.03, 0.03, 0.4] + [0.006] * 4 + [0.6] * 4
        with ProcessPoolExecutor(3) as ex:
            res = sorted(ex.map(run, [(x, sc, 260) for x in starts]), key=lambda r: r[1])
        for x, f, n in res:
            print(f"  stage 2: objective {-f:.1f}  nfev {n}", flush=True)
        xb = res[0][0]; fin = score(xb, keep=True); base = score(np.r_[np.array(s1['x'])[:5], TWB0])
        seg = lambda M: [s['contained'] for s in M['seg']]
        import score as SC
        k = SC.evaluate(m.shape(fin['p']), st, built=True, camera=cam)
        res_ = dict(cfg=fin['cfg'], params=dict(zip(NAMES, map(float, fin['p']))),
                    changed={n: (float(p0[NAMES.index(n)]), float(fin['p'][NAMES.index(n)])) for n in TWB},
                    outline=dict(front=(REF['out'][0], fin['of']), v34=(REF['out'][1], fin['ov'])),
                    kernel_scores=dict(front_pass=k['tot']['front_pass'], v34_pass=k['tot']['v34_pass']),
                    M11=dict(front=REF['front'], v34=REF['v34']), stage1=dict(front=seg(base['front']), v34=seg(base['v34']),
                    tot_front=base['front']['tot'], tot_v34=base['v34']['tot']),
                    after=dict(front=seg(fin['front']), v34=seg(fin['v34']), tot_front=fin['front']['tot'], tot_v34=fin['v34']['tot']))
        json.dump(res_, open(os.path.join(HERE, 'step5_result.json'), 'w'), indent=1)
        f = lambda v: '-' if v is None else f"{v:.0f}"
        print("\nsegment   front contained %  stage1 -> stage2   |   3/4 contained %  stage1 -> stage2")
        for j in range(19):
            print(f"S{j + 1:02d}      {f(res_['stage1']['front'][j]):>4} -> {f(res_['after']['front'][j]):>4}          |   "
                  f"{f(res_['stage1']['v34'][j]):>4} -> {f(res_['after']['v34'][j]):>4}")
        print(f"TOTAL front: M11 {REF['front']:.1f} -> stage1 {base['front']['tot']['contained']:.1f} -> stage2 {fin['front']['tot']['contained']:.1f} % "
              f"(drawn->model {fin['front']['tot']['drawn_to_model']:.2f} mm) | 3/4: M11 {REF['v34']:.1f} -> {base['v34']['tot']['contained']:.1f} -> "
              f"{fin['v34']['tot']['contained']:.1f} %")
        print(f"OUTLINE mean: front {REF['out'][0]:.3f} -> {fin['of']:.3f} mm, 3/4 {REF['out'][1]:.3f} -> {fin['ov']:.3f} mm | "
              f"kernel scores (M11 teeth): front {k['tot']['front_pass']}/19, 3/4 {k['tot']['v34_pass']}/19")
        print("layout:", fin["cfg"])
        print("twist/base changes:", {n: (round(a, 3), round(b, 3)) for n, (a, b) in res_['changed'].items()})
        col, row = L.PL._front_px()[1:]
        L.overlay(fin['Rf'], S3.DF, os.path.join(HERE, 'step5_front_lines.png'), 'step 5 front')
        L.overlay(fin['R3'], S3.D3_0, os.path.join(HERE, 'step5_v34_lines.png'), 'step 5 3/4')
        L.bands(fin['Rf'], os.path.join(HERE, 'step5_front_bands.png'), 'step 5 front')
        L.bands(fin['R3'], os.path.join(HERE, 'step5_v34_bands.png'), 'step 5 3/4')
        for name, (x0, x1, z0, z1) in {'foot': (-60, 60, 0, 45), 'waist': (20, 115, 75, 115), 'neck': (-55, 55, 145, 190)}.items():
            cx0, cx1 = sorted([float(col(x0)), float(col(x1))]); r0, r1 = sorted([float(row(z1)), float(row(z0))])
            L.overlay(fin['Rf'], S3.DF, os.path.join(HERE, f'step5_front_{name}_lines.png'), f'step 5 front {name}', crop=(cx0, r0, cx1, r1))
        print(f"stage 2 done ({time.time() - t0:.0f} s)")
