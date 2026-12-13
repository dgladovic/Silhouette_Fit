"""Hypothesis (user, 2026-12-13): the ribs are TRIANGLES (as on the drawing's stand), maybe with a flat gap between them whose
width changes with height / twist. Profiles on the M16 layout, line rules pen 1.1 + top ramp + facing 0.6, as designed:
  A smooth groove (M16)            lines at the groove rims
  B triangles, no gap              lines at valley + apex
  C triangles + flat gap k*GW      lines at both gap edges + apex
  D triangles + flat gap k*GW      lines at both gap edges only (apex not drawn)
FIRST line count + match, then F1 front / 3/4."""
import os, sys, json, importlib.util, warnings, numpy as np
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2', ICP_FACING='0.6').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD, line_count as LC, lines as L
spec = importlib.util.spec_from_file_location('m16', os.path.join(L.ROOT, 'models', 'M16_smooth_groove', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); f = M.field()
T_cache = {ex: M.design_teeth(IF.SH, IF.Z, ex) for ex in (0.0, f['d34'])}
IF.teeth = lambda F, extra=0.0: T_cache[extra][0]
orig_prof = IF.prof
V, D, _ = IF.views()['front']


def run(name, mk):
    IF.prof = mk
    Rf, mf = IF.run_view('front', None, f['g_ref'], 0.0, None); _, m3 = IF.run_view('v34', None, f['g_ref'], f['d34'], None)
    mt = LC.match(Rf, D, V); c = mf['count']
    print(f"{name:34s} COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | MATCH {mt['total']:4.1f} % | front F1 {mf['f1']:.1f} | 3/4 {m3['f1']:.1f}")
    print("     count ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg'])); print("     match %/seg:  " + ' '.join(f"{v:.0f}" for v in mt['seg']), flush=True)


gm0 = T_cache[0.0][1]
run('A smooth groove (M16)', lambda g, M_=12, GW=None: dict(g=g, hs=0.3, p=4.0, creases=('shoulder',), contours=True, M=8, gmap=gm0, sigma=0.06))
run('B triangles, no gap', lambda g, M_=12, GW=None: dict(RD.SHARP, M=8))
for k in (0.5, 1.0):
    run(f'C triangles + gap {k}xGW, apex drawn', lambda g, M_=12, GW=None, k=k: dict(g=g * k, hs=0.0, p=1.0, creases=('shoulder', 'ridge'), contours=True, M=8, gmap=np.clip(gm0 * k, 0.02, 0.9)))
    run(f'D triangles + gap {k}xGW, no apex', lambda g, M_=12, GW=None, k=k: dict(g=g * k, hs=0.0, p=1.0, creases=('shoulder',), contours=True, M=8, gmap=np.clip(gm0 * k, 0.02, 0.9)))
