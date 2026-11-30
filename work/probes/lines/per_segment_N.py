"""Which rib count fits each 10 mm band best (phase free per band)? Tests 'a new rib appears at the wide part'.
Parallel over N (one process per N)."""
import os, sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
NS = list(range(18, 29)); PH = np.arange(0, 1, 0.05)


def run_n(n):
    import lines as L, teeth_ext as X
    m, p, cam = L.S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p); st = m.SETTINGS
    VF = L.view_setup('front'); DF = L.drawn('front', VF)
    rows = []
    for ph in PH:
        t = X.make(sh, st, N=n, phase=float(ph), dist='arc', H=2.0)
        M = L.metric(L.render(sh, st, 'front', teeth=t, V=VF), DF)
        rows.append([s['contained'] for s in M['seg']])
    return n, np.array(rows, float)          # (phase, segment)


if __name__ == '__main__':
    os.environ['OMP_NUM_THREADS'] = '1'
    with ProcessPoolExecutor(len(NS)) as ex:
        res = dict(ex.map(run_n, NS))
    best = np.array([res[n].max(0) for n in NS])                    # (N, segment): best over phase
    print('segment: best N (contained %), runner-up | r0 at segment centre')
    import lines as L
    m, p, cam = L.S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p)
    out = []
    for j in range(19):
        o = np.argsort(-best[:, j]); n1, n2 = NS[o[0]], NS[o[1]]
        r0 = float(sh.r0(np.array([10 * j + 5.0]))[0])
        out.append(dict(seg=f"S{j+1:02d}", bestN=n1, contained=round(best[o[0], j], 1), second=n2, second_c=round(best[o[1], j], 1), r0=round(r0, 1),
                        curve={str(n): round(best[i, j], 1) for i, n in enumerate(NS)}))
        print(f"S{j+1:02d} (r0 {r0:5.1f}): best N {n1} ({best[o[0], j]:.0f} %), next {n2} ({best[o[1], j]:.0f} %)   " +
              ' '.join(f"{n}:{best[i, j]:.0f}" for i, n in enumerate(NS)))
    json.dump(out, open(os.path.join(HERE, 'per_segment_N.json'), 'w'), indent=1)
