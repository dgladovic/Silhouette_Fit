"""Triangles with a flat gap (width = fitted groove width, M16 layout): gap edges always drawn, the apex drawn only where the
rib faces away (facing < tau) -- the same rule the drawing uses for contour lines. Line rules as M16. FIRST count + match."""
import os, sys, importlib.util, warnings, numpy as np
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2', ICP_FACING='0.6').items(): os.environ.setdefault(k, v)
os.environ.pop('ICP_TRI', None)
import icp_field as IF, rounded as RD, line_count as LC, lines as L
spec = importlib.util.spec_from_file_location('m16', os.path.join(L.ROOT, 'models', 'M16_smooth_groove', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); f = M.field()
cache = {ex: M.design_teeth(IF.SH, IF.Z, ex) for ex in (0.0, f['d34'])}; IF.teeth = lambda F, extra=0.0: cache[extra][0]
gm0 = cache[0.0][1]; V, D, _ = IF.views()['front']
for tau in (0.2, 0.35, 0.5, 0.65):
    IF.prof = lambda g, M_=12, GW=None, tau=tau: dict(g=g, hs=0.0, p=1.0, creases=('shoulder', 'ridge'), contours=True, M=8, gmap=gm0, facing_max={0.5: tau})
    Rf, mf = IF.run_view('front', None, f['g_ref'], 0.0, None); _, m3 = IF.run_view('v34', None, f['g_ref'], f['d34'], None)
    mt = LC.match(Rf, D, V); c = mf['count']
    print(f"apex drawn where facing < {tau:.2f}: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | MATCH {mt['total']:4.1f} % | front F1 {mf['f1']:.1f} | 3/4 {m3['f1']:.1f}")
    print("     count ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
