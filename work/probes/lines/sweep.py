import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, teeth_ext as X
m, p, cam = L.S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p); st = m.SETTINGS
VF = L.view_setup('front'); V3 = L.view_setup('v34', cam)
DF = L.drawn('front', VF); D3 = L.drawn('v34', V3)


def score(cfg, both=False):
    t = X.make(sh, st, **cfg)
    Mf = L.metric(L.render(sh, st, 'front', teeth=t, V=VF), DF)
    r = dict(front=Mf['tot']['contained'], front_d=Mf['tot']['drawn_to_model'], seg=[s['contained'] for s in Mf['seg']])
    if both:
        M3 = L.metric(L.render(sh, st, 'v34', cam, teeth=t, V=V3), D3)
        r.update(v34=M3['tot']['contained'], v34_d=M3['tot']['drawn_to_model'])
    return r


BASE = dict(N=23, phase=0.0, dist='param', beta=0.0, H=2.0, skew=0.0)
PH = np.arange(0, 1, 0.05)


def best_phase(cfg):
    rs = [(ph, score(dict(cfg, phase=ph))) for ph in PH]
    ph, r = max(rs, key=lambda x: x[1]['front'])
    r = score(dict(cfg, phase=ph), both=True); r['phase'] = float(ph); r['phase_curve'] = [round(x[1]['front'], 1) for x in rs]
    return r


out = {}
t0 = time.time()
sweeps = {'N': [dict(BASE, N=n) for n in (20, 21, 22, 23, 24, 25, 26)],
          'dist': [dict(BASE, dist=d) for d in ('param', 'angle', 'arc')] + [dict(BASE, dist='mix', beta=b) for b in (-0.5, 0.5, 1.5)],
          'H': [dict(BASE, H=h) for h in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0)],
          'skew': [dict(BASE, skew=k) for k in (-0.3, -0.15, 0.0, 0.15, 0.3)]}
for name, cfgs in sweeps.items():
    out[name] = []
    for cfg in cfgs:
        r = best_phase(cfg)
        lab = {k: v for k, v in cfg.items() if v != BASE[k] or k == name}
        out[name].append(dict(cfg=cfg, **r))
        print(f"{name:5s} {str(lab):38s} best phase {r['phase']:.2f}: front contained {r['front']:.1f} %, drawn->model {r['front_d']:.2f} mm | 3/4 {r['v34']:.1f} %, {r['v34_d']:.2f} mm   ({time.time()-t0:.0f} s)", flush=True)
json.dump(out, open(os.path.join(HERE, 'sweep_step2.json'), 'w'), indent=1)
