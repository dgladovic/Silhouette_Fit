import os, sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
PH = np.arange(0, 1, 0.025)


def run(ph):
    import lines as L, teeth_ext as X
    m, p, cam = L.S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p); st = m.SETTINGS
    VF = L.view_setup('front'); DF = L.drawn('front', VF)
    out = {}
    for n in (22, 23):
        M = L.metric(L.render(sh, st, 'front', teeth=X.make(sh, st, N=n, phase=float(ph), dist='arc', H=2.0), V=VF), DF)
        out[n] = [s['contained'] for s in M['seg']]
    return ph, out


if __name__ == '__main__':
    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(run, PH))
    for n in (22, 23):
        A = np.array([r[1][n] for r in res])                      # (phase, seg)
        best = PH[A.argmax(0)]
        un = np.unwrap(best * 2 * np.pi) / (2 * np.pi)            # phase is periodic (1 = one rib)
        print(f"N={n}: best phase per segment (in ribs, unwrapped):", ' '.join(f"{v:+.2f}" for v in un))
        print(f"       contained at best:                ", ' '.join(f"{v:4.0f}" for v in A.max(0)))
        json.dump(dict(N=n, phase=un.tolist(), contained=A.max(0).tolist()), open(os.path.join(HERE, f'phase_drift_N{n}.json'), 'w'))
