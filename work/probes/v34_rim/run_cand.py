"""Run one M11 3/4-rim candidate and write work/candidates/<stamp>_M11_v34_<tag>/.
usage: python run_cand.py <tag>      (env MAXNFEV = cap per stage, default 60)"""
import os, sys, json, time, datetime
import numpy as np
from fitlib import *

TAG = sys.argv[1]
CAM0 = os.environ.get('CAM0')        # optional: candidate.json whose camera starts the fit
CAM_START = json.load(open(CAM0))['camera'] if CAM0 else None
ALL = list(model.NAMES)
CANDS = {
    # tag: (free M11 names, local keys, W34, description)
    'camera':         ((), (), 1.0, 'camera refit only (6 params incl. perspective) with score.fit_camera (diff_step 1e-4), shape = M11 E0'),
    'camera-given':   ((), (), 1.0, 'shape = M11 E0 unchanged (orient too); camera = the one found by the soft_l1 joint fit '
                                    '(orient run, camera + orient free, orient moved only 0.02 deg and is dropped), then the '
                                    'standard score.fit_camera polish'),
    'camera-coarse':  ((), (), 1.0, 'camera refit only (6 params incl. perspective), coarse finite-difference steps 1e-2 -> 1e-3 '
                                    'and 9 azimuth/elevation starts, lowest sum of squares; shape = M11 E0 unchanged'),
    'orient':         (('orient_deg',), (), 1.0, 'orientation offset + camera, joint front + 3/4'),
    'rimlocal-front': ((), ('dr', 'dv', 'ds'), 0.0, 'rim-local bumps (z 0-30) on r0, v, s, front only (3/4 held out)'),
    'rimlocal':       ((), ('dr', 'dv', 'ds'), 1.0, 'rim-local bumps (z 0-30) on r0, v, s + camera, joint front + 3/4, M11 params frozen'),
    'rimlocal-tw':    ((), ('dr', 'dv', 'ds', 'dt'), 1.0, 'rim-local bumps (z 0-30) on r0, v, s, twist + camera, joint, M11 frozen'),
    'rimvs':          ((), ('dv', 'ds'), 1.0, 'rim-local bumps (z 0-30) on base v, s only + camera, joint, M11 frozen'),
    'joint-all':      ('all', (), 1.0, 'all 24 M11 params + camera, joint front + 3/4 (W34 = 1)'),
    'joint-all-rim':  ('all', ('dr', 'dv', 'ds'), 1.0, 'all 24 M11 params + rim-local r0/v/s bumps + camera, joint'),
    'joint-base':     (('v@0', 'v@63', 's@0', 's@63', 'orient_deg'), (), 1.0, 'M11 base knots v/s at z 0, 63 + orient + camera, joint'),
}
free, local, W34, desc = CANDS[TAG.split('+')[0]]
if CAM0: desc += f' (camera start: {os.path.basename(os.path.dirname(CAM0))})'
stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M')
OUT = os.path.join(ROOT, 'work', 'candidates', f'{stamp}_M11_v34_{TAG}')
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
before = evaluate_ext(P_E0, {}, CAM_E0, fit_cam=False)          # saved E0 camera (its own optimum, see cam_probe.py)
if TAG == 'camera':
    p, loc = P_E0.copy(), {}
    cam = SC.fit_camera(SC.points3d(model.shape(P_E0), ST, True), CAM_E0)
    info = dict(cost=None, nfev=None, cap_hit=None)
elif TAG == 'camera-given':
    p, loc = P_E0.copy(), {}
    cam = list(CAM_START)
    info = dict(cost=None, camera_source=CAM0)
elif TAG == 'camera-coarse':
    from scipy.optimize import least_squares
    p, loc = P_E0.copy(), {}
    P3 = SC.points3d(model.shape(P_E0), ST, True)
    lb = np.array([-np.inf] * 5 + [0.0]); ub = np.array([np.inf] * 5 + [0.01])
    runs = []
    for daz in (-1.0, 0.0, 1.0):
        for delv in (-0.5, 0.0, 0.5):
            x = np.array(CAM_E0[:6], float); x[0] += daz; x[1] += delv
            x = np.clip(x, lb + 1e-9, ub - 1e-9)
            for ds in (1e-2, 1e-3):
                r = least_squares(lambda c: SC.v34_residual(P3, list(c) + [1.0])[0], x, bounds=(lb, ub),
                                  x_scale=[1, 1, 0.01, 1, 1, 1e-4], diff_step=ds, max_nfev=300)
                x = r.x
            runs.append((float(np.sum(r.fun ** 2)), list(map(float, x)), daz, delv))
    runs.sort(key=lambda t: t[0])
    cam = runs[0][1] + [1.0]
    info = dict(cost=runs[0][0] / 2, starts=[dict(daz=a, delv=b, ssq=round(c, 2), cam=[round(v, 5) for v in x]) for c, x, a, b in runs])
else:
    pr = Problem(free=free, local=local, W34=W34, cam0=CAM_START)
    p, loc, cam, info = pr.fit(max_nfev=int(os.environ.get('MAXNFEV', 60)))
after = evaluate_ext(p, loc, cam, fit_cam=True)                 # as built, camera refit (E0 protocol)
cons = constraints_ext(p, loc)
secs = round(time.time() - t0, 1)

K = ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean')
TOL = SC.SEGS['regression_tolerance']


