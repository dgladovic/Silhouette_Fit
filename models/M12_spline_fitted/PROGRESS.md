# M12_spline_fitted — progress

## Status  (overwrite this block only)
- State: E0-E6 done, summary written (kernel v4); not yet verified by fit-verifier / judge
- Best E0 (as built): front 19/19, 3/4 10/19, ribs 0.226 mm, cost 26.6, 25 params (incl. orient), kernel v4
- Next: fit-verifier on E0; optional follow-up: fewer free r_mults or a joint front + 3/4 fit to keep the front gain without the 3/4 loss

## Log  (append only, newest at the bottom)

### 2026-11-29 23:14 — model created (kernel v4)
- purpose: control experiment for M11 (M11 found its gain over M03 comes mostly from fitting the base): M03 exactly, but with the custom spline base fitted
- model.py: copy of M03 (7-point 2D Bezier (r,z)(t), cubic twist at Bezier t, M03 penalty + constraints) + base bases.custom_spline(r_mults, phi_inc), one shape for the whole height
- base parameters: r_mults[1..9] free (bounds 0.55..1.05), r_mults[0] = 1.0 fixed (tip = r0), phi_inc fixed at the user values (bases.PHI_INC = ../BaseScript phi_increments_deg; control points at 0, 4.06, 10.96, 16.69, 21.71, 24.39, 28.49, 31.60, 39.30, 45.00 deg)
- parameters: 15 (M03) + 9 (r_mults) = 24 model params + orient_deg (kernel v3) = 25. NOTE: the task said 24 = M11; M11 is 23 + orient = 24, so M12 has one parameter more than M11
- settings: M03 (N 23, H 2.0, angle_half, 30 sections bezier_t), from ../FulLTextureLamp
- start: M03 E0 fit values (models/M03_spline_bez2d/E0_fit/params.json [:15], without its orient -1.33; the kernel appends orient = 0) + user r_mults (bases.R_MULTS)
- penalty: M03 z-order + SMOOTH_W k x second_diff(r_mults incl. the fixed 1.0) (8 residuals, start sum of squares 0.016)
- constraints: M03 + base single-valued (theta along the B-spline strictly increasing) + max rho <= 1.001 (user base: max 1.0000134 at 89.76 deg)
- cache: bases.custom_spline caches every r_mults key; model.base() clears that dict above 3000 entries (cache only, no kernel file change). New key 0.7 ms; fit residual 16 ms
- check: P0 radius/twist + M03 orient -1.33 with the M03 camera reproduces M03 exactly (front 15/19, 3/4 14/19, ribs 0.402, outline max 0.76, 3/4 mean 0.743)
- start P0 (orient 0, exact, own camera fit): front 3/19, 3/4 16/19, ribs 0.67, outline max 1.31; r0 40-130 mm OK, twist 0 -> 89.7 deg, rho(0) = 1, max rho 1.00001
- MODEL.md: definition + hypothesis written before E0

### 2026-11-29 23:18 — E0 fit (kernel v4)
- start (as built): front 3/19, 3/4 16/19, ribs 0.67 mm
- result (as built): front 19/19, 3/4 5/19, outline max 0.47, ribs 0.19 mm / 100 %, 3/4 mean 0.95
- exact curves: front 19/19, 3/4 5/19
- 25 params, 198.9 s, nfev 15, cap hit [False, False, False], constraints ['tip not the outermost point (max rho 1.0221)']
- multi-start (cost per start): own start (P0) 17.7, pool:M01_E0 17.8, pool:M05_E0 17.2, pool:M02_X1c 21.1, pool:M01_E0v2 17.8, pool:M02_E0v2 26.2, pool:M03_E0v2 24.5, pool:M04_E0v2 17.7, pool:M05_E0v2 17.4, pool:M06_E0v2 17.5, pool:M07_E0v2 17.2, pool:M08_E0v2 17.3, pool:M09_E0v2 17.2, pool:M10_E0v2 17.6 -> best: pool:M05_E0
- Fusion script: models\M12_spline_fitted\fusion\M12\M12.py
- command: python models/M12_spline_fitted/E0_fit/run.py

