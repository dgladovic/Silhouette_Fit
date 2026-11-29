"""For E0: local section angle (0 = tip, 45 = valley, folded) that produces the front outline and the 3/4 outline at low z."""
import numpy as np
from common import *
sh = model.shape(P_E0)
def loc(P, z):
    a = np.degrees(np.arctan2(P[..., 1], P[..., 0])) - sh.twist(z)
    a = np.mod(a, 90.0); return np.minimum(a, 90 - a)
# front: per z the point with max |x| over all quarters
Z = np.arange(0, 41, 2.0)
Pq = G.points(sh, Z, ST, True).reshape(len(Z), -1, 2)
A = G.all_quarters(Pq)
for i, z in enumerate(Z):
    j = np.argmax(np.abs(A[i, :, 0]))
    print(f"front z={z:4.0f} local angle {loc(A[i, j], z):5.1f}  (|x| {abs(A[i,j,0]):.2f})")
P3 = SC.points3d(sh, ST, True)
uv = SC.project(P3, CAM_E0)
rows = np.round(uv[:, 1]).astype(int)
for side, sgn in (('L', 1), ('R', -1)):
    for r in V['rows'][V['rows'] >= 470]:
        m = np.nonzero(rows == r)[0]
        k = m[np.argmin(sgn * uv[m, 0])]
        z = P3[k, 2]
        print(f"3/4 {side} row {r} z={z:5.1f} local angle {loc(P3[k,:2], z):5.1f} r={np.hypot(*P3[k,:2]):.1f} r0={sh.r0(z):.1f}")
