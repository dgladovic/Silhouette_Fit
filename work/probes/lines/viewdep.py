"""Are the drawn lines view-independent creases (valley / ridge of sharp ribs) or view-dependent lines (contours /
isophotes of ROUNDED ribs, as the photos show)?  For every drawn line point: look up, in M14's render, the position
across its rib (0 = valley p1, 0.5 = ridge, 1 = next valley) and how much that surface faces the camera (n.v).
Creases -> drawn points cluster at 0 / 0.5 / 1 for every n.v. View-dependent lines -> the clusters move with n.v."""
import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, study as S, geometry as G

m, p, cam = S.load_E0(os.path.join(L.ROOT, 'models', 'M14_rhino_ribspacing')); sh = m.shape(p); st = m.SETTINGS
NSUB = 6


def buffers(view, V):
    H, W = V['img'].shape; K = L.K
    Z = np.arange(0.0, 190.0 + 1e-9, L.DZ)
    Q = G.points(sh, Z, st, built=True)
    A = np.concatenate([Q @ G.QROT[q].T for q in range(4)], axis=1)
    P3 = lambda xy: np.concatenate([xy, np.broadcast_to(Z[:, None], xy.shape[:-1])[..., None]], -1)
    p1, ap, p2 = P3(A[:, :, 0]), P3(A[:, :, 6]), P3(A[:, :, 5])
    if view == 'front':
        vdir = np.array([0.0, 1.0, 0.0])                     # camera at -Y looking +Y
    else:
        az, el = np.radians(cam[0]), np.radians(cam[1])
        vdir = np.array([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), -np.sin(el)])   # direction away from the camera
    quads, ph, ndv = [], [], []
    for (a, b, ph0) in ((p1, ap, 0.0), (ap, p2, 0.5)):
        nrm = np.cross(b[:-1] - a[:-1], a[1:] - a[:-1])                # flank normal
        rad = np.concatenate([a[:-1, :, :2], np.zeros(a[:-1].shape[:-1] + (1,))], -1)
        nrm = nrm * np.sign(np.sum(nrm * rad, -1, keepdims=True))      # outward
        nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True)
        facing = -(nrm @ vdir)                                         # 1 = faces the camera, 0 = grazing
        for k in range(NSUB):
            t0, t1 = k / NSUB, (k + 1) / NSUB
            a0, a1 = a + (b - a) * t0, a + (b - a) * t1
            q4 = np.stack([a0[:-1], a1[:-1], a1[1:], a0[1:]], 2).reshape(-1, 4, 3)
            quads.append(q4); ph.append(np.full(len(q4), ph0 + 0.5 * (k + 0.5) / NSUB)); ndv.append(facing.reshape(-1))
    quads, ph, ndv = np.concatenate(quads), np.concatenate(ph), np.concatenate(ndv)
    uv = V['proj'](quads) * K; d = V['depth'](quads).mean(1)
    pb = np.full((H * K, W * K), np.nan, np.float32); nb = np.full((H * K, W * K), np.nan, np.float32)
    for i in np.argsort(-d):
        pts = np.round(uv[i] * 4).astype(np.int32)
        cv2.fillPoly(pb, [pts], float(ph[i]), shift=2); cv2.fillPoly(nb, [pts], float(ndv[i]), shift=2)
    return pb, nb


if __name__ == '__main__':
    for view in ('front', 'v34'):
        V = L.view_setup(view, cam); D = L.drawn(view, V)
        pb, nb = buffers(view, V)
        pts = D['points']; r = np.clip((pts[:, 1] * L.K).astype(int), 0, pb.shape[0] - 1); c = np.clip((pts[:, 0] * L.K).astype(int), 0, pb.shape[1] - 1)
        phv, nv = pb[r, c], nb[r, c]; ok = np.isfinite(phv) & np.isfinite(nv)
        phv, nv = phv[ok], nv[ok]
        print(f"\n{view}: {ok.sum()} drawn points. Histogram of position across the rib (0 valley, 0.5 ridge), per facing band:")
        edges = np.linspace(0, 1, 13)
        print("   n.v band        " + " ".join(f"{(a + b) / 2:5.2f}" for a, b in zip(edges[:-1], edges[1:])) + "   | mean offset from nearest crease")
        for lo, hi in ((0.95, 1.01), (0.85, 0.95), (0.7, 0.85), (0.5, 0.7), (0.0, 0.5)):
            s = (nv >= lo) & (nv < hi)
            if s.sum() < 200:
                continue
            h, _ = np.histogram(phv[s], edges); h = h / h.sum() * 100
            off = np.minimum.reduce([np.abs(phv[s] - 0), np.abs(phv[s] - 0.5), np.abs(phv[s] - 1)])
            print(f"   {lo:.2f}-{hi:.2f} (n {s.sum():5d}) " + " ".join(f"{v:5.1f}" for v in h) + f"   | {off.mean():.3f} rib")