### 2026-11-29 23:18 — model.py change 1: soft tip constraint (max rho) in penalty (kernel v4)
- first E0 (files kept in work_run1/): cost 17.2 (best start pool:M05_E0, all 14 starts 17.2-26.2), front 19/19, 3/4 5/19, ribs 0.19 mm / 100 %, outline max 0.47, 3/4 mean 0.95; constraint FAILED: max rho 1.0221
- fitted r_mults (0..45 deg): 1, 1.050 (upper bound), 0.984, 0.998, 0.848, 0.858, 0.755, 0.772, 0.640, 0.707 (user 1, 1.003, 0.985, 0.929, 0.862, 0.807, 0.741, 0.713, 0.684, 0.681): rm1 at its bound, a zigzag at 21-45 deg
- base: +0.02..+0.03 fatter at 5-30 deg, bulge max rho 1.022 at 4.2 deg (tip moved off 0 deg), r0 P0.r 81.3 -> 79.0; the base trades fatness against r0 and reshapes the projected rib x positions -> front ribs overfitted, held-out 3/4 lost 9 segments
- change: penalty(p) gets one more residual TIP_W x max(0, max rho - 1.0005), TIP_W = 1000 (1.022 -> residual 21.6). Old: no tip term (constraint only checked after the fit). Why: the spec constraint rho(0) = 1 outermost (max rho <= 1.001) must hold for the fitted result; a post-hoc check cannot steer the fit
- bounds (0.55..1.05), smoothness weight (SMOOTH_W k) and start unchanged (the protocol weight is kept; the zigzag second differences cost only ~0.05 in the objective)
- next: re-run E0

### 2026-11-29 23:22 — E0 fit (kernel v4)
- start (as built): front 3/19, 3/4 16/19, ribs 0.67 mm
- result (as built): front 19/19, 3/4 14/19, outline max 0.32, ribs 0.23 mm / 97 %, 3/4 mean 0.66
- exact curves: front 19/19, 3/4 14/19
- 25 params, 191.3 s, nfev 15, cap hit [False, False, False], constraints ['tip not the outermost point (max rho 1.0014)']
- multi-start (cost per start): own start (P0) 26.4, pool:M01_E0 28.1, pool:M05_E0 25.9, pool:M02_X1c 34.3, pool:M01_E0v2 28.0, pool:M02_E0v2 29.4, pool:M03_E0v2 32.5, pool:M04_E0v2 28.5, pool:M05_E0v2 25.8, pool:M06_E0v2 27.8, pool:M07_E0v2 25.8, pool:M08_E0v2 25.8, pool:M09_E0v2 27.9, pool:M10_E0v2 26.4 -> best: pool:M08_E0v2
- Fusion script: models\M12_spline_fitted\fusion\M12\M12.py
- command: python models/M12_spline_fitted/E0_fit/run.py

### 2026-11-29 23:22 — model.py change 2: tighter tip penalty (kernel v4)
- second E0 (with change 1; files kept in work_run2/): cost 25.8 (best start pool:M08_E0v2; 14 starts 25.8-34.3), front 19/19, 3/4 14/19, outline max 0.32, ribs 0.23 mm / 97 %, 3/4 mean 0.66; constraint still FAILED: max rho 1.0014 (> 1.001); rm1 = 1.007
- change: TIP_TOL 1.0005 -> 1.0, TIP_W 1000 -> 3000 (max rho 1.001 now costs a residual of 3.0; the user base 1.0000134 costs 0.04). Why: with a 0.0005 dead zone and weight 1000 the fit sat just above the 1.001 limit (residual 0.9)
- next: re-run E0

### 2026-11-29 23:25 — E0 fit (kernel v4)
- start (as built): front 3/19, 3/4 16/19, ribs 0.67 mm
- result (as built): front 19/19, 3/4 10/19, outline max 0.36, ribs 0.23 mm / 97 %, 3/4 mean 0.82
- exact curves: front 19/19, 3/4 10/19
- 25 params, 184.4 s, nfev 16, cap hit [False, False, False], constraints OK
- multi-start (cost per start): own start (P0) 26.8, pool:M01_E0 28.1, pool:M05_E0 26.6, pool:M02_X1c 36.7, pool:M01_E0v2 27.9, pool:M02_E0v2 35.5, pool:M03_E0v2 30.5, pool:M04_E0v2 28.2, pool:M05_E0v2 26.9, pool:M06_E0v2 28.0, pool:M07_E0v2 28.1, pool:M08_E0v2 26.7, pool:M09_E0v2 28.6, pool:M10_E0v2 26.8 -> best: pool:M05_E0
- Fusion script: models\M12_spline_fitted\fusion\M12\M12.py
- command: python models/M12_spline_fitted/E0_fit/run.py

