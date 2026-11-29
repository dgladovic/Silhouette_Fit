"""Fit one waist hypothesis on the frozen M11 E0 and write a candidate folder.
usage: python work/candidates/20261129-2300_M11_S10_scripts/fit.py <tag> <start: zero|m12> <parts: v s [t]>
Before = M11 E0 as built, saved E0 3/4 camera fixed (no camera refit). Fit objective = study.fit on score.fit_residuals
(front only; the 3/4 view stays held out) + ext.penalty. Only the extension parameters are free."""
import os, sys, json, time, hashlib, datetime
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ext, study, score as SC, plots as PL
from scipy.optimize import least_squares

tag, start, parts = sys.argv[1], sys.argv[2], sys.argv[3:]
m = ext.Ext(parts)
SEGS = json.load(open(os.path.join(ext.ROOT, 'segments.json'))); TOL = SEGS['regression_tolerance']
KEYS = ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean', 'pass_front', 'pass_v34')


def seg(res):
    return {r['id']: {k: r[k] for k in KEYS} for r in res['seg']}


def tworib(res):
    rz, re, rx0 = res['rib']; mm = (rz >= 80) & (rz < 110)
    return {f'x0={x:+.1f}': float(np.abs(re[mm & (np.abs(rx0 - x) < 0.06)]).mean()) for x in (0.1, 20.0)}


def soft_cost(q):
    r = study._resid(m, q); z = (r / 1.5) ** 2
    return float(0.5 * 1.5 ** 2 * np.sum(2 * (np.sqrt(1 + z) - 1)))


def m12_start():
    """Project M12's fitted (height-constant) custom-spline base onto M11's (v, s) at z = 85, 100, 115."""
    md = os.path.join(ext.ROOT, 'models', 'M12_spline_fitted')
    m12, p12, _ = study.load_E0(md)
    sh12 = m12.shape(p12)
    out, info = [], {}
    for z in ext.KZ[1:4]:
        ref = np.asarray(sh12.rho(np.array([z])))[0]
        v0, s0 = m.base.vs_of_z(m.vk, m.sk, np.array([z]))

        def res(x):
            th, rr = m.base.section(x[0], x[1]); return m.base.rho_on_TH(th, rr)[0] - ref
        r = least_squares(res, [v0[0], s0[0]], bounds=([0.3, 1.0], [0.95, 35.0]), xtol=1e-12, ftol=1e-12)
        out.append((r.x[0] - v0[0], r.x[1] - s0[0]))
        info[f'{z:.0f}'] = dict(v_M11=float(v0[0]), s_M11=float(s0[0]), v_proj=float(r.x[0]), s_proj=float(r.x[1]),
                                max_abs_drho=float(np.abs(r.fun).max()))
    q = []
    for p in parts:
        q += [d[0] for d in out] if p == 'v' else [d[1] for d in out] if p == 's' else [0.0] * 3
    return np.clip(np.array(q), m.LB + 1e-7, m.UB - 1e-7), info


t0 = time.time()
bu0 = SC.evaluate(m.sh0, m.SETTINGS, built=True, camera=m.cam)
ex0 = SC.evaluate(m.sh0, m.SETTINGS, built=False, camera=m.cam)
proj = None
if start == 'm12':
    s0, proj = m12_start()
    starts = [s0]
else:
    s0 = m.P0
    starts = [m.P0] + [np.random.default_rng(i).uniform(m.LB, m.UB) * 0.3 for i in range(3)]
st_res = SC.evaluate(m.shape(s0), m.SETTINGS, built=True, camera=m.cam)
runs, best = [], None
for s in starts:
    q, info = study.fit(m, s)
    runs.append(dict(start=list(map(float, s)), x=list(map(float, q)), cost=info['cost'], nfev=info['nfev'], cap_hit=info['cap_hit']))
    print('start', np.round(s, 3), '->', np.round(q, 4), 'cost', round(info['cost'], 3), info['cap_hit'], flush=True)
    if best is None or info['cost'] < best[1]['cost']:
        best = (q, info)
