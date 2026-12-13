"""Zoomed crops for traced_check.py: drawn line (traced) vs M14 and M16 rib through the same rim point, upper half.
python work/probes/lines/traced_zoom.py  -> traced_check_zoom.png (runs traced_check.py first)"""
import runpy, sys, os, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
g = runpy.run_path('work/probes/lines/traced_check.py', run_name='tc')
res, mc, img, col, ribs = g['res'], g['mc'], g['img'], g['col'], g['ribs']
out = sys.argv[1] if len(sys.argv) > 1 else 'work/probes/lines/traced_check_zoom.png'
wins = [(-30.68, 95, 150), (-19.92, 100, 155), (-49.38, 110, 165), (-59.92, 130, 185)]
fig, axs = plt.subplots(1, len(wins), figsize=(6 * len(wins), 9))
for ax, (x0, za, zb) in zip(axs, wins):
    i = int(np.argmin([abs(r['x0'] - x0) for r in res['M14']]))
    r14, r16 = res['M14'][i], res['M16'][i]
    m = (r14['z'] >= za) & (r14['z'] <= zb)
    xs = np.r_[r14['xd'][m], r14['xm'][m], r16['xm'][m]]
    ca, cb = col(xs.min() - 5), col(xs.max() + 5)
    ra, rb = mc.z_to_row(zb), mc.z_to_row(za)
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
    ax.plot(col(r14['xd'][m]), mc.z_to_row(r14['z'][m]), 'o', ms=3, mfc='none', color='lime', label='traced drawn line')
    ax.plot(col(r14['xm'][m]), mc.z_to_row(r14['z'][m]), '-', lw=1.2, color='tab:blue', label='M14 rib (same rim point)')
    ax.plot(col(r16['xm'][m]), mc.z_to_row(r16['z'][m]), '-', lw=1.2, color='tab:red', label='M16 rib (same rim point)')
    ax.set_xlim(ca, cb); ax.set_ylim(rb, ra)
    ax.set_title(f'rib x0 {x0} mm, z {za}-{zb} mm'); ax.legend(loc='lower left', fontsize=8)
plt.tight_layout(); plt.savefig(out, dpi=100)
print('saved', out)
