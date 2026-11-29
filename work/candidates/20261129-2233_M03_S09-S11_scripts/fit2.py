"""Step 2: fit one rib-spacing hypothesis on frozen M03 E0 and write a candidate folder.
usage: python work/candidates/20261129-2233_M03_S09-S11_scripts/fit2.py <tag> <placement> <parts...>
Before = M03 E0 as is (angle_half, targets with the x0 = 40.6 manual cut). Judged: as built, E0 3/4 camera fixed."""
import os, sys, json, time, hashlib, datetime
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ext2, study, score as SC, plots as PL

tag, placement, parts = sys.argv[1], sys.argv[2], sys.argv[3:]
m = ext2.Ext(parts, placement)
SEGS = json.load(open(os.path.join(ext2.ROOT, 'segments.json'))); TOL = SEGS['regression_tolerance']
KEYS = ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean', 'pass_front', 'pass_v34')


def soft_cost(q):
    r = study._resid(m, q); z = (r / 1.5) ** 2
    return float(0.5 * 1.5 ** 2 * np.sum(2 * (np.sqrt(1 + z) - 1)))


def seg(res):
    return {r['id']: {k: r[k] for k in KEYS} for r in res['seg']}


def tworib(res):
    rz, re, rx0 = res['rib']; mm = (rz >= 80) & (rz < 110)
    return {f'x0={x:+.1f}': float(np.abs(re[mm & (np.abs(rx0 - x) < 0.06)]).mean()) for x in (0.1, 20.0)}


t0 = time.time()
base_st = m.base.SETTINGS
bu0 = SC.evaluate(m.sh0, base_st, built=True, camera=m.cam)
ex0 = SC.evaluate(m.sh0, base_st, built=False, camera=m.cam)
z0 = SC.evaluate(m.shape(m.P0), m.SETTINGS, built=True, camera=m.cam)        # placement switch only, extras = 0
starts = [m.P0] + [np.clip(np.random.default_rng(i).uniform(m.LB, m.UB) * 0.3, m.LB, m.UB) for i in range(3)]
runs, best = [], None
for s in starts:
    q, info = study.fit(m, s)
    runs.append(dict(start=list(map(float, s)), x=list(map(float, q)), cost=info['cost'], nfev=info['nfev'], cap_hit=info['cap_hit']))
    print('start', np.round(s, 3), '->', np.round(q, 4), 'cost', round(info['cost'], 2), info['cap_hit'], flush=True)
    if best is None or info['cost'] < best[1]['cost']:
        best = (q, info)
q, info = best
bu = SC.evaluate(m.shape(q), m.SETTINGS, built=True, camera=m.cam)
ex = SC.evaluate(m.shape(q), m.SETTINGS, built=False, camera=m.cam)
cons = m.constraints(q)
B, A, Z0 = seg(bu0), seg(bu), seg(z0)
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
out = os.path.join(ext2.ROOT, 'work', 'candidates', f'{ts}_M03_S09-S11_{tag}'); os.makedirs(out, exist_ok=True)
cmd = f"python work/candidates/20261129-2233_M03_S09-S11_scripts/fit2.py {tag} {placement} {' '.join(parts)}"
pj = os.path.join(ext2.ROOT, 'models', 'M03_spline_bez2d', 'E0_fit', 'params.json')
rj = os.path.join(ext2.ROOT, 'targets', 'front', 'ribs.json')
cand = dict(segments=['S09', 'S10', 'S11'], hypothesis=tag, model='M03', kernel=study.KERNEL_VERSION,
            base_params='models/M03_spline_bez2d/E0_fit/params.json', base_params_sha1=hashlib.sha1(open(pj, 'rb').read()).hexdigest(),
            targets_ribs_sha1=hashlib.sha1(open(rj, 'rb').read()).hexdigest(),
            base=dict(names=list(m.base.NAMES), values=list(map(float, m.pb)), settings=base_st),
            settings_after=m.SETTINGS, settings_changed=({'placement': ['angle_half', placement]} if placement != base_st['placement'] else {}),
            extension=dict(doc=ext2.__doc__, knots_z=ext2.KN, free_knots_z=ext2.FREE_Z, outer_knots_value=0.0,
                           names=m.NAMES, values=list(map(float, q))),
            params_changed=m.NAMES, frozen='all 16 M03 E0 params incl. orient_deg',
            fit=dict(cost_placement_only=soft_cost(m.P0), cost_after=info['cost'], runs=runs, seconds=round(time.time() - t0, 1)),
            constraints=cons, regressions=regress, two_ribs_S09_S11_abs_mean=dict(before=tworib(bu0), placement_only=tworib(z0), after=tworib(bu)),
            metrics_before=B, metrics_placement_only=Z0, metrics_after=A,
            totals_before=bu0['tot'], totals_placement_only=z0['tot'], totals_after=bu['tot'],
            exact_totals_before=ex0['tot'], exact_totals_after=ex['tot'], camera='E0 camera fixed (params.json)', command=cmd)