### 2026-11-29 23:25 — E0 accepted (third fit, after change 2) (kernel v4)
- constraints OK (max rho 1.0042 is r_mult 2 at 10.96 deg; spline max rho < 1.001 checked by constraints()), shape sane on both overlays
- result: front 19/19, 3/4 10/19 (fails S01-S03 rim as every model, and S13, S15-S19 at 0.8-1.2 mm), cost 26.6 (M11 35.9, M03 68.0)
- the held-out 3/4 is sensitive to the tip term: run 2 (max rho 1.0014, constraint failed) had 14/19, run 3 (max rho <= 1.001) 10/19; run 1 (max rho 1.022) 5/19. Front is 19/19 in all three
- no further model.py changes: the remaining 3/4 loss is what the model does with the protocol objective (front only); tuning against the held-out 3/4 would be fitting to it
- next: E1-E6

### 2026-11-29 23:25 — E1 triangle count (kernel v4)
- N=12: front 5/19, 3/4 4/19, outline max 1.49, ribs 0.23 mm (97 %), 3/4 mean 0.93; Δ outline bias mean -0.61 (range -1.48..+0.00), Δ rib mean +0.00 mm
- N=16: front 14/19, 3/4 7/19, outline max 0.93, ribs 0.23 mm (97 %), 3/4 mean 0.86; Δ outline bias mean -0.25 (range -0.61..+0.00), Δ rib mean +0.00 mm
- N=22: front 19/19, 3/4 11/19, outline max 0.35, ribs 0.23 mm (97 %), 3/4 mean 0.79; Δ outline bias mean -0.02 (range -0.13..+0.04), Δ rib mean +0.00 mm
- N=23 (own): front 19/19, 3/4 10/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.82; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- N=30: front 17/19, 3/4 9/19, outline max 0.50, ribs 0.23 mm (97 %), 3/4 mean 0.85; Δ outline bias mean +0.10 (range +0.00..+0.24), Δ rib mean +0.00 mm
- N=45: front 13/19, 3/4 7/19, outline max 0.58, ribs 0.23 mm (97 %), 3/4 mean 0.88; Δ outline bias mean +0.18 (range +0.00..+0.42), Δ rib mean +0.00 mm
- command: python models/M12_spline_fitted/E1_tri_count/run.py

### 2026-11-29 23:25 — E2 triangle width (fill) x placement (kernel v4)
- arc f=0.5: front 14/19, 3/4 8/19, outline max 0.55, ribs 0.23 mm (97 %), 3/4 mean 0.90; Δ outline bias mean +0.15 (range -0.05..+0.38), Δ rib mean -0.00 mm
- arc f=0.7: front 14/19, 3/4 8/19, outline max 0.49, ribs 0.23 mm (97 %), 3/4 mean 0.89; Δ outline bias mean +0.11 (range -0.07..+0.32), Δ rib mean -0.00 mm
- arc f=0.85: front 18/19, 3/4 9/19, outline max 0.43, ribs 0.23 mm (97 %), 3/4 mean 0.88; Δ outline bias mean +0.07 (range -0.08..+0.26), Δ rib mean -0.00 mm
- arc f=1.0: front 19/19, 3/4 9/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.87; Δ outline bias mean +0.03 (range -0.11..+0.19), Δ rib mean -0.00 mm
- angle_half f=0.5: front 14/19, 3/4 8/19, outline max 0.58, ribs 0.23 mm (97 %), 3/4 mean 0.86; Δ outline bias mean +0.14 (range +0.00..+0.25), Δ rib mean +0.00 mm
- angle_half f=0.7: front 17/19, 3/4 10/19, outline max 0.51, ribs 0.23 mm (97 %), 3/4 mean 0.85; Δ outline bias mean +0.09 (range +0.00..+0.17), Δ rib mean +0.00 mm
- angle_half f=0.85: front 18/19, 3/4 10/19, outline max 0.44, ribs 0.23 mm (97 %), 3/4 mean 0.84; Δ outline bias mean +0.05 (range +0.00..+0.09), Δ rib mean +0.00 mm
- angle_half f=1.0 (own): front 19/19, 3/4 10/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.82; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- command: python models/M12_spline_fitted/E2_tri_width/run.py

