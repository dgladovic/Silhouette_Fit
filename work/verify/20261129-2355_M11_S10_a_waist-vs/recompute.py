"""Independent recomputation for candidate 20261129-2343_M11_S10_a_waist-vs (fit-verifier). Builds the extended shape
with its own Catmull-Rom bump (not ext.py), evaluates with the kernel v4 scorer, saved M11 E0 camera fixed."""
import os, sys, json, hashlib
import numpy as np
ROOT = r'c:\Users\Dimi\Desktop\Lamp_scripts\Silhouette_Fit'
OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study, score as SC, curves as C, plots as PL
CAND = os.path.join(ROOT, 'work', 'candidates', '20261129-2343_M11_S10_a_waist-vs', 'candidate.json')
MD = os.path.join(ROOT, 'models', 'M11_rhino_nurbs')
cd = json.load(open(CAND))
pj = os.path.join(MD, 'E0_fit', 'params.json')
sha = hashlib.sha1(open(pj, 'rb').read()).hexdigest()
print('stale check', sha, cd['base_params_sha1'], sha == cd['base_params_sha1'], 'kernel', study.KERNEL_VERSION)
M, pb, cam = study.load_E0(MD)
assert np.array_equal(pb, np.array(cd['base']['values'])), 'base values differ'
dv, ds = np.array(cd['extension']['values'][:3]), np.array(cd['extension']['values'][3:])
a, b = 190 / 3, 2 * 190 / 3
KN = np.array([a, 85.0, 100.0, 115.0, b])


def cr(z, d):
    """own Catmull-Rom (uniform local param per interval) through (a,0),(85,d0),(100,d1),(115,d2),(b,0), mirrored pads"""
    z = np.atleast_1d(np.asarray(z, float)); out = np.zeros_like(z)
    P = [d[0], 0.0, d[0], d[1], d[2], 0.0, d[2]]
    for i in range(4):
        m = (z > KN[i]) & (z <= KN[i + 1])
        t = (z[m] - KN[i]) / (KN[i + 1] - KN[i])
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out[m] = 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
    out[z >= b] = 0.0
    return out


prof, (k1, k2, mx), vk, sk = M.unpack(pb[:23]); orient = float(pb[23])
bz = C.BezierRZ(prof)


def vs(z, ext=True):
    v, s = M.vs_of_z(vk, sk, z)
    return (v + cr(z, dv), s + cr(z, ds)) if ext else (v, s)


def make_shape(ext):
    cache = {}

    def sec(z):
        z = np.atleast_1d(np.asarray(z, float)); k = (z.shape, z.tobytes())
        if k not in cache:
            cache.clear(); v, s = vs(z, ext); th, rr = M.section(v, s); cache[k] = (th, M.rho_on_TH(th, rr))
        return cache[k]
    return study.Shape(r0=bz.r, twist=lambda z: C.cubic_twist(bz.t(z), k1, k2, mx) + orient,
                       rho=lambda z: sec(z)[1], zt=bz.z_of_t, uth=lambda z: sec(z)[0])


zz = np.linspace(0, 190, 1901)
sh_m = M.shape(pb)
shB, shA = make_shape(False), make_shape(True)
print('base rho diff vs model.shape', float(np.abs(shB.rho(zz[::10]) - sh_m.rho(zz[::10])).max()),
      'twist diff', float(np.abs(shB.twist(zz) - sh_m.twist(zz)).max()))
sys.path.insert(0, os.path.join(ROOT, 'work', 'candidates', '20261129-2300_M11_S10_scripts'))
import ext as EXT
print('bump diff vs ext.py v', float(np.abs(cr(zz, dv) - EXT.bump(EXT.KZ, dv, zz)).max()),
      's', float(np.abs(cr(zz, ds) - EXT.bump(EXT.KZ, ds, zz)).max()))
for zk in (a, 85, 100, 115, b):
    h = 1e-4
    for nm, d in (('dv', dv), ('ds', ds)):
        sl, sr = (cr(zk, d) - cr(zk - h, d)) / h, (cr(zk + h, d) - cr(zk, d)) / h
        print(f'  slope {nm} @ {zk:.2f}: left {sl[0]:+.6f} right {sr[0]:+.6f}')

