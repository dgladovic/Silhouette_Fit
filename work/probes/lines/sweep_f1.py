"""Two-sided check (recall, precision, F1 at 0.3 mm) for M14, and the rib count N re-tested with F1 (phase optimised)."""
import os, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def run(n):
    import lines as L, teeth_ext as X, study as S
    m, p, cam = S.load_E0(os.path.join(L.ROOT, 'models', 'M14_rhino_ribspacing')); sh = m.shape(p); st = m.SETTINGS
    VF = L.view_setup('front'); DF = L.drawn('front', VF)
    best = None
    for H in (1.5, 2.0, 2.5):
        for ph in np.arange(0, 1, 0.05):
            t = X.make(sh, st, N=n, phase=float(ph), dist='arc', H=H, warp=sh.rib_spacing)
            M = L.metric(L.render(sh, st, 'front', teeth=t, V=VF), DF, 0.3)['tot']
            if best is None or M['f1'] > best[0]['f1']:
                best = (M, ph, H)
    return n, best


if __name__ == '__main__':
    import lines as L, study as S
    m, p, cam = S.load_E0(os.path.join(L.ROOT, 'models', 'M14_rhino_ribspacing')); sh = m.shape(p)
    VF = L.view_setup('front'); DF = L.drawn('front', VF)
    t = L.metric(L.render(sh, m.SETTINGS, 'front', V=VF), DF, 0.3)['tot']
    print(f"M14: recall {t['contained']:.1f} %, precision {t['precision']:.1f} %, F1 {t['f1']:.1f} %")
    with ProcessPoolExecutor(8) as ex:
        for n, (M, ph, H) in ex.map(run, range(18, 26)):
            print(f"N={n}: best F1 {M['f1']:.1f} % (recall {M['contained']:.1f}, precision {M['precision']:.1f}) at phase {ph:.2f}, H {H}", flush=True)
