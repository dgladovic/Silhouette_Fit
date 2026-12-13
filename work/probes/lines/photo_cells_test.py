import json, numpy as np, warnings
warnings.filterwarnings('ignore')
import photo_view as PV
e = json.load(open('icp_field_pen146.json')); F, GW, g = np.array(e['F']), np.array(e['GW']), e['g']
def cellmap(w, du=4, dz=10):
    iu = (w[:, 0] % 92 // du).astype(int); iz = (w[:, 1] // dz).astype(int); C = {}
    for a, b, o, amp in zip(iu, iz, w[:, 2], w[:, 3]): C.setdefault((a, b), []).append(amp * np.exp(2j * np.pi * o))
    return {k: (np.angle(np.sum(v)) / (2 * np.pi), np.abs(np.sum(v)) / np.sum(np.abs(v)), len(v)) for k, v in C.items() if len(v) >= 8}
for sh in (0.0, 0.2, -0.2):
    w = PV.windows(PV.render(F + sh, GW, g)); cm = cellmap(w)
    R = np.array([v[1] for v in cm.values()]); ph = np.array([v[0] for v in cm.values()])
    good = R > 0.5
    print(f"shift {sh:+.1f}: cells {len(cm)}, coherent (R>0.5) {good.mean()*100:.0f} %, median R {np.median(R):.2f}, "
          f"circ-mean offset of coherent cells {np.angle(np.mean(np.exp(2j*np.pi*ph[good])))/(2*np.pi):+.3f}, mean |off| {np.mean(np.abs(ph[good])):.3f}")