cons = []
v, s = vs(zz); th, rr = M.section(v, s)
cons.append(('theta(u) strictly increasing', float(np.diff(th, axis=1).min()), bool(np.diff(th, axis=1).min() > 0)))
cons.append(('tip outermost: max rho', float(rr.max()), bool(rr.max() <= 1 + 1e-9)))
cons.append(('valley order 0<s<45', [float(s.min()), float(s.max())], bool(s.min() > 0 and s.max() < 45)))
uth = shA.uth(zz)
cons.append(('uth(z) min step along u', float(np.diff(uth, axis=1).min()), bool(np.diff(uth, axis=1).min() > 0)))
zt = bz.z_of_t(np.linspace(0, 1, 2000))
cons.append(('Bezier z(t) strictly increasing, 2000 samples', float(np.diff(zt).min()), bool(np.diff(zt).min() > 0)))
cons.append(('bz.monotone()', None, bool(bz.monotone())))
cons.append(('profile ends z', [float(prof[0][1]), float(prof[-1][1])], bool(prof[0][1] == 0 and prof[-1][1] == 190)))
r0 = bz.r(zz); cons.append(('r0 min (mm)', float(r0.min()), bool(r0.min() > 10)))
tw = shA.twist(zz); cons.append(('twist non-decreasing', float(np.diff(tw).min()), bool(np.diff(tw).min() >= 0)))
cons.append(('model.constraints(base)', M.constraints(pb), not M.constraints(pb)))
for c in cons:
    print('constraint', c)

KEYS = ('sil_max', 'sil_bias', 'rib_mean', 'within1', 'v34_mean', 'pass_front', 'pass_v34', 'n_rib', 'rib_max', 'n_v34')
R = {}
for tag, sh in (('before', shB), ('after', shA)):
    for built in (True, False):
        R[(tag, built)] = SC.evaluate(sh, M.SETTINGS, built=built, camera=cam)


def seg(r):
    return {x['id']: {k: x[k] for k in KEYS} for x in r['seg']}


B, A = seg(R[('before', True)]), seg(R[('after', True)])
EB, EA = seg(R[('before', False)]), seg(R[('after', False)])
TOL = json.load(open(os.path.join(ROOT, 'segments.json')))['regression_tolerance']


def regress(B, A):
    out = []
    for sid in B:
        b, x = B[sid], A[sid]
        for k, t in (('sil_max', TOL['sil_max_mm']), ('rib_mean', TOL['rib_mean_mm']), ('v34_mean', TOL['v34_mean_mm'])):
            if b[k] is not None and x[k] is not None and x[k] - b[k] > t:
                out.append(f'{sid} {k} {b[k]:.3f}->{x[k]:.3f}')
        if b['within1'] is not None and b['within1'] - x['within1'] > TOL['rib_within_1mm_pct']:
            out.append(f"{sid} within1 {b['within1']:.1f}->{x['within1']:.1f}")
        if b['pass_front'] and not x['pass_front']:
            out.append(f'{sid} front pass lost')
        if b['pass_v34'] and not x['pass_v34']:
            out.append(f'{sid} 3/4 pass lost')
    return out


reg_b, reg_e = regress(B, A), regress(EB, EA)
print('regressions built', reg_b, 'exact', reg_e)

mis = []
for nm, mine, cl in (('before', B, cd['metrics_before']), ('after', A, cd['metrics_after'])):
    for sid in mine:
        for k in ('sil_max', 'sil_bias', 'rib_mean', 'v34_mean'):
            if mine[sid][k] is not None and abs(mine[sid][k] - cl[sid][k]) > 0.02:
                mis.append(f'{nm} {sid} {k} mine {mine[sid][k]:.3f} claim {cl[sid][k]:.3f}')
        if mine[sid]['within1'] is not None and abs(mine[sid]['within1'] - cl[sid]['within1']) > 1:
            mis.append(f"{nm} {sid} within1 mine {mine[sid]['within1']} claim {cl[sid]['within1']}")
        for k in ('pass_front', 'pass_v34'):
            if mine[sid][k] != cl[sid][k]:
                mis.append(f'{nm} {sid} {k}')
for nm, mine, cl in (('tot built before', R[('before', True)]['tot'], cd['totals_before']),
                     ('tot built after', R[('after', True)]['tot'], cd['totals_after']),
                     ('tot exact before', R[('before', False)]['tot'], cd['exact_totals_before']),
                     ('tot exact after', R[('after', False)]['tot'], cd['exact_totals_after'])):
    for k in cl:
        tol = 0 if k in ('front_pass', 'v34_pass', 'n_rib') else 1 if k == 'within1' else 0.02
        if abs(mine[k] - cl[k]) > tol:
            mis.append(f'{nm} {k} mine {mine[k]} claim {cl[k]}')
print('claim mismatches', mis)