q, info = best
bu = SC.evaluate(m.shape(q), m.SETTINGS, built=True, camera=m.cam)
ex = SC.evaluate(m.shape(q), m.SETTINGS, built=False, camera=m.cam)
cons = m.constraints(q)
B, A, S0 = seg(bu0), seg(bu), seg(st_res)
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
Z = np.array([63.3, 75, 85, 90, 95, 100, 105, 110, 115, 126.7])
vb, sb = m.vs(m.P0 * 0, Z); va, sa = m.vs(q, Z)
twd = m.shape(q).twist(Z) - m.sh0.twist(Z)
ts = datetime.datetime.now().strftime('%Y%m%d-%H%M')
out = os.path.join(ext.ROOT, 'work', 'candidates', f'{ts}_M11_S10_{tag}'); os.makedirs(out, exist_ok=True)
cmd = f"python work/candidates/20261129-2300_M11_S10_scripts/fit.py {tag} {start} {' '.join(parts)}"
pj = os.path.join(ext.MDIR, 'E0_fit', 'params.json'); rj = os.path.join(ext.ROOT, 'targets', 'front', 'ribs.json')
accept = (not regress) and (not cons) and A['S10']['pass_front']
cand = dict(segments=['S10'], hypothesis=tag, model='M11', kernel=study.KERNEL_VERSION,
            base_params='models/M11_rhino_nurbs/E0_fit/params.json', base_params_sha1=hashlib.sha1(open(pj, 'rb').read()).hexdigest(),
            targets_ribs_sha1=hashlib.sha1(open(rj, 'rb').read()).hexdigest(),
            base=dict(names=list(m.base.NAMES), values=list(map(float, m.pb)), settings=m.SETTINGS),
            extension=dict(doc=ext.__doc__, base_knots_z=ext.KZ, twist_knots_z=ext.TZ, names=m.NAMES, values=list(map(float, q)),
                           start=start, start_values=list(map(float, s0)), m12_projection=proj),
            params_changed=m.NAMES, frozen='all 24 M11 E0 params incl. orient_deg',
            curves_after=dict(z=Z, v_before=vb, v_after=va, s_before=sb, s_after=sa, twist_delta_deg=twd),
            fit=dict(cost_start=soft_cost(s0), cost_M11=soft_cost(m.P0), cost_after=info['cost'], runs=runs, seconds=round(time.time() - t0, 1)),
            constraints=cons, regressions=regress, acceptable=accept,
            two_ribs_S09_S11_abs_mean=dict(before=tworib(bu0), start=tworib(st_res), after=tworib(bu)),
            metrics_before=B, metrics_start=S0, metrics_after=A, totals_before=bu0['tot'], totals_start=st_res['tot'], totals_after=bu['tot'],
            exact_totals_before=ex0['tot'], exact_totals_after=ex['tot'],
            camera='saved M11 E0 camera, fixed (models/M11_rhino_nurbs/E0_fit/params.json)', command=cmd)
json.dump(study.jsonable(cand), open(os.path.join(out, 'candidate.json'), 'w'), indent=1)
PL.overlay_front(m.shape(q), m.SETTINGS, os.path.join(out, 'overlay_front.png'), True, f"{m.ID} {tag} as built")


def fmt(v, k):
    return '—' if v is None else (f"{v:.0f}" if k == 'within1' else f"{v:+.2f}" if k == 'sil_bias' else f"{v:.2f}")


tr = cand['two_ribs_S09_S11_abs_mean']
L = [f"# M11 S10 — {tag}\n", f"Start: {start}. Free: " + ', '.join(f'{n} = {v:+.4f}' for n, v in zip(m.NAMES, q)) +
     " (all 24 M11 E0 params frozen)  ",
     f"Cost M11 {soft_cost(m.P0):.3f} · start {soft_cost(s0):.3f} → after {info['cost']:.3f} · nfev {info['nfev']} · cap hit {info['cap_hit']}  ",
     f"Constraints {cons or 'OK'} · regressions {regress or 'none'} · S10 front {'PASS' if A['S10']['pass_front'] else 'FAIL'} · acceptable {accept}  ",
     "Two waist ribs, mean |err| S09–S11 (mm): " + ', '.join(f"{k} {tr['before'][k]:.2f} → {tr['after'][k]:.2f}" for k in tr['before']) + "  ",
     (f"M12 projection: {json.dumps(proj)}  " if proj else ""),
     "v / s / twist change (z: dv, ds deg, dtw deg): " + ', '.join(f"{z:.0f}: {a-b:+.4f}, {c-d:+.2f}, {t:+.2f}" for z, a, b, c, d, t in zip(Z, va, vb, sa, sb, twd)) + "  ",
     f"Command: `{cmd}`\n", "## As built (saved M11 E0 3/4 camera, fixed), before (M11 E0) → after\n",
     "| Seg | front | sil_max | sil_bias | rib_mean | within1 % | v34_mean | 3/4 |", "|---|---|---|---|---|---|---|---|"]
for sid in B:
    b, a = B[sid], A[sid]
    L.append(f"| {sid} | {'P' if b['pass_front'] else 'F'}→{'P' if a['pass_front'] else 'F'} | " +
             " | ".join(f"{fmt(b[k], k)}→{fmt(a[k], k)}" for k in ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean')) +
             f" | {'P' if b['pass_v34'] else 'F'}→{'P' if a['pass_v34'] else 'F'} |")
tb, ta = bu0['tot'], bu['tot']
L.append(f"\nTotals: front {tb['front_pass']}→{ta['front_pass']}/19, 3/4 {tb['v34_pass']}→{ta['v34_pass']}/19, "
         f"ribs {tb['rib_mean']:.3f}→{ta['rib_mean']:.3f} mm, within1 {tb['within1']:.1f}→{ta['within1']:.1f} %, 3/4 mean {tb['v34_mean']:.3f}→{ta['v34_mean']:.3f}, outline max {tb['sil_max']:.2f}→{ta['sil_max']:.2f}")
L.append(f"Exact curves: front {ex0['tot']['front_pass']}→{ex['tot']['front_pass']}/19, 3/4 {ex0['tot']['v34_pass']}→{ex['tot']['v34_pass']}/19")
open(os.path.join(out, 'report.md'), 'w', encoding='utf-8').write("\n".join(L) + "\n")
sys.stdout.reconfigure(encoding='utf-8'); print("\n".join(L)); print(out)
