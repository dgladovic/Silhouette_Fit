"""M03 / M11 / M12 three-way comparison: totals, cost, pass strips, the two drawn waist ribs x0 = +0.1 / +20.0
(mean |error| in S09-S11, z 80-110 mm, as built, each model with its own saved E0 camera; the same measure as
models/M11_rhino_nurbs/compare_M03.py), per-segment table, and the fitted vs the user's r_mults.
Writes compare_M03_M11.json / compare_M03_M11.md."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '_common'))
import study as S, score as SC, bases as B

DIRS = dict(M03=os.path.join(HERE, '..', 'M03_spline_bez2d'), M11=os.path.join(HERE, '..', 'M11_rhino_nurbs'), M12=HERE)


def two_ribs(res):
    rz, re, rx0 = res['rib']; m = (rz >= 80) & (rz < 110)
    return {f'{x:+.1f}': float(np.abs(re[m & (np.abs(rx0 - x) < 0.06)]).mean()) for x in (0.1, 20.0)}


def strip(seg, k):
    return ''.join('█' if r[k] else '·' for r in seg)


def cost(model, p):
    r = S._resid(model, p)
    z = r ** 2 / 1.5 ** 2                                 # soft_l1, f_scale 1.5 (study.fit)
    return float(0.5 * 1.5 ** 2 * np.sum(2 * (np.sqrt(1 + z) - 1)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out, L = {}, ["# M03 / M11 / M12 — as built, saved E0 cameras, today's targets (trace cut 2026-11-29)\n"]
    for name, md in DIRS.items():
        model, p, cam = S.load_E0(md)
        res = SC.evaluate(model.shape(p), model.SETTINGS, built=True, camera=cam)
        out[name] = dict(tot=res['tot'], seg=res['seg'], two_ribs=two_ribs(res), cost=cost(model, p), n=len(p))
        if name == 'M12':
            rm = [1.0] + list(p[15:24]); out[name]['r_mults'] = rm
    L.append("| | front | 3/4 | ribs mean | outline max | 3/4 mean | cost | params | rib x0 +0.1 S09–S11 | rib x0 +20.0 S09–S11 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for k, v in out.items():
        t = v['tot']
        L.append(f"| {k} | {t['front_pass']}/19 | {t['v34_pass']}/19 | {t['rib_mean']:.3f} | {t['sil_max']:.2f} | {t['v34_mean']:.3f} | "
                 f"{v['cost']:.1f} | {v['n']} | {v['two_ribs']['+0.1']:.2f} | {v['two_ribs']['+20.0']:.2f} |")
    L.append("\nPass strips (S01 … S19):\n```")
    for k, v in out.items():
        L.append(f"{k}  front {strip(v['seg'], 'pass_front')}   3/4 {strip(v['seg'], 'pass_v34')}")
    L.append("```\n\n| Seg | rib M03 | rib M11 | rib M12 | ≤1 mm M03/M11/M12 | sil_max M03/M11/M12 | 3/4 M03/M11/M12 | front | 3/4 |")
    L.append("|---|" + "---|" * 8)
    f = lambda x, p='{:.2f}': '—' if x is None else p.format(x)
    pf = lambda r, k: 'P' if r[k] else 'F'
    for a, b, c in zip(out['M03']['seg'], out['M11']['seg'], out['M12']['seg']):
        L.append(f"| {a['id']} | {f(a['rib_mean'])} | {f(b['rib_mean'])} | {f(c['rib_mean'])} | "
                 f"{f(a['within1'], '{:.0f}')}/{f(b['within1'], '{:.0f}')}/{f(c['within1'], '{:.0f}')} | "
                 f"{f(a['sil_max'])}/{f(b['sil_max'])}/{f(c['sil_max'])} | {f(a['v34_mean'])}/{f(b['v34_mean'])}/{f(c['v34_mean'])} | "
                 f"{pf(a, 'pass_front')}{pf(b, 'pass_front')}{pf(c, 'pass_front')} | {pf(a, 'pass_v34')}{pf(b, 'pass_v34')}{pf(c, 'pass_v34')} |")
    rm = out['M12']['r_mults']; ang = np.cumsum(B.PHI_INC)
    L.append("\n## Fitted vs the user's r_mults\n\n| angle (deg) | user | fitted | Δ |\n|---|---|---|---|")
    for a, u, v in zip(ang, B.R_MULTS, rm):
        L.append(f"| {a:.2f} | {u:.4f} | {v:.4f} | {v - u:+.4f} |")
    r_u, r_f = B.custom_spline()[0], B.custom_spline(tuple(rm), B.PHI_INC)[0]
    # M11 base (as fitted, at z = 0 / 95 / 190) on the same theta grid
    m11, p11, _ = S.load_E0(DIRS['M11'])
    rho11 = m11.shape(p11).rho(np.array([0.0, 95.0, 190.0]))
    L.append("\n## ρ(θ) of the bases (custom spline user / M12 fitted / M11 at z = 0, 95, 190)\n\n| θ (deg) | user | M12 | M11 z0 | M11 z95 | M11 z190 |\n|---|---|---|---|---|---|")
    for th in (0, 5, 10, 15, 20, 25, 28.5, 32, 36, 40, 45):
        i = int(round(th / 90 * (B.NTH - 1)))
        L.append(f"| {th} | {r_u[i]:.4f} | {r_f[i]:.4f} | {rho11[0, i]:.4f} | {rho11[1, i]:.4f} | {rho11[2, i]:.4f} |")
    d = r_f - rho11[1]
    L.append(f"\nM12 − M11(z 95) over 0–90°: max |Δρ| {np.abs(d).max():.4f}, rms {np.sqrt(np.mean(d ** 2)):.4f}; "
             f"M12 − user: max |Δρ| {np.abs(r_f - r_u).max():.4f} at {np.degrees(B.TH[np.abs(r_f - r_u).argmax()]):.1f}°; max ρ M12 {r_f.max():.5f}")
    json.dump(S.jsonable(out), open(os.path.join(HERE, 'compare_M03_M11.json'), 'w'), indent=1)
    open(os.path.join(HERE, 'compare_M03_M11.md'), 'w', encoding='utf-8').write("\n".join(L) + "\n")
    print("\n".join(L))
