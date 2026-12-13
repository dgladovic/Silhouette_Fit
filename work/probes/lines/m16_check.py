"""M16 check: the model module (design and AS BUILT = sections + spline along z) through the fit's renderer and line rules
(pen 1.1 + top ramp, facing 0.6): FIRST line count + match (front), then F1 front / 3/4, outline, smoothness; vs M14 and M15."""
import os, sys, json, importlib.util, warnings, numpy as np
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2', ICP_FACING='0.6').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD, line_count as LC, smoothfield as SF, lines as L, score as SC, targets as T
spec = importlib.util.spec_from_file_location('m16', os.path.join(L.ROOT, 'models', 'M16_smooth_groove', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); f = M.field()
KIND = sys.argv[1] if len(sys.argv) > 1 else 'built'
fn = M.built_teeth if KIND == 'built' else M.design_teeth
IF.teeth = lambda F, extra=0.0: fn(IF.SH, IF.Z, extra)[0]
IF.gmap = lambda GW: fn(IF.SH, IF.Z, 0.0)[1]
out = {}
Rf, mf = IF.run_view('front', None, f['g_ref'], 0.0, np.zeros(1)); _, m3 = IF.run_view('v34', None, f['g_ref'], f['d34'], np.zeros(1))
V, D, _ = IF.views()['front']; mt = LC.match(Rf, D, V); c = mf['count']
print(f"M16 {KIND}: COUNT ok {c['within1']:.0f} % diff {c['bias']:+.2f} | MATCH {mt['total']:.1f} % | front F1 {mf['f1']:.1f} @0.3 {RD.metric(Rf, D, 0.3)['f1']:.1f} | 3/4 F1 {m3['f1']:.1f}")
print("   count ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']))
print("   match %/seg:  " + ' '.join(f"{v:.0f}" for v in mt['seg']))
print("   front recall/seg: " + ' '.join('--' if v is None else f"{v:.0f}" for v in mf['seg']))
print("   3/4 recall/seg:   " + ' '.join('--' if v is None else f"{v:.0f}" for v in m3['seg']))
Z1 = np.arange(0, 190.01, 1.0); T1, g1 = fn(IF.SH, Z1); XY = M.surface_xy(T1, g1)
hw = 0.5 * (XY[..., 0].max(axis=(1, 2)) - XY[..., 0].min(axis=(1, 2)))
P3 = np.concatenate([XY, np.broadcast_to(Z1[:, None, None, None], XY.shape[:-1] + (1,))], -1).reshape(-1, 3)
import geometry as G
Q = G.points(IF.SH, Z1, IF.ST, True); A14 = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1)
st = SF.stats(T1, Z1, A14)
print(f"   outline: front half-width mean |err| {np.abs(hw - T.half_width(Z1)).mean():.3f} mm, 3/4 residual {np.abs(SC.v34_residual(P3, IF.cam)[0]).mean():.3f} mm")
print(f"   smoothness: rib bend p99/max {st['bend_p99']:.3f}/{st['bend_max']:.3f} (M14 0.019), width {st['width_min']:.2f}..{st['width_max']:.2f}, apex p99/max {st['apex_p99']:.2f}/{st['apex_max']:.2f}")
json.dump(dict(kind=KIND, count=c, match=mt, front=mf, v34=m3, stats=st), open(f'm16_check_{KIND}.json', 'w'), default=float)