margin = {}
for tag in ('before', 'after'):
    for built in (True, False):
        rz, re, rx0 = R[(tag, built)]['rib']; k = (rz >= 90) & (rz < 100); e = np.abs(re[k])
        near = sorted([(round(float(x), 4), float(x0), float(z)) for x, x0, z in zip(e, rx0[k], rz[k]) if abs(x - 1) <= 0.05])
        margin[f'{tag}_{"built" if built else "exact"}'] = dict(
            n=int(k.sum()), n_le1=int((e <= 1).sum()), within1=float((e <= 1).mean() * 100),
            need_le1_for_80=int(np.ceil(0.8 * k.sum())), near_limit=near,
            worst=sorted([(round(float(x), 3), float(x0), float(z)) for x, x0, z in zip(e, rx0[k], rz[k])])[-10:])
for k, v in margin.items():
    print('S10', k, v)
for tag in ('before', 'after'):
    rz, re, rx0 = R[(tag, True)]['rib']; d = (np.abs(rx0 - 20.0) < 0.06) & (rz >= 80) & (rz <= 110)
    print(f'x0+20 z80-110 {tag} built', [(float(z), round(float(e), 4)) for z, e in zip(rz[d], re[d])])
rs_all = SC.rib_set('score', False); rs_ex = SC.rib_set('score', True)
excl = {}
for sid, z0, z1 in SC.SEG_EDGES:
    tot = sum(int(((zc >= z0) & (zc < z1)).sum()) for _, _, zc, _, _ in rs_all)
    dropped = sum(int(((zc >= z0) & (zc < z1) & ~ok).sum()) for _, _, zc, _, ok in rs_ex)
    excl[sid] = dict(total=tot, spread_excluded=dropped, scored_before=B[sid]['n_rib'], scored_after=A[sid]['n_rib'])
print('exclusions', excl)
# which S10 checkpoints are excluded, and what the model error would be there
rz, re, rx0 = SC.evaluate(shA, M.SETTINGS, built=True, camera=cam, exclude=False)['rib']
k = (rz >= 90) & (rz < 100)
print('S10 no-exclusion after: n', int(k.sum()), 'within1', float((np.abs(re[k]) <= 1).mean() * 100), 'mean', float(np.abs(re[k]).mean()))
rz, re, rx0 = SC.evaluate(shB, M.SETTINGS, built=True, camera=cam, exclude=False)['rib']
k = (rz >= 90) & (rz < 100)
print('S10 no-exclusion before: n', int(k.sum()), 'within1', float((np.abs(re[k]) <= 1).mean() * 100), 'mean', float(np.abs(re[k]).mean()))

Zc = np.array([60, 63.33, 66, 75, 85, 90, 95, 100, 105, 110, 115, 124, 126.67, 130])
vb, sb = vs(Zc, False); va, sa = vs(Zc, True)
print('dv', np.round(va - vb, 5)); print('ds', np.round(sa - sb, 4))

json.dump(study.jsonable(dict(sha=sha, constraints=cons, before=B, after=A, exact_before=EB, exact_after=EA,
                              tot=dict(built_before=R[('before', True)]['tot'], built_after=R[('after', True)]['tot'],
                                       exact_before=R[('before', False)]['tot'], exact_after=R[('after', False)]['tot']),
                              regressions_built=reg_b, regressions_exact=reg_e, claim_mismatches=mis, s10_margin=margin,
                              exclusions=excl)), open(os.path.join(OUT, 'recomputed.json'), 'w'), indent=1)
PL.overlay_front(shA, M.SETTINGS, os.path.join(OUT, 'overlay_front_after.png'), True, 'verify M11+vs a_waist-vs as built')
PL.overlay_front(shB, M.SETTINGS, os.path.join(OUT, 'overlay_front_before.png'), True, 'verify M11 E0 as built')
PL.overlay_v34(shA, M.SETTINGS, cam, os.path.join(OUT, 'overlay_v34_after.png'), True, 'verify M11+vs a_waist-vs 3/4')


def f(v, n=2):
    return '-' if v is None else f'{v:.{n}f}'


for sid in B:
    b, x = B[sid], A[sid]
    print(f"| {sid} | {'P' if b['pass_front'] else 'F'}->{'P' if x['pass_front'] else 'F'} | {f(b['rib_mean'])}->{f(x['rib_mean'])} | "
          f"{f(b['within1'], 1)}->{f(x['within1'], 1)} | {f(b['v34_mean'])}->{f(x['v34_mean'])} | "
          f"{'P' if b['pass_v34'] else 'F'}->{'P' if x['pass_v34'] else 'F'} | sil {f(b['sil_max'])}->{f(x['sil_max'])} "
          f"bias {b['sil_bias']:+.2f}->{x['sil_bias']:+.2f} | exact {'P' if EB[sid]['pass_front'] else 'F'}->{'P' if EA[sid]['pass_front'] else 'F'}"
          f" / {'P' if EB[sid]['pass_v34'] else 'F'}->{'P' if EA[sid]['pass_v34'] else 'F'} n_rib {x['n_rib']}")
