"""Rib count / spacing in the photo without line detection: per image row, photo brightness resampled as a function of the
model surface coordinate s (M14 layout, rendered through the photo camera; visible, no jumps), detrended; periodogram over
frequency f (cycles per model rib). f* = 1.00 -> same rib count and spacing as the model (92); the phase at f = 1 gives the
groove position relative to the model (photo - model, in ribs; grooves = brightness minima)."""
import os, sys, json, numpy as np, cv2, warnings
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import photo_check as PC
from scipy.ndimage import gaussian_filter1d
F = np.linspace(0.5, 2.5, 401)
for name in ('M14', 'M15b'):
    Rr = PC.render(name); K = PC.K; zb = Rr['zbuf'][::K, ::K]; sb = Rr['sbuf'][::K, ::K].astype(float)
    g = PC.gray.astype(float); seg = {j: [] for j in range(19)}; ph = {j: [] for j in range(19)}
    for r in range(0, g.shape[0], 3):
        c = np.nonzero(np.isfinite(sb[r]))[0]
        if len(c) < 100: continue
        lo, hi = c.min() + 25, c.max() - 25; mid, hw = (lo + hi) // 2, (hi - lo) // 2; lo, hi = mid - int(0.6 * hw), mid + int(0.6 * hw)
        s = sb[r, lo:hi]; v = g[r, lo:hi]; z = np.nanmedian(zb[r, lo:hi])
        if not (np.isfinite(z) and 0 <= z < 190): continue
        ok = np.isfinite(s)
        if ok.sum() < 60: continue
        su = np.unwrap(s[ok] * 2 * np.pi / 92) * 92 / (2 * np.pi)
        ds = np.diff(su)
        if np.any(np.abs(ds) > 0.8): continue                         # occlusion jump in this row -> skip
        o = np.argsort(su); su, vv = su[o], v[ok][o]
        if su[-1] - su[0] < 4: continue
        grid = np.arange(su[0], su[-1], 0.02); vi = np.interp(grid, su, vv)
        vi = vi - gaussian_filter1d(vi, 75)                           # remove shading (scale 1.5 ribs)
        P = np.abs(np.exp(-2j * np.pi * F[:, None] * grid[None, :]) @ vi) ** 2
        seg[int(z // 10)].append(P / P.max())
        c1 = np.exp(-2j * np.pi * grid) @ vi                          # f = 1 component; minimum (groove) phase
        ph[int(z // 10)].append(c1)
    print(f"\n{name}: seg  peak f (cycles / model rib)  power at f=1 rel. to peak   groove phase photo-model (ribs)  R  rows")
    for j in range(19):
        if not seg[j]: print(f"  S{j+1:02d}  --"); continue
        Pm = np.mean(seg[j], 0); k = int(np.argmax(Pm)); i1 = int(np.argmin(np.abs(F - 1)))
        c = np.array(ph[j]); cn = c / np.abs(c); m = cn.mean()
        gph = ((np.angle(m) / (2 * np.pi) + 0.5) + 0.5) % 1 - 0.5        # brightness max at angle -> groove (min) half a period away
        print(f"  S{j+1:02d}  {F[k]:.2f}                        {Pm[i1] / Pm[k]:.2f}                         {gph:+.3f}                      {abs(m):.2f}  {len(seg[j])}")
