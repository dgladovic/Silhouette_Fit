"""Step 8: variable apex height H(z) on M14 (4 knots z 0/63/127/190, Catmull-Rom). Rib layout (phase, spacing profile)
and M14's shape fixed. The radius is reduced by (H(z) - H0) so the outline stays put (pure rib-height effect).
Objective: front rib lines, 9 equally weighted zones. Guards: 3/4 lines >= 50 %, outlines <= M11 + 0.03 mm."""
import os, sys, json, time, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import step6 as S6
S4, S3, L, X = S6.S4, S6.S3, S6.L, S6.X
import study as S, curves as C

M14, P14, _ = S.load_E0(os.path.join(L.ROOT, 'models', 'M14_rhino_ribspacing'))
cam = S4.cam; st11 = S4.st
SH14 = M14.shape(P14); H0 = M14.SETTINGS['H']
n = M14.NAMES
LAY = dict(N=23, dist='arc', phase=float(P14[n.index('rib_phase')]), warp=tuple(float(P14[n.index(k)]) for k in ('sp_c1', 'sp_s1', 'sp_c2', 'sp_s2')))
KZ = [0.0, 63.333, 126.667, 190.0]


class Comp:
    """M14 shape with the radius reduced by H(z) - H0 (keeps the outline when the rib height changes)."""
    def __init__(self, Hk):
        self.twist, self.rho, self.zt = SH14.twist, SH14.rho, SH14.zt
        self.r0 = lambda z: SH14.r0(z) - (C.catmull_keys(KZ, Hk, np.asarray(z, float)) - H0)


def score(Hk, keep=False):
    sh = Comp(list(Hk))
    teeth = X.make(sh, st11, H=list(Hk), **LAY)
    Rf = L.render(sh, st11, 'front', teeth=teeth, V=S3.VF); Mf = L.metric(Rf, S3.DF, 0.3)
    R3 = L.render(sh, st11, 'v34', cam, teeth=teeth, V=S3.V3_0); M3 = L.metric(R3, S3.D3_0, 0.6)
    of, ov = S4.outline_errors(sh, teeth)
    r = dict(cells=S6.zone_cells(Rf, Mf), front=Mf, v34=M3, of=of, ov=ov)
    if keep:
        r.update(Rf=Rf, R3=R3)
    return r


def objective(Hk):
    if S4.BASE_OUT is None:
        S4.init_base()
    if np.any(np.asarray(Hk) < 0.5) or np.any(np.asarray(Hk) > 5.0):
        return 100.0
    r = score(Hk)
    pen = 30.0 * (max(0.0, r['of'] - S4.BASE_OUT[0] - S6.OUT_TOL) + max(0.0, r['ov'] - S4.BASE_OUT[1] - S6.OUT_TOL))
    pen += max(0.0, S6.FLOOR34 - r['v34']['tot']['contained'])
    return -float(np.mean(r['cells'])) + pen


def run(x0):
    S4.init_base()
    simplex = np.array([x0] + [x0 + e for e in np.diag([0.5] * 4)])
    r = minimize(objective, x0, method='Nelder-Mead', options=dict(maxfev=120, xatol=0.01, fatol=0.05, initial_simplex=simplex))
    return r.x, r.fun, r.nfev


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); S4.init_base()
    base = score([H0] * 4)
    # 1) one-at-a-time sweep: H at one knot, the others at H0 (what does each height band want?)
    print("one-knot sweep (mean of 9 zones %):  H =  1.0   1.5   2.0   2.5   3.0   3.5")
    for j, z in enumerate(KZ):
        row = []
        for h in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
            Hk = [H0] * 4; Hk[j] = h; row.append(np.mean(score(Hk)['cells']))
        print(f"   knot z={z:5.1f}:                        " + "  ".join(f"{v:4.1f}" for v in row), flush=True)
    # 2) fit all 4 knots
    starts = [np.full(4, H0), np.array([1.5, 2.0, 2.5, 2.0]), np.array([2.5, 2.0, 1.5, 2.0]), np.array([2.0, 2.5, 2.5, 1.5])]
    with ProcessPoolExecutor(4) as ex:
        res = sorted(ex.map(run, starts), key=lambda r: r[1])
    for x, f, k in res:
        print(f"  fit -> mean cell {-f:.1f} %  H(z) at 0/63/127/190 = {np.round(x, 2)}  nfev {k}", flush=True)
    fin = score(res[0][0], keep=True)
    print("\ncell                   M14 (H const 2.03)   H(z) fitted")
    for nm, a, b in zip([f"z {a}-{b} {zn}" for a, b in S6.ZB for zn in ('centre', 'middle', 'sides')], base['cells'], fin['cells']):
        print(f"{nm:22s} {a:6.1f}               {b:6.1f}")
    print(f"mean cell {np.mean(base['cells']):.1f} -> {np.mean(fin['cells']):.1f} %; front contained {base['front']['tot']['contained']:.1f} -> "
          f"{fin['front']['tot']['contained']:.1f} %; 3/4 lines {base['v34']['tot']['contained']:.1f} -> {fin['v34']['tot']['contained']:.1f} %; "
          f"outline front {base['of']:.3f} -> {fin['of']:.3f}, 3/4 {base['ov']:.3f} -> {fin['ov']:.3f} mm")
    json.dump(dict(H_knots_z=KZ, H=list(map(float, res[0][0])), H0=H0, cells_base=base['cells'], cells=fin['cells'],
                   front=fin['front']['tot'], v34=fin['v34']['tot'], outline=(fin['of'], fin['ov'])),
              open(os.path.join(HERE, 'step8_result.json'), 'w'), indent=1)
    col, row = L.PL._front_px()[1:]
    cx0, cx1 = sorted([float(col(-95)), float(col(95))])
    for tag, (za, zb) in (('upper', (60, 190)), ('lower', (0, 70))):
        r0, r1 = sorted([float(row(zb)), float(row(za))])
        L.bands(fin['Rf'], os.path.join(HERE, f'step8_front_bands_{tag}.png'), f'step 8 H(z) front z {za}-{zb}', crop=(cx0, r0, cx1, r1))
    print(f"done in {time.time() - t0:.0f} s")
