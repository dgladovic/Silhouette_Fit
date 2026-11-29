"""Fit one waist hypothesis on frozen M03 E0 and write a candidate folder.
usage: python work/candidates/20261123-2334_M03_S08-S11_scripts/fit_candidate.py <tag> <parts...>   e.g.  twist tw | crease c | combo tw c"""
import os, sys, json, time, hashlib, datetime
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ext, study, score as SC, plots as PL

tag, parts = sys.argv[1], sys.argv[2:]
m = ext.Ext(parts)
SEGS = json.load(open(os.path.join(ext.ROOT, 'segments.json')))
TOL = SEGS['regression_tolerance']
KEYS = ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean', 'pass_front', 'pass_v34')

t0 = time.time()
def soft_cost(q):            # same loss as study.fit: soft_l1, f_scale 1.5
    r = study._resid(m, q); z = (r / 1.5) ** 2
    return float(0.5 * 1.5 ** 2 * np.sum(2 * (np.sqrt(1 + z) - 1)))


def evals(q):
    # judged numbers: as built with the FIXED E0 camera (same as the E1-E6 sweeps); the 3/4 camera is a nuisance
    # parameter and refitting it moves v34 in segments whose shape did not change. Refit-camera totals kept as secondary.
    sh = m.shape(q)
    return (SC.evaluate(sh, m.SETTINGS, built=False, camera=m.cam), SC.evaluate(sh, m.SETTINGS, built=True, camera=m.cam),
            SC.evaluate(sh, m.SETTINGS, built=True, camera=m.cam, fit_cam=True))


ex0, bu0, rf0 = evals(m.P0)
c0 = soft_cost(m.P0)
starts = [m.P0]
rng = np.random.default_rng(0)
for _ in range(3):
    starts.append(np.clip(rng.uniform(m.LB, m.UB) * 0.4, m.LB, m.UB))
runs, best = [], None
FIXED = os.environ.get('FIXED')        # hand-set values (no fit), e.g. FIXED=0,0,-0.002
if FIXED:
    starts = []
    qf = np.array([float(v) for v in FIXED.split(',')])
    best = (qf, dict(cost=soft_cost(qf), nfev=0, cap_hit=[]))
for s in starts:
    q, info = study.fit(m, s)
    runs.append(dict(start=list(map(float, s)), x=list(map(float, q)), cost=info['cost'], nfev=info['nfev'], cap_hit=info['cap_hit']))
    print('start', np.round(s, 3), '->', np.round(q, 3), 'cost', round(info['cost'], 2), info['cap_hit'], flush=True)
    if best is None or info['cost'] < best[1]['cost']:
        best = (q, info)
q, info = best
ex, bu, rf = evals(q)
cons = m.constraints(q)


def seg(res):
    return {r['id']: {k: r[k] for k in KEYS} for r in res['seg']}


B, A = seg(bu0), seg(bu)
regress = []
for sid in B:
    b, a = B[sid], A[sid]
    for k, tol in (('sil_max', TOL['sil_max_mm']), ('rib_mean', TOL['rib_mean_mm']), ('v34_mean', TOL['v34_mean_mm'])):
        if a[k] is not None and b[k] is not None and a[k] - b[k] > tol:
            regress.append(f'{sid} {k} {b[k]:.2f}->{a[k]:.2f}')
    if b['within1'] is not None and b['within1'] - a['within1'] > TOL['rib_within_1mm_pct']:
        regress.append(f"{sid} within1 {b['within1']:.0f}->{a['within1']:.0f}")
    if b['pass_front'] and not a['pass_front']:
        regress.append(f'{sid} front pass lost')
    if b['pass_v34'] and not a['pass_v34']:
        regress.append(f'{sid} 3/4 pass lost')