### 2026-11-29 23:25 — E3 triangle height (kernel v4)
- H=1.5: front 1/19, 3/4 5/19, outline max 0.79, ribs 0.23 mm (97 %), 3/4 mean 0.89; Δ outline bias mean -0.50 (range -0.50..-0.50), Δ rib mean +0.00 mm
- H=2.0 (own): front 19/19, 3/4 10/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.82; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- H=3.0: front 0/19, 3/4 4/19, outline max 1.36, ribs 0.23 mm (97 %), 3/4 mean 1.42; Δ outline bias mean +1.00 (range +0.99..+1.00), Δ rib mean +0.00 mm
- H=4.0: front 0/19, 3/4 0/19, outline max 2.36, ribs 0.23 mm (97 %), 3/4 mean 2.43; Δ outline bias mean +2.00 (range +1.98..+2.00), Δ rib mean +0.00 mm
- H=5.0: front 0/19, 3/4 0/19, outline max 3.36, ribs 0.23 mm (97 %), 3/4 mean 3.56; Δ outline bias mean +2.99 (range +2.98..+3.00), Δ rib mean +0.00 mm
- command: python models/M12_spline_fitted/E3_tri_height/run.py

### 2026-11-29 23:25 — E4 twist (a: scale whole curve, b: 1-knot bumps) (kernel v4)
- twist x0.94: front 4/19, 3/4 6/19, outline max 2.69, ribs 2.04 mm (40 %), 3/4 mean 1.67; Δ outline bias mean -0.24 (range -2.44..+1.90), Δ rib mean +2.29 mm
- twist x0.97: front 6/19, 3/4 6/19, outline max 1.53, ribs 1.05 mm (54 %), 3/4 mean 1.27; Δ outline bias mean -0.11 (range -1.18..+0.97), Δ rib mean +1.06 mm
- twist x1.0: front 19/19, 3/4 10/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.82; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- twist x1.03: front 6/19, 3/4 14/19, outline max 1.38, ribs 0.96 mm (59 %), 3/4 mean 0.77; Δ outline bias mean +0.11 (range -1.01..+1.11), Δ rib mean +0.94 mm
- twist x1.06: front 4/19, 3/4 8/19, outline max 2.38, ribs 1.90 mm (43 %), 3/4 mean 1.20; Δ outline bias mean +0.21 (range -1.76..+2.14), Δ rib mean +2.10 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 °
- command: python models/M12_spline_fitted/E4_twist/run.py

### 2026-11-29 23:25 — E5 radius (a: offset whole curve, b: 1-knot bumps) (kernel v4)
- r0 -2 mm: front 0/19, 3/4 0/19, outline max 2.22, ribs 1.07 mm (53 %), 3/4 mean 1.70; Δ outline bias mean -1.91 (range -2.00..-1.67), Δ rib mean +1.06 mm
- r0 -1 mm: front 0/19, 3/4 2/19, outline max 1.22, ribs 0.60 mm (82 %), 3/4 mean 1.07; Δ outline bias mean -0.96 (range -1.00..-0.84), Δ rib mean +0.48 mm
- r0 +0 mm: front 19/19, 3/4 10/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.82; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- r0 +1 mm: front 0/19, 3/4 4/19, outline max 1.30, ribs 0.50 mm (85 %), 3/4 mean 1.31; Δ outline bias mean +0.96 (range +0.84..+1.00), Δ rib mean +0.35 mm
- r0 +2 mm: front 0/19, 3/4 0/19, outline max 2.24, ribs 0.95 mm (58 %), 3/4 mean 2.21; Δ outline bias mean +1.91 (range +1.67..+2.00), Δ rib mean +0.92 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 mm
- command: python models/M12_spline_fitted/E5_radius/run.py

