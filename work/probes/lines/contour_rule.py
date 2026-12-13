"""Contour rule (2026-12-13): a contour (occlusion) line is drawn if the hidden jump J (ribs) >= T(pos), T linear from
J_centre (pos 0, middle of the row) to J_edge (pos 1, silhouette). Groove lines: pen rule 1.46 mm. Line count FIRST, then F1."""
import os, sys, json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
K = RD.K


def contour_features(Rr, co, mask):
    yy, xx = np.nonzero(co); sb = Rr['sbuf']; J = np.empty(len(yy))
    for i, (y, x) in enumerate(zip(yy, xx)):
        blk = sb[y * K:(y + 1) * K + K, max(x * K - K, 0):x * K + 2 * K]; v = blk[np.isfinite(blk)]
        d = v.max() - v.min() if len(v) > 1 else 0.0; J[i] = min(d, 92 - d)
    ext = np.full((mask.shape[0], 2), np.nan)
    for r in np.unique(yy):
        c = np.nonzero(mask[r])[0]
        if len(c): ext[r] = c.min(), c.max()
    pos = np.abs(xx - ext[yy].mean(1)) / np.maximum(0.5 * (ext[yy, 1] - ext[yy, 0]), 1)
    return yy, xx, J, np.nan_to_num(pos, nan=1.0)


def views_data(src):
    e = json.load(open(src)); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']; out = {}
    for view in ('front', 'v34'):
        V, D, th = IF.views()[view]; pr = IF.prof(g, GW=GW); T7 = IF.teeth(F, e['d34'] if view == 'v34' else 0.0)
        Rr = RD.render(IF.SH, IF.ST, view, IF.cam, pr, V=V, teeth=T7)
        Rc = RD.render(IF.SH, IF.ST, view, IF.cam, dict(pr, contours=False), V=V, teeth=T7)
        cr = LC.merge_rows(Rc['inner_img'].astype(bool), 1.46 / V['mm_per_px'])
        co = Rr['inner_img'].astype(bool) & ~Rc['inner_img'].astype(bool)
        outl = Rr['lines_img'].astype(bool) & ~Rr['inner_img'].astype(bool)
        out[view] = (V, D, th, Rr, cr, outl, contour_features(Rr, co, D['mask']))
    return out


def apply(vd, jc, je):
    res = {}
    for view, (V, D, th, Rr, cr, outl, (yy, xx, J, pos)) in vd.items():
        keep_c = J >= jc + (je - jc) * pos
        co = np.zeros_like(cr); co[yy[keep_c], xx[keep_c]] = True
        keep = cr | co; R2 = dict(Rr, inner_img=keep, lines_img=keep | outl)
        res[view] = RD.metric(R2, D, th)
        if view == 'front': res['count'] = LC.gate(R2, D, V); res['f03'] = RD.metric(R2, D, 0.3)
    return res


if __name__ == '__main__':
    vd = views_data(sys.argv[1] if len(sys.argv) > 1 else 'icp_field_pen146.json')
    for jc, je in [(0.35, 0.35), (0.6, 0.35), (0.75, 0.35), (0.9, 0.35), (0.75, 0.45), (0.9, 0.45), (0.75, 0.25), (1.0, 0.35), (0.75, 0.0)]:
        r = apply(vd, jc, je); c = r['count']
        print(f"J centre {jc:.2f} edge {je:.2f}: COUNT ok {c['within1']:3.0f} % diff {c['bias']:+.2f} | front F1 {r['front']['f1']:.1f} @0.3 {r['f03']['f1']:.1f} | 3/4 {r['v34']['f1']:.1f}"
              f"   rows ok/seg: " + ' '.join(f"{s[3]:.0f}" for s in c['seg']), flush=True)
