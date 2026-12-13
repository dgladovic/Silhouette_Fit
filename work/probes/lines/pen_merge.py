"""Hypothesis (2026-12-13): the drawing shows the groove PAIR as two lines only where they are wider apart than the pen
can separate; closer pairs are drawn as ONE line. Row-wise: model groove-edge lines closer than d px are merged into their
midpoint. Check the front line count FIRST, then F1."""
import sys, json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
import rounded as RD, line_count as LC, smooth_scan as SS
S = SS.setup(); B = S['B']; V, D, th = B.views()['front']


def merge_rows(img, d):
    out = np.zeros_like(img, dtype=bool)
    for r in np.nonzero(img.any(1))[0]:
        idx = np.nonzero(img[r])[0]; br = np.nonzero(np.diff(idx) > 1)[0]
        cen = 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
        groups = [[cen[0]]]
        for c in cen[1:]:
            (groups[-1].append(c) if c - groups[-1][-1] < d and len(groups[-1]) < 2 else groups.append([c]))
        for g in groups: out[r, int(round(np.mean(g)))] = True
    return cv2.dilate(out.astype(np.uint8), np.ones((3, 1), np.uint8)).astype(bool) & img.any(1)[:, None] | out


def run(F=None, GW=None, cubic=False, sigma=0.0, g=None, ds=(0, 4, 6, 8, 10, 12, 14)):
    if F is not None: SS.set_field(F, GW, cubic)
    if g: B.f['g_ref'] = g
    T7, gm = B.M.built_teeth(B.SH, B.Z, 0.0); base = dict(g=B.f['g_ref'], hs=0.3, p=4.0, M=8, gmap=gm, sigma=sigma)
    Rc = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=('shoulder',), contours=False), V=V, teeth=T7)
    Rall = RD.render(B.SH, B.ST, 'front', B.cam, dict(base, creases=('shoulder',), contours=True), V=V, teeth=T7)
    co = Rall['inner_img'] & ~Rc['inner_img']
    for d in ds:
        cr = merge_rows(Rc['inner_img'].astype(bool), d) if d else Rc['inner_img'].astype(bool)
        keep = cr | co
        R2 = dict(Rall); R2['inner_img'] = cv2.dilate(keep.astype(np.uint8), np.ones((1, 3), np.uint8)) > 0
        R3 = dict(Rall); R3['inner_img'] = keep; R3['lines_img'] = keep | (Rall['lines_img'] & ~Rall['inner_img'])
        m = RD.metric(R3, D, 0.5); c = LC.check(R2, D, V, 0.7)
        print(f"d {d:2d} px ({d*V['mm_per_px']:.2f} mm): COUNT diff {c['bias']:+.2f} |{c['mean_abs']:.2f}| ok {c['within1']:3.0f} %  | F1 {m['f1']:.1f} (rec {m['recall']:.1f} prec {m['precision']:.1f})")
        print("     drawn/model: " + ' '.join(f"{s[0]:.0f}/{s[1]:.0f}" for s in c['seg']))
        print("     rows ok %:   " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)


if __name__ == '__main__':
    print("== M15 candidate layout (sharp shoulders)"); run()