ts = datetime.datetime.now().strftime('%Y%m%d-%H%M')
out = os.path.join(ext.ROOT, 'work', 'candidates', f'{ts}_M03_S08-S11_{tag}')
os.makedirs(out, exist_ok=True)
cmd = (f"FIXED={FIXED} " if FIXED else "") + f"python work/candidates/20261123-2334_M03_S08-S11_scripts/fit_candidate.py {tag} {' '.join(parts)}"
sha = hashlib.sha1(open(os.path.join(ext.ROOT, 'models', 'M03_spline_bez2d', 'E0_fit', 'params.json'), 'rb').read()).hexdigest()
cand = dict(segments=['S08', 'S09', 'S10', 'S11'], hypothesis=tag, model='M03', kernel=study.KERNEL_VERSION,
            base_params='models/M03_spline_bez2d/E0_fit/params.json', base_params_sha1=sha,
            base=dict(names=list(m.base.NAMES), values=list(map(float, m.pb)), settings=m.SETTINGS),
            extension=dict(doc=ext.__doc__, knots_z=ext.KN, free_knots_z=ext.FREE_Z, outer_knots_value=0.0,
                           curve='curves.catmull_keys(knots_z, [0, 0, v80, v95, v110, 0, 0], z)',
                           crease_formula='rho = rho_spline(theta) * (1 + c(z) * (cos(8 theta) - 1))' if 'c' in parts else None,
                           names=m.NAMES, values=list(map(float, q))),
            params_changed=m.NAMES, frozen='all 16 M03 E0 params incl. orient_deg',
            fit=dict(cost_before=float(c0), cost_after=info['cost'], runs=runs, seconds=round(time.time() - t0, 1)),
            constraints=cons, regressions=regress,
            metrics_before=B, metrics_after=A, totals_before=bu0['tot'], totals_after=bu['tot'],
            exact_totals_before=ex0['tot'], exact_totals_after=ex['tot'], exact_seg_before=seg(ex0), exact_seg_after=seg(ex),
            camera='E0 camera fixed (params.json)', refit_camera_totals_before=rf0['tot'], refit_camera_totals_after=rf['tot'], command=cmd)
json.dump(study.jsonable(cand), open(os.path.join(out, 'candidate.json'), 'w'), indent=1)
sh = m.shape(q)
PL.overlay_front(sh, m.SETTINGS, os.path.join(out, 'overlay_front.png'), True, f"{m.ID} {tag} as built")


def fmt(v, k):
    return '—' if v is None else (f"{v:.0f}" if k == 'within1' else f"{v:+.2f}" if k == 'sil_bias' else f"{v:.2f}")


L = [f"# M03 S08–S11 — {tag}\n", f"Free: {', '.join(f'{n} = {v:+.4f}' for n, v in zip(m.NAMES, q))} (all M03 params frozen)  ",
     f"Cost {c0:.2f} → {info['cost']:.2f} · constraints {cons or 'OK'} · regressions {regress or 'none'}  ",
     f"Command: `{cmd}`\n", "## As built, before → after\n",
     "| Seg | front | sil_max | sil_bias | rib_mean | within1 % | v34_mean | 3/4 |", "|---|---|---|---|---|---|---|---|"]
for sid in B:
    b, a = B[sid], A[sid]
    L.append(f"| {sid} | {'P' if b['pass_front'] else 'F'}→{'P' if a['pass_front'] else 'F'} | " +
             " | ".join(f"{fmt(b[k], k)}→{fmt(a[k], k)}" for k in ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean')) +
             f" | {'P' if b['pass_v34'] else 'F'}→{'P' if a['pass_v34'] else 'F'} |")
tb, ta = bu0['tot'], bu['tot']
L.append(f"\nTotals: front {tb['front_pass']}→{ta['front_pass']}/19, 3/4 {tb['v34_pass']}→{ta['v34_pass']}/19, ribs {tb['rib_mean']:.3f}→{ta['rib_mean']:.3f} mm, "
         f"within1 {tb['within1']:.1f}→{ta['within1']:.1f} %, 3/4 mean {tb['v34_mean']:.3f}→{ta['v34_mean']:.3f}, outline max {tb['sil_max']:.2f}→{ta['sil_max']:.2f}")
L.append(f"Refit 3/4 camera (secondary): 3/4 {rf0['tot']['v34_pass']}->{rf['tot']['v34_pass']}/19, mean {rf0['tot']['v34_mean']:.3f}->{rf['tot']['v34_mean']:.3f}")
L.append(f"Exact curves: front {ex0['tot']['front_pass']}→{ex['tot']['front_pass']}/19")
open(os.path.join(out, 'report.md'), 'w', encoding='utf-8').write("\n".join(L) + "\n")
print("\n".join(L)); print(out)
