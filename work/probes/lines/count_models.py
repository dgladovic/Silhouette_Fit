"""Line-count first check for M14, M15 (candidate, as built) and M15b fits (cubic field + smooth tooth)."""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC, smooth_scan as SS
S = SS.setup(); B = S['B']; V, D, th = B.views()['front']


def front_render(cubic, sigma, src=None):
    if src:
        e = json.load(open(src)); B.f['g_ref'] = e['g']; SS.set_field(np.array(e['F']), np.array(e['GW']), cubic)
    T7, gm = B.M.built_teeth(B.SH, B.Z, 0.0)
    pr = dict(g=B.f['g_ref'], hs=0.3, p=4.0, creases=('shoulder',), contours=True, M=8, gmap=gm, sigma=sigma)
    return RD.render(B.SH, B.ST, 'front', B.cam, pr, V=V, teeth=T7)


if __name__ == '__main__':
    for cen in (0.7, 1.0):
        LC_c = lambda Rr: LC.check(Rr, D, V, cen)
        print(f"\n=== central {cen}")
        LC.report('M14 sharp      ', LC_c(RD.render(B.SH, B.ST, 'front', B.cam, RD.SHARP, V=V, phase=0.0)))
        LC.report('M15 candidate  ', LC_c(front_render(False, 0.0, '../../../models/M15_groove_field/E0_fit/field.json' if False else None)))
        for fn in sys.argv[1:]:
            LC.report(f"{fn:15s}", LC_c(front_render(True, 0.06, fn)))
        SS.set_field(S['F0'], S['G0'], False); B.f['g_ref'] = json.load(open('../../../models/M15_groove_field/E0_fit/field.json'))['g_ref']
