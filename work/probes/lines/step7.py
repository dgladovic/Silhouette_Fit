"""Step 7: NO drift. M11 shape frozen (radius, twist, base) -> the traced-rib check stays M11's (0.28 mm).
Free: rib phase, apex height H, rib-spacing profile around the lobe (c1, s1, c2, s2; teeth_ext.spacing_map).
Objective: front rib lines, 9 zones (3 heights x centre / middle / sides) weighted equally.
Guards: 3/4 lines contained >= 50 % (boundary check), front / 3/4 OUTLINE mean <= M11 + 0.03 mm."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step6 as S6
S4, S3, L, X = S6.S4, S6.S3, S6.L, S6.X
m, p11, cam, st = S4.m, S4.p0, S4.cam, S4.st
SH = m.shape(p11)


def cfg_of(x):
    phase, H, c1, s1, c2, s2 = x
    return dict(N=23, dist='arc', H=float(H), phase=float(phase), warp=(float(c1), float(s1), float(c2), float(s2)))


def score(x, keep=False):
    cfg = cfg_of(x)
    teeth = X.make(SH, st, **cfg)
    Rf = L.render(SH, st, 'front', teeth=teeth, V=S3.VF); Mf = L.metric(Rf, S3.DF, 0.3)
    R3 = L.render(SH, st, 'v34', cam, teeth=teeth, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, 0.6)
    of, ov = S4.outline_errors(SH, teeth)
    r = dict(cells=S6.zone_cells(Rf, Mf), front=Mf, v34=M3, of=of, ov=ov, cfg=cfg)
    if keep:
        r.update(Rf=Rf, R3=R3)
    return r


def objective(x):
    if S4.BASE_OUT is None:
        S4.init_base()
    if np.any(np.abs(x[2:]) > 1.5) or not (0.8 < x[1] < 4.0):
        return 100.0
    r = score(x)
    pen = 30.0 * (max(0.0, r['of'] - S4.BASE_OUT[0] - S6.OUT_TOL) + max(0.0, r['ov'] - S4.BASE_OUT[1] - S6.OUT_TOL))
    pen += max(0.0, S6.FLOOR34 - r['v34']['tot']['contained'])
    return -float(np.mean(r['cells'])) + pen


def run(args):
    x0, maxfev = args
    S4.init_base()
    sc = [0.12, 0.3, 0.25, 0.25, 0.2, 0.2]
    simplex = np.array([x0] + [x0 + e for e in np.diag(sc)])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=maxfev, xatol=1e-3, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); S4.init_base()
    starts = [np.array([ph, 2.0, 0, 0, 0, 0], float) for ph in (0.0, 0.25, 0.5, 0.75)]
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, [(x, 220) for x in starts]), key=lambda r: r[1])
    for x, f, n in res:
        print(f"  start -> mean cell {-f:.1f} %  phase {x[0]:.3f} H {x[1]:.2f} warp {np.round(x[2:], 3)}  nfev {n}", flush=True)
    fin = score(res[0][0], keep=True)
    uni = max((score(np.array([ph, 2.0, 0, 0, 0, 0])) for ph in np.arange(0, 1, 0.05)), key=lambda r: np.mean(r['cells']))
    R11 = L.render(SH, st, 'front', V=S3.VF); c11 = S6.zone_cells(R11, L.metric(R11, S3.DF, 0.3))
    names = [f"z {a}-{b} {zn}" for a, b in S6.ZB for zn in ('centre', 'middle', 'sides')]
    print("\ncell                   M11 layout   uniform+best phase   step7 (spacing profile)")
    for nm, a, b, c in zip(names, c11, uni['cells'], fin['cells']):
        print(f"{nm:22s} {a:6.1f}        {b:6.1f}               {c:6.1f}")
    print(f"mean cell: M11 {np.mean(c11):.1f}, uniform {np.mean(uni['cells']):.1f}, step7 {np.mean(fin['cells']):.1f} %")
    print(f"front contained (all points) {fin['front']['tot']['contained']:.1f} %, drawn->model {fin['front']['tot']['drawn_to_model']:.2f} mm; "
          f"3/4 lines {fin['v34']['tot']['contained']:.1f} %; outline front {S4.BASE_OUT[0]:.3f}->{fin['of']:.3f}, 3/4 {S4.BASE_OUT[1]:.3f}->{fin['ov']:.3f} mm")
    print("layout:", fin['cfg'])
    sp = X.spacing_map(fin['cfg']['warp']); w = np.linspace(0, 1, 9)
    width = np.gradient(sp(np.linspace(0, 1, 401)), np.linspace(0, 1, 401))
    print("relative rib width around the lobe (tip -> crease -> next tip, 1 = uniform):",
          ' '.join(f"{width[int(round(v * 400))]:.2f}" for v in w))
    json.dump(dict(cfg=fin['cfg'], cells=dict(M11=c11, uniform=uni['cells'], step7=fin['cells']), names=names,
                   front=fin['front']['tot'], v34=fin['v34']['tot'], outline=(fin['of'], fin['ov']), all=[[list(map(float, r[0])), float(-r[1])] for r in res]),
              open(os.path.join(HERE, 'step7_result.json'), 'w'), indent=1)
    col, row = L.PL._front_px()[1:]
    cx0, cx1 = sorted([float(col(-95)), float(col(95))])
    for tag, (za, zb) in (('upper', (60, 190)), ('lower', (0, 70))):
        r0, r1 = sorted([float(row(zb)), float(row(za))])
        L.bands(fin['Rf'], os.path.join(HERE, f'step7_front_bands_{tag}.png'), f'step 7 front z {za}-{zb}', crop=(cx0, r0, cx1, r1))
    L.bands(fin['Rf'], os.path.join(HERE, 'step7_front_bands.png'), 'step 7 front')
    L.bands(fin['R3'], os.path.join(HERE, 'step7_v34_bands.png'), 'step 7 3/4')
    print(f"done in {time.time() - t0:.0f} s")
