"""Which surface patch (rib index u) is the 3/4 centre at z130-140, does the front see it, and what does the front draw there."""
import os, sys, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rounded as RD
from s14_34 import m15, M, f, PR, Z, views, SH, ST, cam
from diag34 import zone_of
import diag34
diag34.ZB = ((180, 190.01),)


def patch(view, Rr, V, D, th):
    K = Rr['zbuf'].shape[0] // V['img'].shape[0]
    dp = D['points']; r = dp[:, 1].astype(int); c = dp[:, 0].astype(int)
    rr = np.clip(r * K, 0, Rr['zbuf'].shape[0] - 1); cc = np.clip(c * K, 0, Rr['zbuf'].shape[1] - 1)
    dz = Rr['zbuf'][rr, cc]; sb = Rr['sbuf'][rr, cc]
    dt = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
    hit = dt[r, c] <= th
    a = np.isfinite(dz) & (dz >= 180) & (dz <= 190) & np.isfinite(sb)
    return sb[a] % 92, hit[a], (zone_of(r, c, np.nan_to_num(dz, nan=-1), D['mask']))[a]


V3, D3, t3 = views()['v34']; VF, DF, tf = views()['front']
T7, gm = M.built_teeth(SH, Z, f['d34']); R3 = RD.render(SH, ST, 'v34', cam, PR(gm), V=V3, teeth=T7)
T7f, gmf = M.built_teeth(SH, Z, 0.0); RF = RD.render(SH, ST, 'front', cam, PR(gmf), V=VF, teeth=T7f)
R14f = RD.render(SH, ST, 'front', cam, RD.SHARP, V=VF, phase=0.0)
s3, h3, z3 = patch('v34', R3, V3, D3, t3)
c = z3 >= 1; lo, hi = np.percentile(s3[c], [5, 95]); print(f"3/4 centre+right z180-190: u {lo:.1f}..{hi:.1f}, recall {h3[c].mean()*100:.0f}%")
for nm, Rr in (('M15', RF), ('M14', R14f)):
    sf, hf, _ = patch('front', Rr, VF, DF, tf)
    for a0 in np.arange(np.floor(lo), np.ceil(hi), 2):
        m = (sf >= a0) & (sf < a0 + 2); m3 = c & (s3 >= a0) & (s3 < a0 + 2)
        print(f"  {nm} u {a0:4.0f}-{a0+2:3.0f}: front pts {m.sum():4d} recall {hf[m].mean()*100 if m.any() else 0:4.0f}%   |  3/4 pts {m3.sum():4d} recall {h3[m3].mean()*100 if m3.any() else 0:4.0f}%")
print('field knots UK:', f['UK'][:10], '... ZK:', f['ZK'])