### 2026-11-29 23:26 — E6 sections (count x placement) (kernel v4)
- uniform_z n=8: loft deviation from exact max 0.36 / mean 0.075 mm; front 18/19, 3/4 10/19
- uniform_z n=11: loft deviation from exact max 0.10 / mean 0.015 mm; front 19/19, 3/4 10/19
- uniform_z n=15: loft deviation from exact max 0.02 / mean 0.003 mm; front 19/19, 3/4 10/19
- uniform_z n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 10/19
- uniform_z n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 10/19
- uniform_z n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 10/19
- adaptive n=8: loft deviation from exact max 0.24 / mean 0.053 mm; front 19/19, 3/4 10/19
- adaptive n=11: loft deviation from exact max 0.10 / mean 0.016 mm; front 19/19, 3/4 10/19
- adaptive n=15: loft deviation from exact max 0.03 / mean 0.003 mm; front 19/19, 3/4 10/19
- adaptive n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 10/19
- adaptive n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 10/19
- adaptive n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 10/19
- bezier_t n=8: loft deviation from exact max 0.32 / mean 0.061 mm; front 19/19, 3/4 10/19
- bezier_t n=11: loft deviation from exact max 0.09 / mean 0.019 mm; front 19/19, 3/4 10/19
- bezier_t n=15: loft deviation from exact max 0.03 / mean 0.004 mm; front 19/19, 3/4 10/19
- bezier_t n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 10/19
- bezier_t n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 10/19
- bezier_t n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 10/19
- knots10 n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 10/19
- own sections: {'mode': 'bezier_t', 'count': 30}
- loft simulator accuracy vs Fusion (Gate B): ±0.5 mm below 15 sections, ≤0.13 mm at 15+
- command: python models/M12_spline_fitted/E6_sections/run.py

### 2026-11-29 23:27 — summary + conclusions (kernel v4)
- write_summary -> summary.json: buildable True (loft gate 0.0003 mm), locality 0.42 (twist 0.42 / radius 0.42), smoothness score 1.0, constraints OK
- compare_M03_M11.py (new, in this folder) -> compare_M03_M11.md/.json: M03 15/14, ribs 0.402, cost 68.0 | M11 18/16, 0.280, 35.9 | M12 19/10, 0.226, 26.6; waist ribs x0 +0.1 / +20.0 (S09-S11): M03 2.02/1.68, M11 1.63/1.06, M12 0.99/0.97
- fitted r_mults vs user: +0.019 at 11 deg, +0.027 at 28.5 deg, -0.039 at 45 deg; vs M11 base (z 95) max |drho| 0.014
- twist at z 170/190: M12 82.9/88.4 vs M11 84.1/89.7 deg; r0 0.5-1 mm smaller; E4 twist x1.03 gives 3/4 14/19 -> base-twist trade in the front view, 3/4 top (S13, S15-S19) fails
- verdict: on the front, fitting the custom spline reaches and beats M11; on the held-out 3/4 it does not (10 vs 16/19); the M11 base works as a restriction that generalises
- note: param count 25 incl. orient (M11 24 incl. orient); the task assumed equal counts
- note (M11 docs, not edited): M11 MODEL.md says its base sits 0.015 below the custom spline at 28.5 deg; recomputed it is above (0.7607 vs 0.7452); below only at the valley (0.671 vs 0.681)
- MODEL.md conclusions written

### 2026-11-30 00:42 — E0 fit (kernel v5)
- start (as built): front 3/19, 3/4 19/19, ribs 0.67 mm
- result (as built): front 19/19, 3/4 16/19, outline max 0.36, ribs 0.23 mm / 97 %, 3/4 mean 0.52
- exact curves: front 19/19, 3/4 16/19
- 25 params, 1042.7 s, nfev 16, cap hit [False, False, False], constraints OK
- multi-start (cost per start): own start (P0) 26.8, pool:M01_E0 28.1, pool:M05_E0 26.6, pool:M02_X1c 36.7, pool:M01_E0v2 27.9, pool:M02_E0v2 35.5, pool:M03_E0v2 30.5, pool:M04_E0v2 28.2, pool:M05_E0v2 26.9, pool:M06_E0v2 28.0, pool:M07_E0v2 28.1, pool:M08_E0v2 26.7, pool:M09_E0v2 28.6, pool:M10_E0v2 26.8 -> best: pool:M05_E0
- Fusion script: models\M12_spline_fitted\fusion\M12\M12.py
- command: python models/M12_spline_fitted/E0_fit/run.py

