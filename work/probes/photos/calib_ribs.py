"""Camera refinement with the ribs (2026-12-13): starting from camera_2.json (silhouette fit), adjust az, el, scale, cx, cy, invD
to minimise the photo - model rib phase offset (photo_view.score_cells, M14 layout = F 0) while keeping the silhouette error
<= 0.9 mm (penalty). If the offsets become small and even, the photo agrees with the model twist and the earlier drift field
was calibration; if structure remains, it is geometry. Writes camera_2_ribs.json."""
import os, sys, json, time, numpy as np, warnings
warnings.filterwarnings('ignore')
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lines'))
import calib3 as C3, photo_view as PV
e = json.load(open(os.path.join(HERE, '..', 'lines', 'icp_field_pen146.json')))
F0 = np.zeros_like(np.array(e['F'])); GW0 = np.full_like(np.array(e['GW']), e['g'])
cam0 = list(PV.cam); zm = (C3.Z >= 3) & (C3.Z <= 187); SC = np.array([1.0, 1.0, 0.05, 5.0, 5.0, 2e-4]); t0 = time.time(); log = []


def f(x):
    cam = list(np.array(cam0[:6]) + x * SC) + [cam0[6]]
    PV.cam[:] = cam
    sil = np.abs(C3.resid(cam[:6], cam[6], zm)).mean() / cam[2]
    try: s = PV.score_cells(F0, GW0, e['g'])
    except Exception: return 1.0
    val = s['mean_abs'] + 0.2 * max(0.0, sil - 0.9)
    log.append((val, s['mean_abs'], s['phase_ok'], sil, cam))
    if len(log) % 10 == 0: print(f"  eval {len(log)}: best {min(l[0] for l in log):.3f}  ({time.time()-t0:.0f} s)", flush=True)
    return val


r = minimize(f, np.zeros(6), method='Nelder-Mead', options=dict(maxfev=int(os.environ.get('NFEV', 160)), xatol=0.05, fatol=0.002, initial_simplex=np.vstack([np.zeros(6), np.eye(6) * 1.5])))
best = min(log, key=lambda l: l[0]); val, mabs, ok, sil, cam = best
print(f"start: mean |off| {log[0][1]:.3f}  ok {log[0][2]:.0f} %  silhouette {log[0][3]:.2f} mm")
print(f"BEST : mean |off| {mabs:.3f}  ok {ok:.0f} %  silhouette {sil:.2f} mm  cam {np.round(cam, 4).tolist()}")
PV.cam[:] = cam; s = PV.score_cells(F0, GW0, e['g'])
print("per seg |off|: " + ' '.join('--' if v is None else f"{v:.2f}" for v in s['seg']))
json.dump(dict(photo='reference/2.webp', cam=list(map(float, cam)), mean_abs_offset=mabs, phase_ok=ok, silhouette_mm=sil, from_cam=cam0),
          open(os.path.join(HERE, 'camera_2_ribs.json'), 'w'), indent=1)
