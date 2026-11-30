"""Step 3: fit rib phase + rib drift (+ 3/4 camera azimuth on the lines) to BOTH drawings' lines. M11 shape frozen."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, teeth_ext as X

m, p, cam0 = L.S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p); st = m.SETTINGS
VF = L.view_setup('front'); DF = L.drawn('front', VF)
TH_C = dict(front=0.3, v34=0.6)          # 'contained' threshold: 0.3 mm front, ~1.5 px on the coarser 3/4 image


def views(cam):
    V3 = L.view_setup('v34', cam)
    return V3, L.drawn('v34', V3)


V3_0, D3_0 = views(cam0)


def evaluate(cfg, cam, V3=None, D3=None, keep=False):
    t = X.make(sh, st, **cfg)
    Rf = L.render(sh, st, 'front', teeth=t, V=VF); Mf = L.metric(Rf, DF, TH_C['front'])
    if V3 is None:
        V3, D3 = views(cam)
    R3 = L.render(sh, st, 'v34', cam, teeth=t, V=V3); M3 = L.metric(R3, D3, TH_C['v34'])
    out = dict(front=Mf, v34=M3)
    if keep:
        out.update(Rf=Rf, R3=R3, D3=D3)
    return out


def unpack(x):
    phase, d1, d2, d3, daz = x
    cam = list(cam0); cam[0] += daz
    return dict(N=23, dist='arc', H=2.0, phase=float(phase), drift=[0.0, float(d1), float(d2), float(d3)]), cam


def objective(x):
    cfg, cam = unpack(x)
    r = evaluate(cfg, cam)
    return -(r['front']['tot']['contained'] + r['v34']['tot']['contained']) / 2


def run_start(daz0):
    xs = np.array([0.12, -0.19, -0.54, -1.30, daz0])
    simplex = np.array([xs] + [xs + e for e in np.diag([0.15, 0.15, 0.2, 0.25, 0.4])])
    r = minimize(objective, xs, method='Nelder-Mead', options=dict(maxfev=200, xatol=0.01, fatol=0.05, initial_simplex=simplex))
    return daz0, r


if __name__ == '__main__':
    t0 = time.time()
    base = evaluate(dict(N=23, dist='param', H=2.0, phase=0.0), cam0, V3_0, D3_0)
    x0 = np.array([0.12, -0.19, -0.54, -1.30, 0.0])
    print(f"start: {-objective(x0):.1f} % (M11-like layout: front {base['front']['tot']['contained']:.1f}, 3/4 {base['v34']['tot']['contained']:.1f})", flush=True)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as ex:
        runs = list(ex.map(run_start, [0.0, -0.5, 0.5]))
    best = None
    for daz0, r in runs:
        print(f"  azimuth start {daz0:+.1f}: {-r.fun:.1f} %  x = {np.round(r.x, 3)}  nfev {r.nfev}", flush=True)
        if best is None or r.fun < best.fun:
            best = r
    print(f"  ({time.time() - t0:.0f} s)", flush=True)
    cfg, cam = unpack(best.x)
    V3, D3 = views(cam)
    fin = evaluate(cfg, cam, V3, D3, keep=True)
    import score as SC
    P3 = SC.points3d(sh, st, True)
    o_before = float(np.abs(SC.v34_residual(P3, cam0)[0]).mean()); o_after = float(np.abs(SC.v34_residual(P3, cam)[0]).mean())
    seg = lambda M: [s['contained'] for s in M['seg']]
    res = dict(cfg=cfg, camera=cam, daz=float(best.x[4]), outline_v34_mean_before=o_before, outline_v34_mean_after=o_after,
               before=dict(front=base['front']['tot'], v34=base['v34']['tot'], seg_front=seg(base['front']), seg_v34=seg(base['v34'])),
               after=dict(front=fin['front']['tot'], v34=fin['v34']['tot'], seg_front=seg(fin['front']), seg_v34=seg(fin['v34'])))
    json.dump(res, open(os.path.join(HERE, 'step3_result.json'), 'w'), indent=1)
    f = lambda v: '-' if v is None else f"{v:.0f}"
    print("\nsegment   front contained %  before -> after   |   3/4 contained %  before -> after")
    for j in range(19):
        print(f"S{j + 1:02d}      {f(res['before']['seg_front'][j]):>4} -> {f(res['after']['seg_front'][j]):>4}          |   "
              f"{f(res['before']['seg_v34'][j]):>4} -> {f(res['after']['seg_v34'][j]):>4}")
    print(f"TOTAL front {base['front']['tot']['contained']:.1f} -> {fin['front']['tot']['contained']:.1f} %, drawn->model "
          f"{base['front']['tot']['drawn_to_model']:.2f} -> {fin['front']['tot']['drawn_to_model']:.2f} mm | 3/4 "
          f"{base['v34']['tot']['contained']:.1f} -> {fin['v34']['tot']['contained']:.1f} %, "
          f"{base['v34']['tot']['drawn_to_model']:.2f} -> {fin['v34']['tot']['drawn_to_model']:.2f} mm")
    print(f"3/4 camera azimuth {cam0[0]:.2f} -> {cam[0]:.2f} deg; 3/4 OUTLINE mean {o_before:.3f} -> {o_after:.3f} mm")
    col, row = L.PL._front_px()[1:]
    L.overlay(fin['Rf'], DF, os.path.join(HERE, 'step3_front_lines.png'), 'step 3 front')
    L.overlay(fin['R3'], fin['D3'], os.path.join(HERE, 'step3_v34_lines.png'), 'step 3 3/4')
    L.bands(fin['Rf'], os.path.join(HERE, 'step3_front_bands.png'), 'step 3 front')
    L.bands(fin['R3'], os.path.join(HERE, 'step3_v34_bands.png'), 'step 3 3/4')
    for name, (a, b, z0, z1) in {'foot': (-60, 60, 0, 45), 'waist': (20, 115, 75, 115), 'neck': (-55, 55, 145, 190)}.items():
        cx0, cx1 = sorted([float(col(a)), float(col(b))]); r0, r1 = sorted([float(row(z1)), float(row(z0))])
        L.overlay(fin['Rf'], DF, os.path.join(HERE, f'step3_front_{name}_lines.png'), f'step 3 front {name}', crop=(cx0, r0, cx1, r1))
    print(f"done in {time.time() - t0:.0f} s")