def regress(b, a):
    out = []
    for k, tol in (('sil_max', TOL['sil_max_mm']), ('rib_mean', TOL['rib_mean_mm']), ('v34_mean', TOL['v34_mean_mm'])):
        if b[k] is not None and a[k] is not None and a[k] - b[k] > tol:
            out.append(f"{k} {b[k]:.2f}->{a[k]:.2f}")
    if b['within1'] is not None and a['within1'] is not None and b['within1'] - a['within1'] > TOL['rib_within_1mm_pct']:
        out.append(f"within1 {b['within1']:.0f}->{a['within1']:.0f}")
    return out


segs = []
for b, a in zip(before['seg'], after['seg']):
    segs.append(dict(id=b['id'], before={k: b[k] for k in K + ('pass_front', 'pass_v34')},
                     after={k: a[k] for k in K + ('pass_front', 'pass_v34')}, regressions=regress(b, a)))
tb, ta = before['tot'], after['tot']
regs = [f"{s['id']}: " + ', '.join(s['regressions']) for s in segs if s['regressions']]
params = [dict(name=n, old=float(P_E0[i]), new=float(p[i])) for i, n in enumerate(ALL) if abs(p[i] - P_E0[i]) > 1e-9]
cmd = f"cd work/probes/v34_rim && " + (f"CAM0={os.path.relpath(CAM0, os.path.join(ROOT, 'work', 'probes', 'v34_rim'))} " if CAM0 else '') + f"MAXNFEV={os.environ.get('MAXNFEV', 60)} python run_cand.py {TAG}"
used = bool(W34 > 0) and not TAG.startswith('camera')
cand = dict(model='M11', tag=TAG, description=desc, v34_used_in_fit=used,
            note_v34=('only the camera is fitted to the 3/4 drawing (as in every evaluation); shape unchanged -> 3/4 still held out for the shape' if TAG.startswith('camera') else
                      '3/4 drawing used in the fit -> 3/4 is no longer an independent check' if used else
                      '3/4 held out (front-only fit)'),
            base=dict(params='models/M11_rhino_nurbs/E0_fit/params.json', camera=CAM_E0),
            free_params=list(ALL) if free == 'all' else list(free),
            local_bumps=dict(keys=list(local),
                             basis='uniform cubic B-spline, centres z 0 / 7.5 / 15 mm, spacing 7.5 -> exactly 0 for z >= 30',
                             units=dict(dr='mm added to r0', dv='added to valley radius ratio v', ds='deg added to s',
                                        dt='deg added to twist'),
                             values={k: list(map(float, v)) for k, v in loc.items()}),
            names=ALL, values=list(map(float, p)), settings=ST, camera=list(map(float, after['camera'])),
            params_changed=params, constraints=cons or 'OK', fit=dict(info, seconds=secs),
            totals=dict(before={k: tb[k] for k in ('front_pass', 'v34_pass', 'sil_max', 'rib_mean', 'within1', 'v34_mean')},
                        after={k: ta[k] for k in ('front_pass', 'v34_pass', 'sil_max', 'rib_mean', 'within1', 'v34_mean')}),
            segments=segs, regressions=regs, command=cmd,
            needs_model_change=bool(local), fusion_recheck_needed=bool(local) or len(params) > 0)
json.dump(S.jsonable(cand), open(os.path.join(OUT, 'candidate.json'), 'w'), indent=1)
sh = shape_ext(p, loc)
PL.overlay_v34(sh, ST, after['camera'], os.path.join(OUT, 'overlay_v34.png'), True, f'M11 v34 {TAG}')
PL.overlay_front(sh, ST, os.path.join(OUT, 'overlay_front.png'), True, f'M11 v34 {TAG}')
f = lambda v, k: '-' if v is None else (f"{v:.0f}" if k == 'within1' else f"{v:.2f}")
pf = lambda x: 'P' if x else 'F'
L = [f"# M11 3/4 rim candidate `{TAG}`\n", desc + "\n",
     f"3/4 used in the fit: **{used}** ({cand['note_v34']})  ",
     f"front {tb['front_pass']} -> {ta['front_pass']}/19, 3/4 {tb['v34_pass']} -> {ta['v34_pass']}/19, rib mean "
     f"{tb['rib_mean']:.3f} -> {ta['rib_mean']:.3f}, 3/4 mean {tb['v34_mean']:.3f} -> {ta['v34_mean']:.3f}, outline max "
     f"{tb['sil_max']:.2f} -> {ta['sil_max']:.2f}  ",
     f"constraints: {cons or 'OK'} · fit {info} · {secs} s  ", f"regressions: {regs or 'none'}\n",
     "| Seg | front | sil_max | sil_bias | rib_mean | within1 | v34_mean | 3/4 |", "|---|---|---|---|---|---|---|---|"]
for s in segs:
    b, a = s['before'], s['after']
    L.append(f"| {s['id']} | {pf(b['pass_front'])}->{pf(a['pass_front'])} | " +
             " | ".join(f"{f(b[k], k)} -> {f(a[k], k)}" for k in K) + f" | {pf(b['pass_v34'])}->{pf(a['pass_v34'])} |")
L += ["\n## Parameters changed (old -> new)\n"] + [f"- {q['name']}: {q['old']:.4f} -> {q['new']:.4f}" for q in params]
L += [f"- local bumps: {cand['local_bumps']['values']}",
      f"- camera: {np.round(CAM_E0, 5).tolist()} -> {np.round(after['camera'], 5).tolist()}",
      "\nExcluded checkpoints: the kernel's standard set (tracer spread > 1 mm, manual cut x0 40.6 above z 68); "
      "3/4 rows 44-586 (ROW_CUT 590).",
      f"\nCommand: `{cmd}`"]
open(os.path.join(OUT, 'report.md'), 'w', encoding='utf-8').write("\n".join(L))
print("\n".join(L).encode('ascii', 'replace').decode())
print('->', OUT)
