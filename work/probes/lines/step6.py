"""Step 6: FRONT reference with every zone weighted equally (3 height bands x centre / middle / sides = 9 cells),
so the sides (surface turning away) can't be sacrificed for the centre. Start: M13 (step 5).
Free: rib phase, drift (3), H, width distribution beta (arc<->angle) + gamma (tip<->crease warp), twist (k1, k2, max).
Guards: 3/4 lines contained >= 50 % (boundary check), front / 3/4 OUTLINE mean <= M11 + 0.03 mm."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step4 as S4
S3, L, X = S4.S3, S4.L, S4.X
import study as S, targets as T

M13 = S.load_model(os.path.join(L.ROOT, 'models', 'M13_rhino_ribdrift'))
P13 = np.array(S.load_E0(os.path.join(L.ROOT, 'models', 'M13_rhino_ribdrift'))[1], float)
cam = S4.cam; st11 = S4.st
TW = ['k1', 'k2', 'max_angle']
CAL = T.front()['calib']
ZB = ((0, 60), (60, 120), (120, 190)); ZONES = ((0, 0.4), (0.4, 0.75), (0.75, 1.05))
FLOOR34 = 50.0; OUT_TOL = 0.03


def build(x):
    phase, d1, d2, d3, H, beta, gamma = x[:7]
    p = P13.copy()
    for n, v in zip(TW, x[7:]):
        p[M13.NAMES.index(n)] = v
    sh = M13.shape(p)
    cfg = dict(N=23, dist='mix', beta=float(beta), gamma=float(gamma), H=float(H), phase=float(phase),
               drift=[0.0, float(d1), float(d2), float(d3)])
    return sh, cfg, p


_DP = {}


def zone_cells(R, M):
    D = S3.DF
    if 'z' not in _DP:
        pts = D['points']; r = pts[:, 1].astype(int); c = pts[:, 0].astype(int)
        z = R['V']['z_of_row'](r); x = (c - CAL['axis_col_px']) * CAL['mm_per_px_x']
        _DP.update(r=r, c=c, z=z, rel=np.abs(x) / T.half_width(np.clip(z, 0, 190)))
    d = M['dt_model'][_DP['r'], _DP['c']]
    cells = []
    for z0, z1 in ZB:
        for a, b in ZONES:
            s = (_DP['z'] >= z0) & (_DP['z'] < z1) & (_DP['rel'] >= a) & (_DP['rel'] < b)
            cells.append(float(np.mean(d[s] <= 0.3) * 100))
    return cells


def score(x, keep=False):
    sh, cfg, p = build(x)
    if M13.constraints(p) or not (-0.95 < cfg['gamma'] < 0.95):
        return None
    teeth = X.make(sh, st11, **cfg)
    Rf = L.render(sh, st11, 'front', teeth=teeth, V=S3.VF); Mf = L.metric(Rf, S3.DF, 0.3)
    R3 = L.render(sh, st11, 'v34', cam, teeth=teeth, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, 0.6)
    of, ov = S4.outline_errors(sh, teeth)
    r = dict(cells=zone_cells(Rf, Mf), front=Mf, v34=M3, of=of, ov=ov, cfg=cfg, p=p)
    if keep:
        r.update(Rf=Rf, R3=R3)
    return r


def objective(x):
    if S4.BASE_OUT is None:
        S4.init_base()
    r = score(x)
    if r is None:
        return 100.0
    pen = 30.0 * (max(0.0, r['of'] - S4.BASE_OUT[0] - OUT_TOL) + max(0.0, r['ov'] - S4.BASE_OUT[1] - OUT_TOL))
    pen += max(0.0, FLOOR34 - r['v34']['tot']['contained'])
    return -float(np.mean(r['cells'])) + pen


def x_of_m13():
    n = M13.NAMES
    return np.r_[P13[n.index('rib_phase')], P13[n.index('drift@63')], P13[n.index('drift@127')], P13[n.index('drift@190')],
                 M13.SETTINGS['H'], 0.0, 0.0, [P13[n.index(k)] for k in TW]]


def run(args):
    x0, maxfev = args
    S4.init_base()
    sc = [0.1, 0.12, 0.15, 0.2, 0.25, 0.3, 0.25, 0.02, 0.02, 0.3]
    simplex = np.array([x0] + [x0 + e for e in np.diag(sc)])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=maxfev, xatol=1e-3, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); S4.init_base()
    x13 = x_of_m13()
    starts = [x13.copy() for _ in range(4)]
    starts[1][5], starts[2][6], starts[3][6] = 0.5, 0.25, -0.25
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, [(x, 200) for x in starts]), key=lambda r: r[1])
    for x, f, n in res:
        print(f"  start -> mean cell {-f:.1f} %  beta {x[5]:+.2f} gamma {x[6]:+.2f} H {x[4]:.2f}  nfev {n}", flush=True)
    fin = score(res[0][0], keep=True); b13 = score(x13)
    m11 = S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh11 = m11[0].shape(m11[1])
    R11 = L.render(sh11, m11[0].SETTINGS, 'front', V=S3.VF); c11 = zone_cells(R11, L.metric(R11, S3.DF, 0.3))
    names = [f"z {a}-{b} {zn}" for a, b in ZB for zn in ('centre', 'middle', 'sides')]
    print("\ncell                    M11     M13    step6")
    for nm, a, b, c in zip(names, c11, b13['cells'], fin['cells']):
        print(f"{nm:22s} {a:5.1f}   {b:5.1f}   {c:5.1f}")
    print(f"mean cell: M11 {np.mean(c11):.1f}, M13 {np.mean(b13['cells']):.1f}, step6 {np.mean(fin['cells']):.1f} %")
    print(f"front contained (all points): M13 {b13['front']['tot']['contained']:.1f} -> {fin['front']['tot']['contained']:.1f} %; "
          f"3/4 lines {b13['v34']['tot']['contained']:.1f} -> {fin['v34']['tot']['contained']:.1f} %; outline front "
          f"{S4.BASE_OUT[0]:.3f}->{fin['of']:.3f}, 3/4 {S4.BASE_OUT[1]:.3f}->{fin['ov']:.3f} mm")
    print("layout:", fin['cfg']); print("twist:", {k: (round(float(P13[M13.NAMES.index(k)]), 4), round(float(fin['p'][M13.NAMES.index(k)]), 4)) for k in TW})
    json.dump(dict(cfg=fin['cfg'], params=dict(zip(M13.NAMES, map(float, fin['p']))), cells=dict(M11=c11, M13=b13['cells'], step6=fin['cells']),
                   names=names, front=fin['front']['tot'], v34=fin['v34']['tot'], outline=(fin['of'], fin['ov'])),
              open(os.path.join(HERE, 'step6_result.json'), 'w'), indent=1)
    col, row = L.PL._front_px()[1:]
    L.bands(fin['Rf'], os.path.join(HERE, 'step6_front_bands.png'), 'step 6 front')
    cx0, cx1 = sorted([float(col(-95)), float(col(95))]); r0, r1 = sorted([float(row(190)), float(row(60))])
    L.bands(fin['Rf'], os.path.join(HERE, 'step6_front_bands_upper.png'), 'step 6 front z 60-190', crop=(cx0, r0, cx1, r1))
    r0, r1 = sorted([float(row(70)), float(row(0))])
    L.bands(fin['Rf'], os.path.join(HERE, 'step6_front_bands_lower.png'), 'step 6 front z 0-70', crop=(cx0, r0, cx1, r1))
    L.bands(fin['R3'], os.path.join(HERE, 'step6_v34_bands.png'), 'step 6 3/4')
    print(f"done in {time.time() - t0:.0f} s")
