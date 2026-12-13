"""S14 3/4 regression of candidate M15 (84 -> 67 % recall): is it a view offset (3/4-only shift fixes it, front untouched)
or a geometry conflict with the front?  Scan an extra 3/4-only rib shift, report 3/4 recall per segment, save S14 crops."""
import os, sys, json, warnings, importlib.util, numpy as np, cv2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, rounded as RD
from scan_rounded import SH, ST, cam, views
spec = importlib.util.spec_from_file_location('m15', os.path.join(L.ROOT, 'models', 'M15_groove_field', 'model.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
f = M.field(); Z = np.arange(0.0, 190.0 + 1e-9, L.DZ)
PR = lambda gm: dict(g=f['g_ref'], hs=f['profile']['hs'], p=f['profile']['p'], creases=('shoulder',), contours=True, M=8, gmap=gm)
V, D, th = views()['v34']


def m15(delta):
    T7, gm = M.built_teeth(SH, Z, f['d34'] + delta)
    return RD.render(SH, ST, 'v34', cam, PR(gm), V=V, teeth=T7)


def crop(Rr, name, z0=120, z1=150):
    img = cv2.cvtColor((V['img'] * 255).astype(np.uint8) if V['img'].max() <= 1 else V['img'].astype(np.uint8), cv2.COLOR_GRAY2BGR)
    img[D['dark'] > 0] = (0, 0, 0)
    img[Rr['lines_img'] > 0] = (0, 0, 255)
    zi = Rr['zimg']; rows = np.nonzero(np.any(np.isfinite(zi) & (zi >= z0) & (zi <= z1), axis=1))[0]
    cols = np.nonzero(np.any(np.isfinite(zi), axis=0))[0]
    cv2.imwrite(os.path.join(HERE, name), img[rows.min():rows.max() + 1, cols.min():cols.max() + 1])


if __name__ == '__main__':
    base = RD.metric(RD.render(SH, ST, 'v34', cam, RD.SHARP, V=V, phase=0.0), D, th)
    print("M14 sharp  3/4 seg:", ' '.join('--' if s is None else f"{s:3.0f}" for s in base['seg']))
    out = {'M14': base['seg']}
    for dl in np.round(np.arange(-0.5, 0.5, 0.0625), 4):
        Rr = m15(dl); m = RD.metric(Rr, D, th); out[f"{dl:+.4f}"] = m['seg']
        print(f"M15 d+{dl:+.3f} F1 {m['f1']:5.1f}:", ' '.join('--' if s is None else f"{s:3.0f}" for s in m['seg']), flush=True)
        if dl == 0: crop(Rr, 's14_v34_M15.png')
    crop(RD.render(SH, ST, 'v34', cam, RD.SHARP, V=V, phase=0.0), 's14_v34_M14.png')
    json.dump(out, open(os.path.join(HERE, 's14_34.json'), 'w'), indent=1)
