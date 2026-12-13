"""Asymmetric-triangle reading of the M16 fit: valley at one line of each groove pair, apex at the other; apex fraction a =
local groove width (orientation i) or 1 - groove width (orientation ii). Same line positions as M16 by construction;
differences come from visibility / contours. Line rules as M16; FIRST count + match."""
import os, sys, json, importlib.util, warnings, numpy as np
warnings.filterwarnings('ignore')
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1', ICP_PEN_MM='1.1', ICP_PEN_TOP='175,2.2', ICP_FACING='0.6').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD, line_count as LC, lines as L
spec = importlib.util.spec_from_file_location('m16', os.path.join(L.ROOT, 'models', 'M16_smooth_groove', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M); f = M.field()
V, D, _ = IF.views()['front']; F0, GW0 = f['F'].copy(), f['GW'].copy()


def run(name, sgn, apex_draw=True, valley_draw=True):
    f['F'] = F0 + sgn * (-GW0 / 2); M._FINE.clear()                      # valley moves to the -g/2 (i) or +g/2 (ii) line
    cache = {ex: M.design_teeth(IF.SH, IF.Z, ex) for ex in (0.0, f['d34'])}
    IF.teeth = lambda F, extra=0.0: cache[extra][0]
    a = cache[0.0][1] if sgn > 0 else 1 - cache[0.0][1]; a0 = f['g_ref'] if sgn > 0 else 1 - f['g_ref']
    cr = tuple(k for k, on in (('bottom', valley_draw), ('apex', apex_draw)) if on)
    IF.prof = lambda g, M_=12, GW=None: dict(g=a0, asym=True, creases=cr, contours=True, M=8, gmap=np.clip(a, 0.05, 0.95))
    Rf, mf = IF.run_view('front', None, a0, 0.0, None); _, m3 = IF.run_view('v34', None, a0, f['d34'], None)
    mt = LC.match(Rf, D, V); c = mf['count']
    print(f"{name:40s} COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | MATCH {mt['total']:4.1f} % | front F1 {mf['f1']:.1f} | 3/4 {m3['f1']:.1f}")
    print("     count ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg'])); print("     match %/seg:  " + ' '.join(f"{v:.0f}" for v in mt['seg']), flush=True)


run('(i)  steep short face first (a = g)', +1)
run('(ii) long face first (a = 1 - g)', -1)
