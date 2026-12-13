"""M15 check: line metrics of the model module (design = field applied at every height; AS BUILT = only at the Fusion
section heights + spline along z), front/3/4 outline vs targets, compared with M14."""
import os, sys, json, warnings, importlib.util, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, rounded as RD, study as S, score as SC, geometry as G, targets as T
from scan_rounded import SH, ST, cam, views
spec = importlib.util.spec_from_file_location('m15', os.path.join(L.ROOT, 'models', 'M15_groove_field', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
f = M.field(); Z = np.arange(0.0, 190.0 + 1e-9, L.DZ)
PR = lambda gm: dict(g=f['g_ref'], hs=f['profile']['hs'], p=f['profile']['p'], creases=('shoulder',), contours=True, M=8, gmap=gm)


def lines_scores(kind):
    out = {}
    for v in ('front', 'v34'):
        V, D, th = views()[v]; ex = f['d34'] if v == 'v34' else 0.0
        T7, gm = (M.built_teeth if kind == 'built' else M.design_teeth)(SH, Z, ex)
        Rr = RD.render(SH, ST, v, cam, PR(gm), V=V, teeth=T7)
        out[v] = RD.metric(Rr, D, th)
        if v == 'front': out['front03'] = RD.metric(Rr, D, 0.3)
    return out


def outlines(kind):
    """front half-width error (mm) and 3/4 outline residual (mm) from the full rounded-profile surface points."""
    T7, gm = (M.built_teeth if kind == 'built' else M.design_teeth)(SH, Z)
    XY = M.surface_xy(T7, gm)                                     # (nz, R, nt, 2)
    hw = 0.5 * (XY[..., 0].max(axis=(1, 2)) - XY[..., 0].min(axis=(1, 2)))
    zz = np.arange(0.0, 190.01, 1.0); fr = float(np.abs(np.interp(zz, Z, hw) - T.half_width(zz)).mean())
    P3 = np.concatenate([XY, np.broadcast_to(Z[:, None, None, None], XY.shape[:-1] + (1,))], -1).reshape(-1, 3)
    try:
        v34 = float(np.abs(SC.v34_residual(P3, cam)[0]).mean())
    except Exception as e:
        v34 = float('nan')
    return fr, v34


if __name__ == '__main__':
    Q = G.points(SH, Z, ST, True); A = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1)
    XY = A[:, :, [0, 6, 5]]
    hw = 0.5 * (XY[..., 0].max(axis=(1, 2)) - XY[..., 0].min(axis=(1, 2))); zz = np.arange(0.0, 190.01, 1.0)
    P3 = np.concatenate([XY, np.broadcast_to(Z[:, None, None, None], XY.shape[:-1] + (1,))], -1).reshape(-1, 3)
    print(f"M14 outline (same method): front {np.abs(np.interp(zz, Z, hw) - T.half_width(zz)).mean():.3f} mm, 3/4 {np.abs(SC.v34_residual(P3, cam)[0]).mean():.3f} mm")
    res = {}
    for kind in ('design', 'built'):
        m = lines_scores(kind); o = outlines(kind); res[kind] = dict(lines=m, outline=o)
        print(f"M15 {kind:6s}: front F1@0.5 {m['front']['f1']:.1f} (rec {m['front']['recall']:.1f} prec {m['front']['precision']:.1f}), "
              f"@0.3 {m['front03']['f1']:.1f}; 3/4 F1@0.6 {m['v34']['f1']:.1f};  outline front {o[0]:.3f} mm, 3/4 {o[1]:.3f} mm")
        print("   front recall per segment:", ' '.join('--' if s is None else f"{s:.0f}" for s in m['front']['seg']))
    json.dump({k: dict(front=v['lines']['front'], front03=v['lines']['front03'], v34=v['lines']['v34'], outline=v['outline']) for k, v in res.items()},
              open(os.path.join(HERE, 'm15_check.json'), 'w'), indent=1)
