"""Which contours are drawn, by surface FACING (base surface normal . view, 1 head-on, 0 grazing) at the occluding rib,
and hidden jump J. Front + 3/4."""
import os, sys, json, numpy as np, warnings, cv2
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, contour_rule as CR
K = RD.K; e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
vd = CR.views_data('icp_field_pen146.json')
for view in ('front', 'v34'):
    V, D, th, Rr, cr, outl, (yy, xx, J, pos) = vd[view]
    P, _, _, R = RD.surface(IF.SH, IF.ST, IF.prof(g, GW=GW), IF.Z, 0.0, IF.teeth(F, e['d34'] if view == 'v34' else 0.0))
    fc = RD.facing(P, V, view, IF.cam)                          # (nz, R)
    # occluder at the contour pixel = the nearer surface: take the K block, the sample with the smaller depth is unknown ->
    # use both sides' facing and keep the larger (the front surface faces more), z from zbuf
    sb = Rr['sbuf']; zb = Rr['zbuf']; FA = np.empty(len(yy))
    for i, (y, x) in enumerate(zip(yy, xx)):
        bs = sb[y * K:(y + 1) * K + K, max(x * K - K, 0):x * K + 2 * K]; bz = zb[y * K:(y + 1) * K + K, max(x * K - K, 0):x * K + 2 * K]
        m = np.isfinite(bs) & np.isfinite(bz)
        if not m.any(): FA[i] = np.nan; continue
        zi = np.clip(np.round(bz[m] / IF.Z[1]).astype(int), 0, len(IF.Z) - 1); ri = np.floor(bs[m]).astype(int) % R
        FA[i] = np.nanmax(fc[zi, ri])
    ddr = cv2.distanceTransform((~D['dark']).astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
    dcr = cv2.distanceTransform((~cr).astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
    iso = dcr[yy, xx] > 0.7; dr = ddr[yy, xx] <= th
    Fe = [-1, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01]; Je = [0, 0.5, 0.75, 1.0, 100]
    print(f"\n{view}: isolated contour px drawn % (n), rows = facing, cols = hidden jump")
    for a, b in zip(Fe[:-1], Fe[1:]):
        s = f"  facing {a:4.1f}-{b:4.2f}: "
        for c0, c1 in zip(Je[:-1], Je[1:]):
            m = iso & (FA >= a) & (FA < b) & (J >= c0) & (J < c1)
            s += f"{dr[m].mean()*100:4.0f} ({m.sum():5d}) " if m.sum() > 20 else "    --       "
        print(s)
    np.save(f'contour_facing_{view}.npy', FA)
