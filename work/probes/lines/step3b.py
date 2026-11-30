"""Step 3b: rib phase + drift fitted to BOTH drawings' lines, 3/4 camera FIXED at the outline-fitted (kernel v5) value.
M11 shape frozen. Writes step3b_result.json + overlays/bands."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step3 as S3
L = S3.L
cam = S3.cam0


def objective(x):
    phase, d1, d2, d3 = x
    cfg = dict(N=23, dist='arc', H=2.0, phase=float(phase), drift=[0.0, float(d1), float(d2), float(d3)])
    r = S3.evaluate(cfg, cam, S3.V3_0, S3.D3_0)
    return -(r['front']['tot']['contained'] + r['v34']['tot']['contained']) / 2


def run_start(ph0):
    xs = np.array([ph0, -0.19, -0.54, -1.30])
    simplex = np.array([xs] + [xs + e for e in np.diag([0.15, 0.15, 0.2, 0.25])])
    r = minimize(objective, xs, method='Nelder-Mead', options=dict(maxfev=180, xatol=0.01, fatol=0.05, initial_simplex=simplex))
    return ph0, r


if __name__ == '__main__':
    t0 = time.time()
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        runs = list(ex.map(run_start, [0.12, 0.37, 0.62, 0.87]))
    best = None
    for ph0, r in runs:
        print(f"  phase start {ph0:.2f}: {-r.fun:.1f} %  x = {np.round(r.x, 3)}  nfev {r.nfev}", flush=True)
        if best is None or r.fun < best.fun:
            best = r
    phase, d1, d2, d3 = best.x
    cfg = dict(N=23, dist='arc', H=2.0, phase=float(phase), drift=[0.0, float(d1), float(d2), float(d3)])
    base = S3.evaluate(dict(N=23, dist='param', H=2.0, phase=0.0), cam, S3.V3_0, S3.D3_0)
    fin = S3.evaluate(cfg, cam, S3.V3_0, S3.D3_0, keep=True)
    seg = lambda M: [s['contained'] for s in M['seg']]
    res = dict(cfg=cfg, camera=cam, camera_fixed=True,
               before=dict(front=base['front']['tot'], v34=base['v34']['tot'], seg_front=seg(base['front']), seg_v34=seg(base['v34'])),
               after=dict(front=fin['front']['tot'], v34=fin['v34']['tot'], seg_front=seg(fin['front']), seg_v34=seg(fin['v34'])))
    json.dump(res, open(os.path.join(HERE, 'step3b_result.json'), 'w'), indent=1)
    f = lambda v: '-' if v is None else f"{v:.0f}"
    print("\nsegment   front contained %  before -> after   |   3/4 contained %  before -> after")
    for j in range(19):
        print(f"S{j + 1:02d}      {f(res['before']['seg_front'][j]):>4} -> {f(res['after']['seg_front'][j]):>4}          |   "
              f"{f(res['before']['seg_v34'][j]):>4} -> {f(res['after']['seg_v34'][j]):>4}")
    b, a = res['before'], res['after']
    print(f"TOTAL front {b['front']['contained']:.1f} -> {a['front']['contained']:.1f} %, drawn->model {b['front']['drawn_to_model']:.2f} -> "
          f"{a['front']['drawn_to_model']:.2f} mm | 3/4 {b['v34']['contained']:.1f} -> {a['v34']['contained']:.1f} %, "
          f"{b['v34']['drawn_to_model']:.2f} -> {a['v34']['drawn_to_model']:.2f} mm  (3/4 outline unchanged: camera fixed)")
    col, row = L.PL._front_px()[1:]
    L.overlay(fin['Rf'], S3.DF, os.path.join(HERE, 'step3b_front_lines.png'), 'step 3b front')
    L.overlay(fin['R3'], fin['D3'], os.path.join(HERE, 'step3b_v34_lines.png'), 'step 3b 3/4')
    L.bands(fin['Rf'], os.path.join(HERE, 'step3b_front_bands.png'), 'step 3b front')
    L.bands(fin['R3'], os.path.join(HERE, 'step3b_v34_bands.png'), 'step 3b 3/4')
    for name, (x0, x1, z0, z1) in {'foot': (-60, 60, 0, 45), 'waist': (20, 115, 75, 115), 'neck': (-55, 55, 145, 190)}.items():
        cx0, cx1 = sorted([float(col(x0)), float(col(x1))]); r0, r1 = sorted([float(row(z1)), float(row(z0))])
        L.overlay(fin['Rf'], S3.DF, os.path.join(HERE, f'step3b_front_{name}_lines.png'), f'step 3b front {name}', crop=(cx0, r0, cx1, r1))
    print(f"done in {time.time() - t0:.0f} s")
