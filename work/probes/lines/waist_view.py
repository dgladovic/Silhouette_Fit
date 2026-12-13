"""Crops of the front drawing at a height band with the best model (fine field + groove ribs) on top.
red = model lines, blue = drawn points missed (> 0.5 mm), green = drawn points hit."""
import os, sys, json, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
os.environ.setdefault('ICP_DU', '1'); os.environ.setdefault('ICP_DZ', '5')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import icp_field as I, rounded as RD, lines as L
from scan_rounded import SH, ST, cam, views
BEST = dict(hs=0.3, p=4.0, contours=True, creases=('shoulder',), M=8)


def best_render(view='front', field='icp_field_fine.json', prof=None):
    r = json.load(open(os.path.join(HERE, field))); F = np.array(r['F'])
    pr = dict(BEST, g=r['g'], **(prof or {}))
    V, D, th = views()[view]
    return RD.render(SH, ST, view, cam, pr, V=V, teeth=I.teeth(F, r['d34'] if view == 'v34' else 0.0)), V, D, r


if __name__ == '__main__':
    za, zb = map(float, sys.argv[1:3]) if len(sys.argv) > 2 else (100, 140)
    Rr, V, D, r = best_render()
    dt = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
    col, row = L.PL._front_px()[1:]
    sp = sys.argv[3] if len(sys.argv) > 3 else HERE
    r0, r1 = sorted([int(row(zb)), int(row(za))])
    for tag, (xa, xb) in (('L', (-95, -30)), ('C', (-35, 35)), ('R', (30, 95))):
        c0, c1 = sorted([int(col(xa)), int(col(xb))])
        base = cv2.cvtColor(V['img'][r0:r1, c0:c1], cv2.COLOR_GRAY2BGR); ov = base.copy()
        ov[Rr['lines_img'][r0:r1, c0:c1]] = (0, 0, 255)
        for x, y in D['points']:
            if r0 <= y < r1 and c0 <= x < c1:
                ov[int(y) - r0, int(x) - c0] = (255, 120, 0) if dt[int(y), int(x)] > 0.5 else (0, 160, 0)
        big = lambda a: cv2.resize(a, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(os.path.join(sp, f'band_{int(za)}_{int(zb)}_{tag}.png'), np.hstack([big(base), np.full((big(base).shape[0], 8, 3), 255, np.uint8), big(ov)]))
    m = RD.metric(Rr, D, 0.5); print('front F1@0.5', round(m['f1'], 1), 'seg recall', [None if s is None else round(s) for s in m['seg']])
