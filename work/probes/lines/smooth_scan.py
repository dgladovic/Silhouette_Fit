"""Step 2 of M15b: smooth the M15 layout + groove-width fields (C2 interpolation, penalised smoothing, width limit) and see
what it costs in line F1 (smooth tooth sigma 0.06, as built) vs what it gains in smoothness."""
import os, sys, json, time, warnings, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import smoothfield as SF
SIGMA = 0.06
CONF = [('bilinear (M15)', None), ('cubic only', (0, 0, None)), ('l 0.3 s 0.2', (0.3, 0.3, 0.2)), ('l 1 s 0.2', (1, 1, 0.2)),
        ('l 3 s 0.2', (3, 3, 0.2)), ('l 10 s 0.2', (10, 10, 0.2)), ('l 1 s 0.12', (1, 1, 0.12)), ('l 3 s 0.12', (3, 3, 0.12))]
_S = {}


def setup():
    if not _S:
        import s14_34 as B, geometry as G
        _S['B'] = B; _S['F0'] = B.f['F'].copy(); _S['G0'] = B.f['GW'].copy(); _S['bil'] = B.M._bilinear
        Z1 = np.arange(0, 190.01, 1.0); Q = G.points(B.SH, Z1, B.ST, True)
        _S['A14'] = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1); _S['Z1'] = Z1
    return _S


def set_field(F, GW, cubic):
    S = setup(); B = S['B']; B.f['F'][:] = F; B.f['GW'][:] = GW
    if cubic:
        cache = {}
        def interp(A, u, z, R):
            key = id(A)
            if key not in cache: cache[key] = SF.fine(A, B.f['UK'], B.f['ZK'], R)
            return SF.at(cache[key], u, z, R)
        B.M._bilinear = interp
    else:
        B.M._bilinear = S['bil']


def evaluate(F, GW, cubic, sigma=SIGMA):
    S = setup(); B = S['B']; import rounded as RD
    set_field(F, GW, cubic)
    out = {}
    for v in ('front', 'v34'):
        V, D, th = B.views()[v]; T7, gm = B.M.built_teeth(B.SH, B.Z, B.f['d34'] if v == 'v34' else 0.0)
        pr = dict(g=B.f['g_ref'], hs=B.f['profile']['hs'], p=B.f['profile']['p'], creases=('shoulder',), contours=True, M=8, gmap=gm, sigma=sigma)
        Rr = RD.render(B.SH, B.ST, v, B.cam, pr, V=V, teeth=T7); out[v] = RD.metric(Rr, D, th)
        if v == 'front': out['front03'] = RD.metric(Rr, D, 0.3)
    T1, gm1 = B.M.built_teeth(B.SH, S['Z1']); out['stats'] = SF.stats(T1, S['Z1'], S['A14'])
    out['gm'] = (float(gm1.min()), float(np.percentile(gm1, 99)), float(gm1.max()))
    return out


def job(c):
    name, par = c; S = setup()
    F, GW = S['F0'].copy(), S['G0'].copy()
    if par and (par[0] or par[1] or par[2]):
        F = SF.regularize(F, par[0], par[1], par[2]); GW = np.clip(SF.regularize(GW, par[0], par[1], None), 0.12, 0.55)
    return name, evaluate(F, GW, par is not None), F, GW


def line(name, o):
    s = o['stats']
    return (f"{name:16s} front {o['front']['f1']:5.1f} @0.3 {o['front03']['f1']:5.1f}  3/4 {o['v34']['f1']:5.1f} | width {s['width_min']:.2f}..{s['width_max']:.2f} "
            f"(p1 {s['width_p1']:.2f} p99 {s['width_p99']:.2f})  apex p99/max {s['apex_p99']:.2f}/{s['apex_max']:.2f}  bend p99/max {s['bend_p99']:.3f}/{s['bend_max']:.3f}  gm max {o['gm'][2]:.2f}")


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); S = setup(); A = S['A14']; Z1 = S['Z1']
    print("M14 reference: " + str({k: round(v, 3) for k, v in SF.stats(A, Z1, A).items()}))
    res = {}
    with ProcessPoolExecutor(4) as ex:
        for name, o, F, GW in ex.map(job, CONF):
            print(line(name, o), flush=True); res[name] = dict(o, F=F.tolist(), GW=GW.tolist())
    json.dump(res, open(os.path.join(HERE, 'smooth_scan.json'), 'w'))
    print(f"done in {time.time() - t0:.0f} s")
