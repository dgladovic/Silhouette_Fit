"""FIRST CHECK (user rule, 2026-12-13): the number of lines seen in the FRONT must match the drawing before any other score
counts. Along every image row of the front view, count the line crossings of the drawing (dark pixels) and of the model's
rib lines (inner lines, outline excluded), inside the silhouette, in the central part (|x| <= CENTRAL of the half width,
where lines are not foreshortened into each other) and over the full width. Runs closer than GAP px are merged for both.
Report per 10 mm segment: drawn / model median count per row, mean signed difference and share of rows with |diff| <= 1."""
import numpy as np
CENTRAL, GAP, MARGIN = 0.7, 3, 6


def runs(row, gap=GAP):
    """number of runs of True in a 1-D bool array, gaps <= gap merged."""
    idx = np.nonzero(row)[0]
    if not len(idx): return 0
    return int(1 + np.sum(np.diff(idx) > gap + 1))


def counts(lines_img, mask, z_of_row, central=CENTRAL):
    H, W = mask.shape; out = []
    for r in range(H):
        c = np.nonzero(mask[r])[0]
        if len(c) < 4 * MARGIN: continue
        a, b = c.min() + MARGIN, c.max() - MARGIN; mid, hw = 0.5 * (a + b), 0.5 * (b - a)
        lo, hi = (int(mid - central * hw), int(mid + central * hw)) if central < 1 else (a, b)
        z = float(z_of_row(np.array([r]))[0])
        if not np.isfinite(z) or z < 0 or z > 190: continue
        out.append((z, runs(lines_img[r, lo:hi + 1])))
    return np.array(out)


def check(Rr, D, V, central=CENTRAL):
    """per segment: (drawn median, model median, mean signed diff, % rows |diff| <= 1); plus totals."""
    dr = counts(D['dark'], D['mask'], V['z_of_row'], central); md = counts(Rr['inner_img'], D['mask'], V['z_of_row'], central)
    zz = dr[:, 0]; d = md[:, 1] - dr[:, 1]
    seg = []
    for j in range(19):
        m = (zz >= 10 * j) & (zz < 10 * j + 10)
        seg.append((float(np.median(dr[m, 1])), float(np.median(md[m, 1])), float(d[m].mean()), float(np.mean(np.abs(d[m]) <= 1) * 100)) if m.any() else None)
    return dict(seg=seg, mean_abs=float(np.abs(d).mean()), bias=float(d.mean()), within1=float(np.mean(np.abs(d) <= 1) * 100))


def report(name, c):
    print(f"{name}: count diff model-drawn mean {c['bias']:+.2f}, |diff| {c['mean_abs']:.2f}, rows within +-1: {c['within1']:.0f} %")
    print("   seg drawn/model: " + ' '.join('--' if s is None else f"{s[0]:.0f}/{s[1]:.0f}" for s in c['seg']))
    print("   seg rows ok %:   " + ' '.join('--' if s is None else f"{s[3]:.0f}" for s in c['seg']))


def merge_rows(img, d):
    """pen rule: in every row, two neighbouring model groove lines closer than d px are drawn as ONE line at their midpoint."""
    import cv2
    img = np.asarray(img, bool); out = np.zeros_like(img)
    for r in np.nonzero(img.any(1))[0]:
        dr = d[r] if np.ndim(d) else d
        idx = np.nonzero(img[r])[0]; br = np.nonzero(np.diff(idx) > 1)[0]
        cen = 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
        groups = [[cen[0]]]
        for c in cen[1:]:
            if c - groups[-1][-1] < dr and len(groups[-1]) < 2: groups[-1].append(c)
            else: groups.append([c])
        for g in groups: out[r, int(round(np.mean(g)))] = True
    return out | (cv2.dilate(out.astype(np.uint8), np.ones((3, 1), np.uint8)).astype(bool) & img.any(1)[:, None])


def gate(Rr, D, V, central=CENTRAL):
    """the first check with model lines at drawn width (3 px)."""
    import cv2
    R2 = dict(Rr); R2['inner_img'] = cv2.dilate(np.asarray(Rr['inner_img'], np.uint8), np.ones((1, 3), np.uint8)) > 0
    return check(R2, D, V, central)


def match(Rr, D, V, tol=0.7, central=0.7):
    """correspondence: % of drawn line centres (rows, central part) with a model line centre within tol mm along the row;
    total and per segment. Together with check() this is the first gate (count AND place)."""
    H = D['mask'].shape[0]; zr = V['z_of_row'](np.arange(H)); seg = np.zeros((19, 2))
    def cen(row):
        idx = np.nonzero(row)[0]
        if not len(idx): return np.zeros(0)
        br = np.nonzero(np.diff(idx) > GAP + 1)[0]; return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])
    for r in range(0, H, 3):
        if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
        cc = np.nonzero(D['mask'][r])[0]
        if len(cc) < 4 * MARGIN: continue
        a, b = cc.min() + MARGIN, cc.max() - MARGIN; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - central * hw), int(mid + central * hw)
        d, m = cen(D['dark'][r, lo:hi]), cen(np.asarray(Rr['inner_img'])[r, lo:hi])
        if not len(d): continue
        h = (np.min(np.abs(d[:, None] - m[None, :]), 1) * V['mm_per_px'] <= tol) if len(m) else np.zeros(len(d), bool)
        seg[int(zr[r] // 10)] += (h.sum(), len(d))
    return dict(total=float(seg[:, 0].sum() / seg[:, 1].sum() * 100), seg=list(seg[:, 0] / np.maximum(seg[:, 1], 1) * 100))
