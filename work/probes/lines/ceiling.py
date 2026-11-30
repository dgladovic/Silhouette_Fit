"""Ceiling of the line metric: draw the model's own visible valley/ridge lines + silhouette as a synthetic drawing
(dark lines ~ as thick as the real drawing's), run the SAME line detection and score the model against its own picture.
Whatever is missing from 100 % is the metric's own loss (merged overlaps, detection, hidden-line edges), not model error.
Also: line thickness of the real drawing, and the score for a model shifted by known amounts (sensitivity)."""
import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, step6 as S6
import study as S

m, p, cam = S.load_E0(os.path.join(L.ROOT, 'models', 'M14_rhino_ribspacing')); sh = m.shape(p); st = m.SETTINGS
VF = L.view_setup('front'); H, W = VF['img'].shape
R = L.render(sh, st, 'front', V=VF)

# real drawing line thickness (dark run lengths across rows in the shade)
D_real = L.drawn('front', VF)
runs = []
for r in range(300, 1200, 25):
    row = (VF['img'][r] < 128) & D_real['mask'][r]
    edges = np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0]))
    runs += list(edges[1::2] - edges[::2])
thick = float(np.median(runs))
print(f"real drawing: median dark-line width {thick:.1f} px ({thick * VF['mm_per_px']:.2f} mm)")


def synth(Rm, width_px):
    img = np.full((H * L.K, W * L.K), 255, np.uint8)
    for typ, t, uv, z, vis in Rm['lines']:
        for a, b, va, vb in zip(uv[:-1], uv[1:], vis[:-1], vis[1:]):
            if va and vb:
                cv2.line(img, tuple(np.round(a * L.K).astype(int)), tuple(np.round(b * L.K).astype(int)), 0, max(1, int(round(width_px * L.K))), cv2.LINE_AA)
    img[Rm['sil']] = 0
    return cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)


def score_against(img, Rm):
    V2 = dict(VF); V2['img'] = img
    D = L.drawn('front', V2)
    M = L.metric(dict(Rm, V=V2), D, 0.3)
    S6._DP.clear()
    cells = S6.zone_cells(dict(Rm, V=V2), M) if False else None
    return M['tot']['contained'], [s['contained'] for s in M['seg']]


for wpx in (thick, 1.5, 3.0):
    img = synth(R, wpx)
    tot, seg = score_against(img, R)
    print(f"ceiling (model vs its own synthetic drawing, line width {wpx:.1f} px): contained {tot:.1f} %   per segment: "
          + ' '.join('-' if v is None else f"{v:.0f}" for v in seg))
cv2.imwrite(os.path.join(HERE, 'ceiling_synthetic_front.png'), synth(R, thick))

# sensitivity: score the synthetic drawing of M14 against M14 with the ribs rotated by a known amount
img = synth(R, thick)
for dphi in (0.05, 0.1, 0.2):
    q = np.array(p, float); q[m.NAMES.index('rib_phase')] += dphi
    Rq = L.render(m.shape(q), st, 'front', V=VF)
    tot, _ = score_against(img, Rq)
    print(f"  same synthetic drawing, model ribs shifted by {dphi:.2f} rib ({dphi * 90 / 23:.2f} deg): contained {tot:.1f} %")