### 2026-11-30 00:42 — E1 triangle count (kernel v5)
- N=12: front 5/19, 3/4 9/19, outline max 1.49, ribs 0.23 mm (97 %), 3/4 mean 0.88; Δ outline bias mean -0.61 (range -1.48..+0.00), Δ rib mean +0.00 mm
- N=16: front 14/19, 3/4 12/19, outline max 0.93, ribs 0.23 mm (97 %), 3/4 mean 0.69; Δ outline bias mean -0.25 (range -0.61..+0.00), Δ rib mean +0.00 mm
- N=22: front 19/19, 3/4 15/19, outline max 0.35, ribs 0.23 mm (97 %), 3/4 mean 0.53; Δ outline bias mean -0.02 (range -0.13..+0.04), Δ rib mean +0.00 mm
- N=23 (own): front 19/19, 3/4 16/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.52; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- N=30: front 17/19, 3/4 15/19, outline max 0.50, ribs 0.23 mm (97 %), 3/4 mean 0.53; Δ outline bias mean +0.10 (range +0.00..+0.24), Δ rib mean +0.00 mm
- N=45: front 13/19, 3/4 14/19, outline max 0.58, ribs 0.23 mm (97 %), 3/4 mean 0.54; Δ outline bias mean +0.18 (range +0.00..+0.42), Δ rib mean +0.00 mm
- command: python models/M12_spline_fitted/E1_tri_count/run.py

### 2026-11-30 00:42 — E2 triangle width (fill) x placement (kernel v5)
- arc f=0.5: front 14/19, 3/4 14/19, outline max 0.55, ribs 0.23 mm (97 %), 3/4 mean 0.62; Δ outline bias mean +0.15 (range -0.05..+0.38), Δ rib mean -0.00 mm
- arc f=0.7: front 14/19, 3/4 14/19, outline max 0.49, ribs 0.23 mm (97 %), 3/4 mean 0.61; Δ outline bias mean +0.11 (range -0.07..+0.32), Δ rib mean -0.00 mm
- arc f=0.85: front 18/19, 3/4 14/19, outline max 0.43, ribs 0.23 mm (97 %), 3/4 mean 0.60; Δ outline bias mean +0.07 (range -0.08..+0.26), Δ rib mean -0.00 mm
- arc f=1.0: front 19/19, 3/4 15/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.60; Δ outline bias mean +0.03 (range -0.11..+0.19), Δ rib mean -0.00 mm
- angle_half f=0.5: front 14/19, 3/4 13/19, outline max 0.58, ribs 0.23 mm (97 %), 3/4 mean 0.54; Δ outline bias mean +0.14 (range +0.00..+0.25), Δ rib mean +0.00 mm
- angle_half f=0.7: front 17/19, 3/4 14/19, outline max 0.51, ribs 0.23 mm (97 %), 3/4 mean 0.53; Δ outline bias mean +0.09 (range +0.00..+0.17), Δ rib mean +0.00 mm
- angle_half f=0.85: front 18/19, 3/4 16/19, outline max 0.44, ribs 0.23 mm (97 %), 3/4 mean 0.53; Δ outline bias mean +0.05 (range +0.00..+0.09), Δ rib mean +0.00 mm
- angle_half f=1.0 (own): front 19/19, 3/4 16/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.52; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- command: python models/M12_spline_fitted/E2_tri_width/run.py

### 2026-11-30 00:42 — E3 triangle height (kernel v5)
- H=1.5: front 1/19, 3/4 10/19, outline max 0.79, ribs 0.23 mm (97 %), 3/4 mean 0.74; Δ outline bias mean -0.50 (range -0.50..-0.50), Δ rib mean +0.00 mm
- H=2.0 (own): front 19/19, 3/4 16/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.52; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- H=3.0: front 0/19, 3/4 8/19, outline max 1.36, ribs 0.23 mm (97 %), 3/4 mean 1.07; Δ outline bias mean +1.00 (range +0.99..+1.00), Δ rib mean +0.00 mm
- H=4.0: front 0/19, 3/4 0/19, outline max 2.36, ribs 0.23 mm (97 %), 3/4 mean 2.08; Δ outline bias mean +2.00 (range +1.98..+2.00), Δ rib mean +0.00 mm
- H=5.0: front 0/19, 3/4 0/19, outline max 3.36, ribs 0.23 mm (97 %), 3/4 mean 3.21; Δ outline bias mean +2.99 (range +2.98..+3.00), Δ rib mean +0.00 mm
- command: python models/M12_spline_fitted/E3_tri_height/run.py