json.dump(study.jsonable(cand), open(os.path.join(out, 'candidate.json'), 'w'), indent=1)
PL.overlay_front(m.shape(q), m.SETTINGS, os.path.join(out, 'overlay_front.png'), True, f"{m.ID} {tag} as built")


def fmt(v, k):
    return '—' if v is None else (f"{v:.0f}" if k == 'within1' else f"{v:+.2f}" if k == 'sil_bias' else f"{v:.2f}")


tr = cand['two_ribs_S09_S11_abs_mean']
L = [f"# M03 S09–S11 step 2 — {tag}\n", f"Placement: {base_st['placement']} → {placement}. Free: " +
     ', '.join(f'{n} = {v:+.4f}' for n, v in zip(m.NAMES, q)) + " (all 16 M03 params frozen)  ",
     f"Cost (placement switch only) {soft_cost(m.P0):.2f} → {info['cost']:.2f} · constraints {cons or 'OK'} · regressions {regress or 'none'}  ",
     f"Two ribs, mean |err| S09–S11 (mm): " + ', '.join(f"{k} {tr['before'][k]:.2f} → (placement only {tr['placement_only'][k]:.2f}) → {tr['after'][k]:.2f}" for k in tr['before']) + "  ",
     f"Command: `{cmd}`\n", "## As built (fixed E0 3/4 camera), before (M03 E0) → after\n",
     "| Seg | front | sil_max | sil_bias | rib_mean | within1 % | v34_mean | 3/4 |", "|---|---|---|---|---|---|---|---|"]
for sid in B:
    b, a = B[sid], A[sid]
    L.append(f"| {sid} | {'P' if b['pass_front'] else 'F'}→{'P' if a['pass_front'] else 'F'} | " +
             " | ".join(f"{fmt(b[k], k)}→{fmt(a[k], k)}" for k in ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean')) +
             f" | {'P' if b['pass_v34'] else 'F'}→{'P' if a['pass_v34'] else 'F'} |")
tb, t1, ta = bu0['tot'], z0['tot'], bu['tot']
L.append(f"\nTotals: front {tb['front_pass']}→{ta['front_pass']}/19 (placement only {t1['front_pass']}), 3/4 {tb['v34_pass']}→{ta['v34_pass']}/19 (placement only {t1['v34_pass']}), "
         f"ribs {tb['rib_mean']:.3f}→{ta['rib_mean']:.3f} mm, within1 {tb['within1']:.1f}→{ta['within1']:.1f} %, 3/4 mean {tb['v34_mean']:.3f}→{ta['v34_mean']:.3f}, outline max {tb['sil_max']:.2f}→{ta['sil_max']:.2f}")
L.append(f"Exact curves: front {ex0['tot']['front_pass']}→{ex['tot']['front_pass']}/19")
open(os.path.join(out, 'report.md'), 'w', encoding='utf-8').write("\n".join(L) + "\n")
sys.stdout.reconfigure(encoding='utf-8'); print("\n".join(L)); print(out)
