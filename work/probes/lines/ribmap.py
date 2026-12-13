"""Rib map: every drawn line point (front + 3/4) mapped into M14's surface coordinates (s = rib index + position across
the rib, z). A perfect model -> points on vertical lines at s = k (valleys) and k + 0.5 (ridges)."""
import os, sys, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L, rounded as RD
from scan_rounded import SH, ST, cam, views

PX_RIB, PX_MM = 80, 4


def mapped(view):
    V, D, th = views()[view]
    Rr = RD.render(SH, ST, view, cam, dict(RD.SHARP, M=24), V=V)
    K = RD.K; dp = D['points']
    r = np.clip((dp[:, 1] * K).astype(int), 0, Rr['sbuf'].shape[0] - 1); c = np.clip((dp[:, 0] * K).astype(int), 0, Rr['sbuf'].shape[1] - 1)
    s = Rr['sbuf'][r, c]; z = Rr['zbuf'][r, c] if V['z_of_row'] is None else V['z_of_row'](dp[:, 1].astype(int))
    ok = np.isfinite(s) & np.isfinite(z)
    return s[ok], z[ok], Rr['R'] // 4


if __name__ == '__main__':
    S = {v: mapped(v) for v in ('front', 'v34')}
    N = S['front'][2]
    for q in range(4):
        W, H = N * PX_RIB, 190 * PX_MM
        img = np.full((H + 30, W + 60, 3), 255, np.uint8)
        for k in range(N + 1):
            x = 50 + k * PX_RIB; cv2.line(img, (x, 0), (x, H), (200, 200, 200), 1)
            cv2.line(img, (x + PX_RIB // 2, 0), (x + PX_RIB // 2, H), (230, 230, 230), 1)
            if k < N: cv2.putText(img, str(q * N + k), (x + 25, H + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        for zz in range(0, 191, 10):
            cv2.putText(img, str(zz), (2, H - zz * PX_MM + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
        for v, col in (('front', (200, 80, 0)), ('v34', (0, 0, 220))):
            s, z, _ = S[v]; m = (s >= q * N) & (s < (q + 1) * N)
            for a, b in zip(s[m], z[m]):
                cv2.circle(img, (int(50 + (a - q * N) * PX_RIB), int(H - b * PX_MM)), 1, col, -1)
        cv2.imwrite(os.path.join(HERE, f'ribmap_q{q}.png'), img)
    print({v: len(S[v][0]) for v in S})
