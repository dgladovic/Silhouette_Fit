import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, os
d = np.load('e0_rows.npy'); rows, zl, rl, zr, rr = d.T
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
ax[0].scatter(zl, rl, s=10, label='left edge'); ax[0].scatter(zr, rr, s=10, label='right edge')
ax[0].axhspan(-0.75, 0.75, color='g', alpha=0.08); ax[0].axhline(0, c='k', lw=.6)
for z in (10, 20, 30): ax[0].axvline(z, c='gray', lw=.5, ls=':')
ax[0].set_xlabel('z of the model silhouette point (mm)'); ax[0].set_ylabel('3/4 residual mm (+ = model sticks out)'); ax[0].set_xlim(-2, 60); ax[0].legend()
ax[0].set_title('M11 E0: 3/4 residual vs z (z < 60)')
ax[1].plot(rows, rl, '.-', label='left'); ax[1].plot(rows, rr, '.-', label='right'); ax[1].axhline(0, c='k', lw=.6)
ax[1].axvspan(440, 590, color='orange', alpha=0.08); ax[1].set_xlabel('image row'); ax[1].set_title('residual vs image row (orange = rows that reach z < 35)'); ax[1].legend()
fig.tight_layout(); fig.savefig('residual_vs_z_E0.png', dpi=110)
