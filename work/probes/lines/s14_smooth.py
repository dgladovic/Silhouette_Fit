"""M15b: local repair of the 3/4 S14 / S19 regressions on the smooth fit (icp_field_sm_e.json), cubic field + smooth tooth,
as built. Coordinate search on F / GW knots of the two patches. Accept a move only if
  J = front F1 + 0.3 * 3/4 F1 + 0.05 * (3/4 S14 + 3/4 S19) improves,
  front F1 >= start - 0.1 and every front segment >= start - 0.5,
  smoothness stays: rib bend max <= 0.03, tooth width within 0.7 .. 1.32."""
import os, sys, json, time, warnings, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SRC = os.environ.get('SM_SRC', 'icp_field_sm_e.json'); OUT = os.environ.get('SM_OUT', 'icp_field_sm_e_rep.json')
KN = [(i, j) for j in (12, 13, 14, 15) for i in range(15, 24)] + [(i, j) for j in (17, 18, 19) for i in (13, 14, 15, 16, 20, 21, 22, 23, 39, 40, 41)]
STEPS = {'F': (-0.25, -0.125, 0.125, 0.25), 'GW': (-0.06, 0.06)}
_W = {}


def ev(FG):
    import smooth_scan as SS
    if not _W:
        S = SS.setup(); e = json.load(open(os.path.join(HERE, SRC))); S['B'].f['d34'] = e['d34']; S['B'].f['g_ref'] = e['g']; _W['ok'] = 1
    F, GW = FG; return SS.evaluate(np.array(F), np.array(GW), True)


def J(o): return o['front']['f1'] + 0.3 * o['v34']['f1'] + 0.05 * (o['v34']['seg'][13] + o['v34']['seg'][18])


def ok(o, b0):
    s = o['stats']
    return (o['front']['f1'] >= b0['front']['f1'] - 0.1 and all(o['front']['seg'][k] >= b0['front']['seg'][k] - 0.5 for k in range(19))
            and s['bend_max'] <= 0.03 and s['width_min'] >= 0.7 and s['width_max'] <= 1.32)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); e = json.load(open(os.path.join(HERE, SRC))); F, GW = np.array(e['F']), np.array(e['GW'])
    with ProcessPoolExecutor(4) as ex:
        b0 = best = ev((F, GW))
        print(f"start front {b0['front']['f1']:.2f} 3/4 {b0['v34']['f1']:.2f} S14 {b0['v34']['seg'][13]:.0f} S19 {b0['v34']['seg'][18]:.0f}", flush=True)
        for it in range(int(os.environ.get('SM_IT', 2))):
            moved = 0
            for key in ('F', 'GW'):
                for i, j in KN:
                    cands = []
                    for s in STEPS[key]:
                        Fc, Gc = F.copy(), GW.copy(); (Fc if key == 'F' else Gc)[i, j] += s
                        if key == 'GW': Gc = np.clip(Gc, 0.12, 0.55)
                        cands.append((Fc, Gc))
                    pick = None
                    for c, o in zip(cands, ex.map(ev, cands)):
                        if ok(o, b0) and J(o) > J(best) + 0.02: best, pick = o, c
                    if pick is not None:
                        F, GW = pick; moved += 1
                        print(f"  it{it} {key}[{i},{j}]: front {best['front']['f1']:.2f} 3/4 {best['v34']['f1']:.2f} S14 {best['v34']['seg'][13]:.0f} "
                              f"S19 {best['v34']['seg'][18]:.0f} bend {best['stats']['bend_max']:.3f}  ({time.time()-t0:.0f} s)", flush=True)
            if not moved: break
    e.update(F=F.tolist(), GW=GW.tolist(), front=best['front'], front03=best['front03'], v34=best['v34'], stats=best['stats'])
    json.dump(e, open(os.path.join(HERE, OUT), 'w'), indent=1)
    print("front seg:", ' '.join(f"{s:.0f}" for s in best['front']['seg'])); print("3/4  seg:", ' '.join(f"{s:.0f}" for s in best['v34']['seg']))
    print(f"done in {time.time()-t0:.0f} s")
