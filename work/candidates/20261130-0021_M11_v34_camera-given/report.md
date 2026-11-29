# M11 3/4 rim candidate `camera-given`

shape = M11 E0 unchanged (orient too); camera = the one found by the soft_l1 joint fit (orient run, camera + orient free, orient moved only 0.02 deg and is dropped), then the standard score.fit_camera polish (camera start: 20261130-0012_M11_v34_orient)

3/4 used in the fit: **False** (only the camera is fitted to the 3/4 drawing (as in every evaluation); shape unchanged -> 3/4 still held out for the shape)  
front 18 -> 18/19, 3/4 16 -> 19/19, rib mean 0.280 -> 0.280, 3/4 mean 0.565 -> 0.346, outline max 0.41 -> 0.41  
constraints: OK · fit {'cost': None, 'camera_source': '../../candidates/20261130-0012_M11_v34_orient/candidate.json'} · 3.1 s  
regressions: none

| Seg | front | sil_max | sil_bias | rib_mean | within1 | v34_mean | 3/4 |
|---|---|---|---|---|---|---|---|
| S01 | P->P | 0.41 -> 0.41 | 0.18 -> 0.18 | 0.13 -> 0.13 | 100 -> 100 | 1.62 -> 0.61 | F->P |
| S02 | P->P | 0.08 -> 0.08 | 0.04 -> 0.04 | 0.15 -> 0.15 | 100 -> 100 | 1.02 -> 0.41 | F->P |
| S03 | P->P | 0.13 -> 0.13 | 0.09 -> 0.09 | 0.12 -> 0.12 | 100 -> 100 | 1.04 -> 0.47 | F->P |
| S04 | P->P | 0.11 -> 0.11 | 0.01 -> 0.01 | 0.19 -> 0.19 | 100 -> 100 | 0.49 -> 0.48 | P->P |
| S05 | P->P | 0.20 -> 0.20 | -0.13 -> -0.13 | 0.24 -> 0.24 | 100 -> 100 | 0.31 -> 0.31 | P->P |
| S06 | P->P | 0.15 -> 0.15 | 0.07 -> 0.07 | 0.28 -> 0.28 | 100 -> 100 | 0.26 -> 0.36 | P->P |
| S07 | P->P | 0.19 -> 0.19 | -0.08 -> -0.08 | 0.27 -> 0.27 | 92 -> 92 | 0.35 -> 0.38 | P->P |
| S08 | P->P | 0.18 -> 0.18 | 0.08 -> 0.08 | 0.36 -> 0.36 | 90 -> 90 | 0.25 -> 0.29 | P->P |
| S09 | P->P | 0.34 -> 0.34 | -0.14 -> -0.14 | 0.43 -> 0.43 | 88 -> 88 | 0.29 -> 0.18 | P->P |
| S10 | F->F | 0.34 -> 0.34 | -0.07 -> -0.07 | 0.52 -> 0.52 | 78 -> 78 | 0.40 -> 0.17 | P->P |
| S11 | P->P | 0.24 -> 0.24 | -0.08 -> -0.08 | 0.49 -> 0.49 | 88 -> 88 | 0.49 -> 0.29 | P->P |
| S12 | P->P | 0.22 -> 0.22 | 0.13 -> 0.13 | 0.47 -> 0.47 | 86 -> 86 | 0.38 -> 0.24 | P->P |
| S13 | P->P | 0.18 -> 0.18 | -0.06 -> -0.06 | 0.41 -> 0.41 | 89 -> 89 | 0.48 -> 0.26 | P->P |
| S14 | P->P | 0.16 -> 0.16 | 0.08 -> 0.08 | 0.31 -> 0.31 | 100 -> 100 | 0.34 -> 0.38 | P->P |
| S15 | P->P | 0.16 -> 0.16 | -0.05 -> -0.05 | 0.23 -> 0.23 | 100 -> 100 | 0.51 -> 0.42 | P->P |
| S16 | P->P | 0.11 -> 0.11 | -0.01 -> -0.01 | 0.27 -> 0.27 | 100 -> 100 | 0.47 -> 0.31 | P->P |
| S17 | P->P | 0.11 -> 0.11 | 0.07 -> 0.07 | 0.25 -> 0.25 | 100 -> 100 | 0.16 -> 0.26 | P->P |
| S18 | P->P | 0.22 -> 0.22 | 0.15 -> 0.15 | 0.26 -> 0.26 | 100 -> 100 | 0.27 -> 0.12 | P->P |
| S19 | P->P | 0.24 -> 0.24 | 0.05 -> 0.05 | 0.33 -> 0.33 | 100 -> 100 | 0.74 -> 0.33 | P->P |

## Parameters changed (old -> new)

- local bumps: {}
- camera: [59.98642, 21.82222, 2.59167, 342.68244, 535.5528, 0.00056, 1.0] -> [61.00074, 21.88873, 2.58703, 342.95495, 533.5922, 0.00064, 1.0]

Excluded checkpoints: the kernel's standard set (tracer spread > 1 mm, manual cut x0 40.6 above z 68); 3/4 rows 44-586 (ROW_CUT 590).

Command: `cd work/probes/v34_rim && CAM0=..\..\candidates\20261130-0012_M11_v34_orient\candidate.json MAXNFEV=60 python run_cand.py camera-given`
## Diagnosis (work/probes/v34_rim/)
- S01-S03 fail because the E0 camera is a stuck camera fit, not because of the shape. All rim residuals were positive
  (model sticks out): right edge +1..+3 mm at z 0-9 (the tip on the rim ellipse, where the edge is nearly horizontal, so
  a 1-2 px row offset gives 1-3 mm column error), left edge +1.5..+2.4 mm on the lower-left lobe flank (local angle
  15-24 deg, z 0-34). The foot is not involved (rows <= 586 < ROW_CUT 590, foot columns 245-445).
- score.fit_camera uses diff_step 1e-4; the 3/4 residual is piecewise constant in the camera (rows rounded), so the
  fitter stops at its start (from 36 starts it never left the start basin; refit of the saved camera = no change).
  With coarse steps the camera moves az 59.99 -> 61.0 deg, cy 535.55 -> 533.59 px, invD 5.6e-4 -> 6.4e-4: S01-S03 pass,
  S19 0.74 -> 0.33.
- Front is camera-independent, so it is identical (18/19). The shape is unchanged, so no Fusion re-check is needed;
  only the saved camera in E0_fit/params.json would change.
- Suggested kernel follow-up (not done here, models/ is off limits): fit_camera with stages diff_step 1e-2 -> 1e-3 and a
  few azimuth starts; that changes every model's 3/4 score -> rescore all models (kernel v5).