### 2026-11-30 00:43 — E4 twist (a: scale whole curve, b: 1-knot bumps) (kernel v5)
- twist x0.94: front 4/19, 3/4 7/19, outline max 2.69, ribs 2.04 mm (40 %), 3/4 mean 1.30; Δ outline bias mean -0.24 (range -2.44..+1.90), Δ rib mean +2.29 mm
- twist x0.97: front 6/19, 3/4 10/19, outline max 1.53, ribs 1.05 mm (54 %), 3/4 mean 0.87; Δ outline bias mean -0.11 (range -1.18..+0.97), Δ rib mean +1.06 mm
- twist x1.0: front 19/19, 3/4 16/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.52; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- twist x1.03: front 6/19, 3/4 9/19, outline max 1.38, ribs 0.96 mm (59 %), 3/4 mean 0.83; Δ outline bias mean +0.11 (range -1.01..+1.11), Δ rib mean +0.94 mm
- twist x1.06: front 4/19, 3/4 6/19, outline max 2.38, ribs 1.90 mm (43 %), 3/4 mean 1.29; Δ outline bias mean +0.21 (range -1.76..+2.14), Δ rib mean +2.10 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 °
- command: python models/M12_spline_fitted/E4_twist/run.py

### 2026-11-30 00:43 — E5 radius (a: offset whole curve, b: 1-knot bumps) (kernel v5)
- r0 -2 mm: front 0/19, 3/4 0/19, outline max 2.22, ribs 1.07 mm (53 %), 3/4 mean 1.94; Δ outline bias mean -1.91 (range -2.00..-1.67), Δ rib mean +1.06 mm
- r0 -1 mm: front 0/19, 3/4 6/19, outline max 1.22, ribs 0.60 mm (82 %), 3/4 mean 1.08; Δ outline bias mean -0.96 (range -1.00..-0.84), Δ rib mean +0.48 mm
- r0 +0 mm: front 19/19, 3/4 16/19, outline max 0.36, ribs 0.23 mm (97 %), 3/4 mean 0.52; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- r0 +1 mm: front 0/19, 3/4 10/19, outline max 1.30, ribs 0.50 mm (85 %), 3/4 mean 0.97; Δ outline bias mean +0.96 (range +0.84..+1.00), Δ rib mean +0.35 mm
- r0 +2 mm: front 0/19, 3/4 0/19, outline max 2.24, ribs 0.95 mm (58 %), 3/4 mean 1.85; Δ outline bias mean +1.91 (range +1.67..+2.00), Δ rib mean +0.92 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 mm
- command: python models/M12_spline_fitted/E5_radius/run.py

### 2026-11-30 00:43 — E6 sections (count x placement) (kernel v5)
- uniform_z n=8: loft deviation from exact max 0.36 / mean 0.075 mm; front 18/19, 3/4 17/19
- uniform_z n=11: loft deviation from exact max 0.10 / mean 0.015 mm; front 19/19, 3/4 17/19
- uniform_z n=15: loft deviation from exact max 0.02 / mean 0.003 mm; front 19/19, 3/4 17/19
- uniform_z n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 16/19
- uniform_z n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 16/19
- uniform_z n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 16/19
- adaptive n=8: loft deviation from exact max 0.24 / mean 0.053 mm; front 19/19, 3/4 17/19
- adaptive n=11: loft deviation from exact max 0.10 / mean 0.016 mm; front 19/19, 3/4 17/19
- adaptive n=15: loft deviation from exact max 0.03 / mean 0.003 mm; front 19/19, 3/4 17/19
- adaptive n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 16/19
- adaptive n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 16/19
- adaptive n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 16/19
- bezier_t n=8: loft deviation from exact max 0.32 / mean 0.061 mm; front 19/19, 3/4 17/19
- bezier_t n=11: loft deviation from exact max 0.09 / mean 0.019 mm; front 19/19, 3/4 17/19
- bezier_t n=15: loft deviation from exact max 0.03 / mean 0.004 mm; front 19/19, 3/4 17/19
- bezier_t n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 16/19
- bezier_t n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 16/19
- bezier_t n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 19/19, 3/4 16/19
- knots10 n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 19/19, 3/4 16/19
- own sections: {'mode': 'bezier_t', 'count': 30}
- loft simulator accuracy vs Fusion (Gate B): ±0.5 mm below 15 sections, ≤0.13 mm at 15+
- command: python models/M12_spline_fitted/E6_sections/run.py
