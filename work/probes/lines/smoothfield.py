"""Smooth rib layout for M15b (2026-12-13, after the F5-1 Fusion build: twist not smooth, squeezed / stretched teeth).
- at(): C2 interpolation of a knot field (periodic cubic spline around the lamp, cubic spline up the height) instead of
  bilinear (bilinear = straight pieces between 10 mm knots -> a kink in every rib at every knot).
- regularize(): penalised smoothing of the knot values (2nd differences along z and around u) + a limit on the
  around-the-lamp slope (tooth width ratio 1 + d delta / du within [1 - smax, 1 + smax]).
- stats(): smoothness of the as-built teeth (rib path bend, tooth width ratio, apex stand-out) for comparison with M14."""
import numpy as np
from scipy.interpolate import CubicSpline

FU, FZ = 0.25, 1.0                                       # fine grid: 1/4 rib x 1 mm


def fine(A, UK, ZK, R):
    A = np.asarray(A, float); du = UK[1] - UK[0]
    uk = np.r_[UK, UK[-1] + du]; Ap = np.concatenate([A, A[:1]], 0)
    uf = np.arange(0, R, FU); zf = np.arange(0, ZK[-1] + 1e-9, FZ)
    Au = CubicSpline(uk, Ap, axis=0, bc_type='periodic')(uf)        # (nuf, nzk)
    return CubicSpline(ZK, Au, axis=1)(zf)                           # (nuf, nzf)


def at(Gf, u, z, R):
    nuf, nzf = Gf.shape
    fu = (np.asarray(u, float) % R) / FU; i0 = np.floor(fu).astype(int); a = fu - i0; i1 = (i0 + 1) % nuf; i0 %= nuf
    fz = np.clip(np.asarray(z, float) / FZ, 0, nzf - 1 - 1e-9); j0 = np.floor(fz).astype(int); b = fz - j0
    return Gf[i0, j0] * (1 - a) * (1 - b) + Gf[i1, j0] * a * (1 - b) + Gf[i0, j0 + 1] * (1 - a) * b + Gf[i1, j0 + 1] * a * b


def _d2(n, periodic):
    D = np.zeros((n, n))
    for i in range(n):
        if periodic or 0 < i < n - 1:
            D[i, (i - 1) % n] += 1; D[i, i] -= 2; D[i, (i + 1) % n] += 1
    return D


def regularize(A, lz, lu, smax=None, du=2.0, W=None, iters=30):
    """argmin sum W (X - A)^2 + lz |D2z X|^2 + lu |D2u X|^2, then the slope limit |dX/du| <= smax (per rib), alternated."""
    A = np.asarray(A, float); nu, nz = A.shape
    W = np.ones_like(A) if W is None else np.asarray(W, float)
    Dz, Du = _d2(nz, False), _d2(nu, True)
    Pz = Dz.T @ Dz; Pu = Du.T @ Du
    Mbig = np.diag(W.ravel()) + lz * np.kron(np.eye(nu), Pz) + lu * np.kron(Pu, np.eye(nz))
    X = np.linalg.solve(Mbig, (W * A).ravel()).reshape(nu, nz)
    if smax is not None and np.any(np.asarray(smax) > 0):        # smax: scalar or per height (nz,)
        for _ in range(iters):
            dX = np.roll(X, -1, 0) - X; lim = np.asarray(smax, float) * du
            ex = np.clip(dX, -lim, lim) - dX
            if np.abs(ex).max() < 1e-4: break
            X = X + 0.5 * (np.roll(ex, 1, 0) - ex)                   # move both ends of a too-steep pair halfway
            X = np.linalg.solve(Mbig, (W * X).ravel()).reshape(nu, nz) if lz or lu else X
    return X


def stats(T, Z, A14):
    """T (nz, R, 7, 2) as-built teeth at heights Z (1 mm steps), A14 the M14 teeth."""
    w = np.linalg.norm(T[:, :, 5] - T[:, :, 0], axis=-1) / np.linalg.norm(A14[:, :, 5] - A14[:, :, 0], axis=-1)
    ra = np.linalg.norm(T[:, :, 6], axis=-1)
    dev = np.abs(ra - 0.5 * (np.roll(ra, 1, 1) + np.roll(ra, -1, 1)))
    ang = np.unwrap(np.arctan2(T[:, :, 6, 1], T[:, :, 6, 0]), axis=0)
    bend = np.abs(np.diff(ang, 2, axis=0)) * ra[1:-1] / np.diff(Z)[0] ** 2
    return dict(width_min=float(w.min()), width_max=float(w.max()), width_p1=float(np.percentile(w, 1)), width_p99=float(np.percentile(w, 99)),
                apex_p99=float(np.percentile(dev, 99)), apex_max=float(dev.max()), bend_p99=float(np.percentile(bend, 99)), bend_max=float(bend.max()))
