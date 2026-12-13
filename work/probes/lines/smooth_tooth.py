"""Step 1 of M15b: cost of the smooth tooth (piecewise profile rounded by a Gaussian, sigma in rib units) on the M15 layout,
as built. Line positions stay at the rims (t = +-w)."""
import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
import rounded as RD
from s14_34 import M, f, Z, views, SH, ST, cam
SIG = [float(x) for x in sys.argv[1:]] or [0.0, 0.02, 0.04, 0.06, 0.08]
for sig in SIG:
    out = []
    for v in ('front', 'v34'):
        V, D, th = views()[v]; T7, gm = M.built_teeth(SH, Z, f['d34'] if v == 'v34' else 0.0)
        pr = dict(g=f['g_ref'], hs=f['profile']['hs'], p=f['profile']['p'], creases=('shoulder',), contours=True, M=8, gmap=gm, sigma=sig)
        Rr = RD.render(SH, ST, v, cam, pr, V=V, teeth=T7); out.append(RD.metric(Rr, D, th))
        if v == 'front': out.append(RD.metric(Rr, D, 0.3))
    print(f"sigma {sig:.3f}: front F1@0.5 {out[0]['f1']:.1f}  @0.3 {out[1]['f1']:.1f}  3/4 {out[2]['f1']:.1f}   front seg " +
          ' '.join(f"{s:.0f}" for s in out[0]['seg']), flush=True)
