"""Rib drift measured from the drawing (2026-12-13). Front rows: line centres (drawing, and the model's own lines rendered the
same way) back-projected onto the model cross-section at that height, positions in equal-arc rib units c (absolute around the
lamp, in the model's twisting frame). Per cell (10 mm x 4 ribs): first-harmonic phase of c mod 1 (circular mean; a symmetric
groove pair at phi +- g/2 has its mean at phi). Map of drawn - model phase (ribs) = the shift the model needs there,
plus coherence R of the drawn lines (1 = lines lock to one rib phase, 0 = no structure)."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore')
os.environ.update(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1')
import icp_field as IF, rounded as RD, line_count as LC
from place_rule import coords, visible_lookup
V, D, th = IF.views()['front']; H, W = D['mask'].shape; zr = V['z_of_row'](np.arange(H))
SRC = sys.argv[1] if len(sys.argv) > 1 else 'icp_field_pen146.json'
if SRC == 'M14':
    Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, dict(g=0.3, hs=0.3, p=4.0, creases=('shoulder',), contours=False, M=8, sigma=0.06), V=V, phase=-0.125)
else:
    e = json.load(open(SRC)); Rr = RD.render(IF.SH, IF.ST, 'front', IF.cam, dict(IF.prof(e['g'], GW=np.array(e['GW'])), contours=os.environ.get('DM_CONT', '1') == '1'), V=V, teeth=IF.teeth(np.array(e['F']), 0.0))
ML = Rr['inner_img'].astype(bool)


def cen(row):
    idx = np.nonzero(row)[0]
    if not len(idx): return np.zeros(0)
    br = np.nonzero(np.diff(idx) > LC.GAP + 1)[0]; return 0.5 * (np.r_[idx[0], idx[br + 1]] + np.r_[idx[br], idx[-1]])


rec = {'d': [], 'm': []}
for r in range(0, H, 2):
    if not np.isfinite(zr[r]) or not 0 <= zr[r] < 190: continue
    cc = np.nonzero(D['mask'][r])[0]
    if len(cc) < 24: continue
    a, b = cc.min() + 6, cc.max() - 6; mid, hw = 0.5 * (a + b), 0.5 * (b - a); lo, hi = int(mid - 0.8 * hw), int(mid + 0.8 * hw)
    P, col, C = coords(float(zr[r])); C = {'arc': C['arc']}
    for key, img in (('d', D['dark']), ('m', ML)):
        x = lo + cen(img[r, lo:hi]); v = visible_lookup(P, col, C, x)['arc']
        rec[key] += [(zr[r], c) for c in v if np.isfinite(c)]
ZB = np.arange(0, 190, 10); UB = np.arange(0, 92, 4)
out = {}
for key in ('d', 'm'):
    a = np.array(rec[key]); zi = (a[:, 0] // 10).astype(int); ui = (a[:, 1] % 92 // 4).astype(int); ph = np.exp(2j * np.pi * (a[:, 1] % 1.0))
    M = np.full((len(ZB), len(UB)), np.nan + 0j); n = np.zeros((len(ZB), len(UB)))
    for i in range(len(ZB)):
        for j in range(len(UB)):
            m = (zi == i) & (ui == j); n[i, j] = m.sum()
            if m.sum() >= 15: M[i, j] = ph[m].mean()
    out[key] = (M, n)
Md, nd = out['d']; Mm, _ = out['m']
dphi = np.angle(Md / Mm) / (2 * np.pi)                     # drawn - model, ribs (-0.5..0.5)
R = np.abs(Md)
cols = [j for j in range(len(UB)) if np.isfinite(dphi[:, j]).sum() > 3]
print(f"source {SRC}: drawn - model phase per cell (ribs, x100); '.' = no data; columns = rib bins (4 ribs) around the lamp")
print("seg  " + ' '.join(f"{UB[j]:4d}" for j in cols) + "   | median  coherence R")
for i in range(len(ZB)):
    row = ' '.join('   .' if not np.isfinite(dphi[i, j]) else f"{dphi[i, j]*100:+4.0f}" for j in cols)
    med = np.nanmedian(dphi[i, cols]) if np.isfinite(dphi[i, cols]).any() else np.nan
    print(f"S{i+1:02d}  {row}   | {med*100:+5.0f}  {np.nanmedian(R[i, cols]):.2f}")
np.savez(f"drift_map_{os.path.basename(SRC).replace('.json','')}.npz", dphi=dphi, R=R, Md=Md, Mm=Mm, nd=nd)
