"""M15b: tooth height scaled with tooth width (H = HV * ratio^k, ratio = width / M14 width): narrow teeth no longer poke out."""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
import smooth_scan as SS, smoothfield as SF, rounded as RD
S = SS.setup(); B = S['B']; e = json.load(open('icp_field_sm_e.json')); B.f['d34'] = e['d34']; B.f['g_ref'] = e['g']
SS.set_field(np.array(e['F']), np.array(e['GW']), True)
orig = B.M.built_teeth


def scaled(k):
    def bt(sh, Z, extra=0.0):
        T, gm = orig(sh, Z, extra)
        import geometry as G
        Q = G.points(sh, np.clip(np.atleast_1d(Z), 0, 190), B.ST, True); A = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1)
        r = np.linalg.norm(T[:, :, 5] - T[:, :, 0], axis=-1) / np.linalg.norm(A[:, :, 5] - A[:, :, 0], axis=-1)
        mid = 0.5 * (T[:, :, 0] + T[:, :, 5]); T = T.copy(); T[:, :, 6] = mid + (T[:, :, 6] - mid) * (r ** k)[..., None]
        return T, gm
    return bt


for k in (0.0, 0.5, 1.0):
    B.M.built_teeth = scaled(k)
    out = {}
    for v in ('front', 'v34'):
        V, D, th = B.views()[v]; T7, gm = B.M.built_teeth(B.SH, B.Z, B.f['d34'] if v == 'v34' else 0.0)
        pr = dict(g=B.f['g_ref'], hs=0.3, p=4.0, creases=('shoulder',), contours=True, M=8, gmap=gm, sigma=0.06)
        out[v] = RD.metric(RD.render(B.SH, B.ST, v, B.cam, pr, V=V, teeth=T7), D, th)
    T1, _ = B.M.built_teeth(B.SH, S['Z1']); st = SF.stats(T1, S['Z1'], S['A14'])
    print(f"k {k}: front {out['front']['f1']:.1f}  3/4 {out['v34']['f1']:.1f}  apex p99/max {st['apex_p99']:.2f}/{st['apex_max']:.2f}", flush=True)
