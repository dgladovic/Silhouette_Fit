"""Local repair of the M15 3/4 S14 drop: coordinate search on the layout (F) and groove-width (GW) knots that cover the
3/4-centre patch (ribs u 34-42, z 130/140), as built. Accept a move only if front F1 + 0.3 x 3/4 F1 improves AND the front
does not lose (total F1 >= -0.05, S12-S16 each >= -0.5). Writes s14_local.json (the modified field)."""
import os, sys, json, time, warnings, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
KN = [tuple(map(int, k.split(','))) for k in os.environ['S14_KN'].split(';')] if os.environ.get('S14_KN') else [(i, j) for j in (13, 14) for i in (17, 18, 19, 20, 21)]
START = os.environ.get('S14_START'); OUT = os.environ.get('S14_OUT', 's14_local.json')
STEPS = {'F': (-0.25, -0.125, -0.0625, 0.0625, 0.125, 0.25), 'GW': (-0.08, -0.04, 0.04, 0.08)}
_W = {}


def ev(mods):
    if not _W:
        import s14_34 as B
        if START:
            st = json.load(open(os.path.join(HERE, START))); B.f['F'][:] = np.array(st['F']); B.f['GW'][:] = np.array(st['GW'])
        _W['B'] = B; _W['F0'] = B.f['F'].copy(); _W['G0'] = B.f['GW'].copy()
    B = _W['B']; B.f['F'][:] = _W['F0']; B.f['GW'][:] = _W['G0']
    for key, i, j, v in mods: B.f[key][i, j] = v
    import rounded as RD
    out = {}
    for view in ('front', 'v34'):
        V, D, th = B.views()[view]; ex = B.f['d34'] if view == 'v34' else 0.0
        T7, gm = B.M.built_teeth(B.SH, B.Z, ex)
        m = RD.metric(RD.render(B.SH, B.ST, view, B.cam, B.PR(gm), V=V, teeth=T7), D, th)
        out[view] = (m['f1'], m['seg'])
    return out


def J(o): return o['front'][0] + 0.3 * o['v34'][0]


def ok(o, b):
    return o['front'][0] >= b['front'][0] - 0.05 and all(o['front'][1][s] >= b['front'][1][s] - 0.5 for s in range(11, 16))


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); f0 = json.load(open(os.path.join(HERE, START) if START else os.path.join(HERE, '..', '..', '..', 'models', 'M15_groove_field', 'E0_fit', 'field.json')))
    cur = {('F', i, j): f0['F'][i][j] for i, j in KN}; cur.update({('GW', i, j): f0['GW'][i][j] for i, j in KN})
    mods = lambda c: [(k[0], k[1], k[2], v) for k, v in c.items()]
    with ProcessPoolExecutor(4) as ex:
        ref = ev([]); best = ref
        print(f"start front {ref['front'][0]:.2f}  3/4 {ref['v34'][0]:.2f}  3/4 S14 {ref['v34'][1][13]:.0f}", flush=True)
        for it in range(int(os.environ.get('S14_IT', 2))):
            moved = 0
            for key in ('F', 'GW'):
                for i, j in KN:
                    cands = []
                    for s in STEPS[key]:
                        c = dict(cur); c[(key, i, j)] = cur[(key, i, j)] + s; cands.append(c)
                    for c, o in zip(cands, ex.map(ev, [mods(c) for c in cands])):
                        if ok(o, ref) and J(o) > J(best) + 0.02:
                            best, bc = o, c
                    if best is not ref and 'bc' in dir() and bc is not None:
                        cur = bc; ref = best; moved += 1; bc = None
                        print(f"  it{it} {key}[{i},{j}] -> {cur[(key, i, j)]:+.3f}: front {best['front'][0]:.2f}  3/4 {best['v34'][0]:.2f}  "
                              f"3/4 S14 {best['v34'][1][13]:.0f}  ({time.time()-t0:.0f} s)", flush=True)
            if not moved: break
    print("front seg:", ' '.join(f"{s:.0f}" for s in ref['front'][1]))
    print("3/4  seg:", ' '.join(f"{s:.0f}" for s in ref['v34'][1]))
    F = np.array(f0['F']); GW = np.array(f0['GW'])
    for (key, i, j), v in cur.items(): (F if key == 'F' else GW)[i, j] = v
    json.dump(dict(F=F.tolist(), GW=GW.tolist(), front=ref['front'], v34=ref['v34']), open(os.path.join(HERE, OUT), 'w'))
    print(f"done in {time.time()-t0:.0f} s")
