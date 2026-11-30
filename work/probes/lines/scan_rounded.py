"""Decisive test of the rounded-rib hypothesis (idea 1, 2026-12-01).
For each rib profile: scan the rib phase (a shift of the whole rib layout along the section, in ribs) and score the front
(F1 @0.5 mm) and 3/4 (F1 @0.6 mm) line drawings. Sharp teeth need different phases for the two views (~1/8 rib apart);
if the drawings show rounded ribs, the right profile should make ONE phase best for both views, with higher F1."""
import os, sys, json, time, warnings, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, study as S, rounded as RD

m, p, cam = S.load_E0(os.path.join(L.ROOT, 'models', 'M14_rhino_ribspacing')); SH = m.shape(p); ST = m.SETTINGS
PHASES = np.round(np.arange(-12, 12) / 24, 4)
_V = {}


def views():
    if not _V:
        VF = L.view_setup('front'); V3 = L.view_setup('v34', cam)
        _V.update(front=(VF, L.drawn('front', VF), 0.5), v34=(V3, L.drawn('v34', V3), 0.6))
    return _V


def scan(args):
    name, prof, phases = args
    out = {}
    for view, (V, D, th) in views().items():
        out[view] = [RD.metric(RD.render(SH, ST, view, cam, prof, V=V, phase=float(ph)), D, th)['f1'] for ph in phases]
    return name, prof, list(map(float, phases)), out


def report(name, phases, out):
    f, v = np.array(out['front']), np.array(out['v34'])
    i, j = int(np.argmax(f)), int(np.argmax(v)); k = int(np.argmax(f + v))
    print(f"{name:34s} front best {f[i]:5.1f} @ {phases[i]:+.3f} | 3/4 best {v[j]:5.1f} @ {phases[j]:+.3f} | "
          f"phase gap {abs((phases[i] - phases[j] + 0.5) % 1 - 0.5):.3f} rib | joint best @ {phases[k]:+.3f}: front {f[k]:5.1f}  3/4 {v[k]:5.1f}", flush=True)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    jobs = [('sharp (M14 teeth)', RD.SHARP, PHASES)]
    for g in (0.1, 0.2, 0.3):
        for hs in (0.3, 0.7):
            for pp in (1.5, 2.5):
                jobs.append((f"g {g} hs {hs} p {pp} shoulders", dict(g=g, hs=hs, p=pp, creases=('shoulder',), contours=True, M=6), PHASES))
    jobs.append(("g 0.2 hs 0.5 p 2 shoulders+bottom", dict(g=0.2, hs=0.5, p=2.0, creases=('shoulder', 'bottom'), contours=True, M=6), PHASES))
    jobs.append(("g 0 p 2 (cusps, round crest)", dict(g=0.0, hs=0.0, p=2.0, creases=('bottom',), contours=True, M=6), PHASES))
    jobs.append(("g 0.2 hs 0.5 p 2 contours only", dict(g=0.2, hs=0.5, p=2.0, creases=(), contours=True, M=6), PHASES))
    res = []
    with ProcessPoolExecutor(4) as ex:
        for name, prof, ph, out in ex.map(scan, jobs):
            report(name, ph, out); res.append(dict(name=name, prof={k: (list(v) if isinstance(v, tuple) else v) for k, v in prof.items()}, phases=ph, **out))
    json.dump(res, open(os.path.join(HERE, 'scan_rounded.json'), 'w'), indent=1)
    print(f"done in {time.time() - t0:.0f} s")
