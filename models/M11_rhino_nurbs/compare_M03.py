"""M11 vs M03 (the active model): 19-segment table, pass strips, and the two drawn waist ribs x0 = +0.1 / +20.0
(mean |error| in S09-S11, z 80-110 mm, as built, each model with its own saved E0 camera) — the measure used in
work/candidates/20261129-* and work/probes/rib_check/. Writes compare_M03.json / compare_M03.md."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '_common'))
import study as S, score as SC

M03 = os.path.join(HERE, '..', 'M03_spline_bez2d')


def two_ribs(res):
    rz, re, rx0 = res['rib']; m = (rz >= 80) & (rz < 110)
    return {f'{x:+.1f}': float(np.abs(re[m & (np.abs(rx0 - x) < 0.06)]).mean()) for x in (0.1, 20.0)}


def run(md, settings=None):
    model, p, cam = S.load_E0(md)
    st = settings or model.SETTINGS
    res = SC.evaluate(model.shape(p), st, built=True, camera=cam)
    return model, res


def strip(seg, k):
    return ''.join('█' if r[k] else '·' for r in seg)


if __name__ == '__main__':
    out, L = {}, ["# M11 vs M03 — as built, saved E0 cameras\n"]
    for name, md in (('M03', M03), ('M11', HERE)):
        model, res = run(md)
        out[name] = dict(tot=res['tot'], seg=res['seg'], two_ribs=two_ribs(res))
    # M11 with angle_half instead of param (same params): what the u placement itself does
    model, res = run(HERE, dict(S.load_model(HERE).SETTINGS, placement='angle_half'))
    out['M11_angle_half'] = dict(tot=res['tot'], seg=res['seg'], two_ribs=two_ribs(res))
    L.append("| | front | 3/4 | ribs mean | outline max | 3/4 mean | rib x0 +0.1 S09–S11 | rib x0 +20.0 S09–S11 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for k, v in out.items():
        t = v['tot']
        L.append(f"| {k} | {t['front_pass']}/19 | {t['v34_pass']}/19 | {t['rib_mean']:.3f} | {t['sil_max']:.2f} | {t['v34_mean']:.3f} | "
                 f"{v['two_ribs']['+0.1']:.2f} | {v['two_ribs']['+20.0']:.2f} |")
    L.append("\nPass strips (S01 … S19):\n```")
    for k, v in out.items():
        L.append(f"{k:15s} front {strip(v['seg'], 'pass_front')}   3/4 {strip(v['seg'], 'pass_v34')}")
    L.append("```\n\n| Seg | M03 sil_max | M11 sil_max | M03 bias | M11 bias | M03 rib | M11 rib | M03 ≤1 mm | M11 ≤1 mm | M03 3/4 | M11 3/4 | front M03→M11 | 3/4 M03→M11 |")
    L.append("|---|" + "---|" * 12)
    f = lambda x, p='{:.2f}': '—' if x is None else p.format(x)
    for a, b in zip(out['M03']['seg'], out['M11']['seg']):
        L.append(f"| {a['id']} | {f(a['sil_max'])} | {f(b['sil_max'])} | {f(a['sil_bias'], '{:+.2f}')} | {f(b['sil_bias'], '{:+.2f}')} | "
                 f"{f(a['rib_mean'])} | {f(b['rib_mean'])} | {f(a['within1'], '{:.0f}')} | {f(b['within1'], '{:.0f}')} | "
                 f"{f(a['v34_mean'])} | {f(b['v34_mean'])} | {'P' if a['pass_front'] else 'F'}→{'P' if b['pass_front'] else 'F'} | "
                 f"{'P' if a['pass_v34'] else 'F'}→{'P' if b['pass_v34'] else 'F'} |")
    json.dump(S.jsonable(out), open(os.path.join(HERE, 'compare_M03.json'), 'w'), indent=1)
    open(os.path.join(HERE, 'compare_M03.md'), 'w', encoding='utf-8').write("\n".join(L) + "\n")
    print("\n".join(L))
