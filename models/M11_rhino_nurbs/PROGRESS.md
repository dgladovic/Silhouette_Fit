# M11_rhino_nurbs — progress

## Status  (overwrite this block only)
- State: reference (active 2026-11-29 to 2026-12-01)
- Best E0 (as built): front 18/19, 3/4 19/19, rib lines 34.8 %
- Next: none

## Log  (append only, newest at the bottom)

### 2026-11-29 22:49 — model created (kernel v4)
- model.py: periodic uniform cubic B-spline base, 16 control points per turn (tip pair at +-A = 15.43 deg radius 1, valley pair at 45 +- s(z) radius v(z)), rho normalised to 1 at the tip; v(z), s(z) Catmull-Rom on 4 knots (0, 63.3, 126.7, 190); teeth/ribs at uniform curve parameter u (kernel v4 placement param, Shape.uth)
- radius + twist = M03 exact (7-point 2D Bezier, cubic twist at Bezier t), start = M03 E0 fit values (models/M03_spline_bez2d/E0_fit/params.json, without its orient_deg; the kernel appends the offset with start 0)
- parameters (23 + orient = 24): P0.r, P1..P5 (r,z), P6.r, k1, k2, max_angle, v@0..190 (0.30..0.95), s@0..190 (1..35 deg)
- layout choice (fit to bases.custom_spline, max |drho|): 8 pts 0.064, 12 pts (tip + valley pair) 0.049, 12 rational 0.017, 16 pts 0.0078 (chosen); start v = 0.6548, s = 15.53 deg at every knot (fit_custom_spline)
- checks: rho max 1.000 (tip outermost), theta(u) strictly increasing, 45-deg symmetry error 6e-16
- settings: M03 (N 23, H 2.0, 30 sections bezier_t), placement param
- start (M03 radius/twist + M03 orient -1.33, as built, M03 camera): front 10/19, 3/4 13/19, ribs 0.427 mm, outline max 0.70; with angle_half instead: 10/19, 13/19, 0.427 (fixed base -> same ribs)
- penalty: M03 z-order + SMOOTH_W k x second_diff(v) + SMOOTH_W deg x second_diff(s); constraints: M03 + theta(u) monotone + rho <= 1 + valley order
- MODEL.md: definition + hypothesis written before E0

### 2026-11-29 22:54 — E0 fit (kernel v4)
- start (as built): front 6/19, 3/4 16/19, ribs 0.56 mm
- result (as built): front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm / 96 %, 3/4 mean 0.56
- exact curves: front 18/19, 3/4 16/19
- 24 params, 342.9 s, nfev 15, cap hit [False, False, False], constraints OK
- multi-start (cost per start): own start (P0) 38.0, pool:M01_E0 45.6, pool:M05_E0 35.9, pool:M02_X1c 52.7, pool:M01_E0v2 46.5, pool:M02_E0v2 39.9, pool:M03_E0v2 44.6, pool:M04_E0v2 38.3, pool:M05_E0v2 37.7, pool:M06_E0v2 36.4, pool:M07_E0v2 36.5, pool:M08_E0v2 37.3, pool:M09_E0v2 39.5, pool:M10_E0v2 36.4 -> best: pool:M05_E0
- Fusion script: models\M11_rhino_nurbs\fusion\M11\M11.py
- command: python models/M11_rhino_nurbs/E0_fit/run.py

### 2026-11-29 22:54 — E0 fit (kernel v4)
- start (as built): front 6/19, 3/4 16/19, ribs 0.56 mm
- result (as built): front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm / 96 %, 3/4 mean 0.56
- exact curves: front 18/19, 3/4 16/19
- 24 params, 338.3 s, nfev 15, cap hit [False, False, False], constraints OK
- multi-start (cost per start): own start (P0) 38.0, pool:M01_E0 45.6, pool:M05_E0 35.9, pool:M02_X1c 52.7, pool:M01_E0v2 46.5, pool:M02_E0v2 39.9, pool:M03_E0v2 44.6, pool:M04_E0v2 38.3, pool:M05_E0v2 37.7, pool:M06_E0v2 36.4, pool:M07_E0v2 36.5, pool:M08_E0v2 37.3, pool:M09_E0v2 39.5, pool:M10_E0v2 36.4 -> best: pool:M05_E0
- Fusion script: models\M11_rhino_nurbs\fusion\M11\M11.py
- command: python models/M11_rhino_nurbs/E0_fit/run.py

### 2026-11-29 22:55 — note: E0 ran twice (kernel v4)
- two identical E0 processes ran at the same time (an accidental first background launch that did start); both logged above with identical results; the files in E0_fit/ are from that deterministic fit, no re-run needed

### 2026-11-29 22:55 — E1 triangle count (kernel v4)
- N=12: front 7/19, 3/4 7/19, outline max 1.56, ribs 0.28 mm (96 %), 3/4 mean 0.84; Δ outline bias mean -0.51 (range -1.29..+0.00), Δ rib mean +0.00 mm
- N=16: front 11/19, 3/4 15/19, outline max 0.92, ribs 0.28 mm (96 %), 3/4 mean 0.62; Δ outline bias mean -0.22 (range -0.58..+0.00), Δ rib mean +0.00 mm
- N=22: front 18/19, 3/4 15/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.57; Δ outline bias mean -0.02 (range -0.09..+0.02), Δ rib mean +0.00 mm
- N=23 (own): front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.56; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- N=30: front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.62; Δ outline bias mean +0.09 (range +0.00..+0.22), Δ rib mean +0.00 mm
- N=45: front 16/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.62; Δ outline bias mean +0.16 (range +0.00..+0.30), Δ rib mean +0.00 mm
- command: python models/M11_rhino_nurbs/E1_tri_count/run.py

### 2026-11-29 22:55 — E2 triangle width (fill) x placement (kernel v4)
- arc f=0.5: front 18/19, 3/4 14/19, outline max 0.40, ribs 0.31 mm (95 %), 3/4 mean 0.64; Δ outline bias mean +0.13 (range -0.12..+0.29), Δ rib mean +0.05 mm
- arc f=0.7: front 18/19, 3/4 15/19, outline max 0.35, ribs 0.31 mm (95 %), 3/4 mean 0.63; Δ outline bias mean +0.09 (range -0.15..+0.24), Δ rib mean +0.05 mm
- arc f=0.85: front 18/19, 3/4 15/19, outline max 0.34, ribs 0.31 mm (95 %), 3/4 mean 0.61; Δ outline bias mean +0.05 (range -0.17..+0.18), Δ rib mean +0.05 mm
- arc f=1.0: front 18/19, 3/4 15/19, outline max 0.36, ribs 0.31 mm (95 %), 3/4 mean 0.59; Δ outline bias mean +0.01 (range -0.21..+0.12), Δ rib mean +0.05 mm
- angle_half f=0.5: front 15/19, 3/4 15/19, outline max 0.44, ribs 0.34 mm (94 %), 3/4 mean 0.63; Δ outline bias mean +0.12 (range +0.00..+0.25), Δ rib mean +0.10 mm
- angle_half f=0.7: front 17/19, 3/4 16/19, outline max 0.41, ribs 0.34 mm (94 %), 3/4 mean 0.63; Δ outline bias mean +0.08 (range +0.00..+0.18), Δ rib mean +0.10 mm
- angle_half f=0.85: front 17/19, 3/4 16/19, outline max 0.41, ribs 0.34 mm (94 %), 3/4 mean 0.62; Δ outline bias mean +0.05 (range -0.04..+0.13), Δ rib mean +0.10 mm
- angle_half f=1.0: front 17/19, 3/4 15/19, outline max 0.42, ribs 0.34 mm (94 %), 3/4 mean 0.61; Δ outline bias mean +0.00 (range -0.12..+0.08), Δ rib mean +0.10 mm
- command: python models/M11_rhino_nurbs/E2_tri_width/run.py

### 2026-11-29 22:55 — E3 triangle height (kernel v4)
- H=1.5: front 0/19, 3/4 14/19, outline max 0.83, ribs 0.28 mm (96 %), 3/4 mean 0.67; Δ outline bias mean -0.50 (range -0.50..-0.50), Δ rib mean +0.00 mm
- H=2.0 (own): front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.56; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- H=3.0: front 0/19, 3/4 1/19, outline max 1.41, ribs 0.28 mm (96 %), 3/4 mean 1.31; Δ outline bias mean +1.00 (range +0.99..+1.00), Δ rib mean +0.00 mm
- H=4.0: front 0/19, 3/4 0/19, outline max 2.41, ribs 0.28 mm (96 %), 3/4 mean 2.30; Δ outline bias mean +2.00 (range +1.99..+2.00), Δ rib mean +0.00 mm
- H=5.0: front 0/19, 3/4 0/19, outline max 3.41, ribs 0.28 mm (96 %), 3/4 mean 3.33; Δ outline bias mean +2.99 (range +2.98..+3.00), Δ rib mean +0.00 mm
- command: python models/M11_rhino_nurbs/E3_tri_height/run.py

### 2026-11-29 22:55 — E4 twist (a: scale whole curve, b: 1-knot bumps) (kernel v4)
- twist x0.94: front 4/19, 3/4 6/19, outline max 2.73, ribs 2.02 mm (40 %), 3/4 mean 1.45; Δ outline bias mean -0.25 (range -2.35..+1.93), Δ rib mean +2.19 mm
- twist x0.97: front 6/19, 3/4 7/19, outline max 1.45, ribs 1.04 mm (54 %), 3/4 mean 0.98; Δ outline bias mean -0.12 (range -1.14..+0.97), Δ rib mean +0.97 mm
- twist x1.0: front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.56; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- twist x1.03: front 6/19, 3/4 10/19, outline max 1.26, ribs 0.98 mm (58 %), 3/4 mean 0.87; Δ outline bias mean +0.11 (range -0.99..+1.06), Δ rib mean +0.89 mm
- twist x1.06: front 4/19, 3/4 8/19, outline max 2.34, ribs 1.92 mm (43 %), 3/4 mean 1.26; Δ outline bias mean +0.22 (range -1.70..+2.08), Δ rib mean +2.06 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 °
- command: python models/M11_rhino_nurbs/E4_twist/run.py

### 2026-11-29 22:55 — E5 radius (a: offset whole curve, b: 1-knot bumps) (kernel v4)
- r0 -2 mm: front 0/19, 3/4 1/19, outline max 2.24, ribs 1.05 mm (54 %), 3/4 mean 1.82; Δ outline bias mean -1.90 (range -2.00..-1.66), Δ rib mean +0.97 mm
- r0 -1 mm: front 0/19, 3/4 5/19, outline max 1.24, ribs 0.62 mm (78 %), 3/4 mean 0.95; Δ outline bias mean -0.95 (range -1.00..-0.83), Δ rib mean +0.43 mm
- r0 +0 mm: front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.56; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- r0 +1 mm: front 0/19, 3/4 3/19, outline max 1.41, ribs 0.53 mm (87 %), 3/4 mean 1.22; Δ outline bias mean +0.95 (range +0.83..+1.00), Δ rib mean +0.32 mm
- r0 +2 mm: front 0/19, 3/4 0/19, outline max 2.41, ribs 0.99 mm (57 %), 3/4 mean 2.10; Δ outline bias mean +1.90 (range +1.66..+2.00), Δ rib mean +0.89 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 mm
- command: python models/M11_rhino_nurbs/E5_radius/run.py

### 2026-11-29 22:55 — E6 sections (count x placement) (kernel v4)
- uniform_z n=8: loft deviation from exact max 0.22 / mean 0.062 mm; front 18/19, 3/4 15/19
- uniform_z n=11: loft deviation from exact max 0.05 / mean 0.012 mm; front 18/19, 3/4 15/19
- uniform_z n=15: loft deviation from exact max 0.01 / mean 0.002 mm; front 18/19, 3/4 16/19
- uniform_z n=20: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- uniform_z n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- uniform_z n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- adaptive n=8: loft deviation from exact max 0.17 / mean 0.050 mm; front 18/19, 3/4 15/19
- adaptive n=11: loft deviation from exact max 0.12 / mean 0.017 mm; front 18/19, 3/4 15/19
- adaptive n=15: loft deviation from exact max 0.04 / mean 0.004 mm; front 18/19, 3/4 15/19
- adaptive n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 18/19, 3/4 16/19
- adaptive n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- adaptive n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- bezier_t n=8: loft deviation from exact max 0.23 / mean 0.062 mm; front 18/19, 3/4 15/19
- bezier_t n=11: loft deviation from exact max 0.08 / mean 0.016 mm; front 18/19, 3/4 15/19
- bezier_t n=15: loft deviation from exact max 0.02 / mean 0.003 mm; front 18/19, 3/4 15/19
- bezier_t n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 18/19, 3/4 16/19
- bezier_t n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- bezier_t n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- knots10 n=20: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 16/19
- own sections: {'mode': 'bezier_t', 'count': 30}
- loft simulator accuracy vs Fusion (Gate B): ±0.5 mm below 15 sections, ≤0.13 mm at 15+
- command: python models/M11_rhino_nurbs/E6_sections/run.py

### 2026-11-29 22:55 — E2 extension: fill x {param, angle_half, arc} (kernel v4)
- param f=0.5: front 17/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.60; Δ outline bias mean +0.12 (range +0.00..+0.20), Δ rib mean +0.00 mm
- param f=0.7: front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.59; Δ outline bias mean +0.08 (range +0.00..+0.14), Δ rib mean +0.00 mm
- param f=0.85: front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.58; Δ outline bias mean +0.04 (range +0.00..+0.08), Δ rib mean +0.00 mm
- param f=1.0 (own): front 18/19, 3/4 16/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.56; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- angle_half f=0.5: front 15/19, 3/4 15/19, outline max 0.44, ribs 0.34 mm (94 %), 3/4 mean 0.63; Δ outline bias mean +0.12 (range +0.00..+0.25), Δ rib mean +0.10 mm
- angle_half f=0.7: front 17/19, 3/4 16/19, outline max 0.41, ribs 0.34 mm (94 %), 3/4 mean 0.63; Δ outline bias mean +0.08 (range +0.00..+0.18), Δ rib mean +0.10 mm
- angle_half f=0.85: front 17/19, 3/4 16/19, outline max 0.41, ribs 0.34 mm (94 %), 3/4 mean 0.62; Δ outline bias mean +0.05 (range -0.04..+0.13), Δ rib mean +0.10 mm
- angle_half f=1.0: front 17/19, 3/4 15/19, outline max 0.42, ribs 0.34 mm (94 %), 3/4 mean 0.61; Δ outline bias mean +0.00 (range -0.12..+0.08), Δ rib mean +0.10 mm
- arc f=0.5: front 18/19, 3/4 14/19, outline max 0.40, ribs 0.31 mm (95 %), 3/4 mean 0.64; Δ outline bias mean +0.13 (range -0.12..+0.29), Δ rib mean +0.05 mm
- arc f=0.7: front 18/19, 3/4 15/19, outline max 0.35, ribs 0.31 mm (95 %), 3/4 mean 0.63; Δ outline bias mean +0.09 (range -0.15..+0.24), Δ rib mean +0.05 mm
- arc f=0.85: front 18/19, 3/4 15/19, outline max 0.34, ribs 0.31 mm (95 %), 3/4 mean 0.61; Δ outline bias mean +0.05 (range -0.17..+0.18), Δ rib mean +0.05 mm
- arc f=1.0: front 18/19, 3/4 15/19, outline max 0.36, ribs 0.31 mm (95 %), 3/4 mean 0.59; Δ outline bias mean +0.01 (range -0.21..+0.12), Δ rib mean +0.05 mm
- command: python models/M11_rhino_nurbs/E2_tri_width/run_param.py

### 2026-11-29 22:56 — note: E2 extension console error (kernel v4)
- run_param.py finished and wrote results_param.json, summary_param.md and its PROGRESS entry; only the final print to the Windows console failed (cp1252 cannot print the delta sign). Results valid, no re-run

### 2026-11-29 22:56 — checks: Fusion export, base, rib drift, M03 refit (kernel v4)
- Fusion script (fusion/M11/M11.py, placement param with UTHS tables): teeth = kernel within 0.0035 mm max / 0.0008 mean (stub-adsk exec of the generated script; M03 v4 script 0.0066 for comparison). Fusion build still to be run by the user
- fitted base: v 0.639 / 0.638 / 0.637 / 0.623, s 12.0 / 11.8 / 12.3 / 14.9 deg (knots 0 / 63 / 127 / 190): nearly constant up to z 127; vs M03 custom spline max |drho| 0.015-0.016 (flank at 28.5 deg and valley: valley rho 0.671 vs 0.681), 0.033 at z 190
- rib drift from the u placement: theta of a fixed u changes <= 0.1 deg between z 0 and 95 and <= 1.5 deg up to z 190 (u 0.3: 25.82 / 25.90 / 24.42 deg)
- M11 params with angle_half instead of param (no refit): front 17/19, 3/4 15/19, ribs 0.342 mm, waist ribs x0 +0.1 / +20.0 1.63 / 1.07 mm (param: 18/19, 16/19, 0.280, 1.63 / 1.06) -> the gain over M03 is mostly the base shape, not the u placement
- fairness: M03 refit from its E0 under the current (post-cut) targets: cost 68.02 -> 68.02 (already at its minimum); M11 E0 cost 35.9
- comparison table: compare_M03.md / compare_M03.json (python models/M11_rhino_nurbs/compare_M03.py)

### 2026-11-29 22:56 — summary.json written (kernel v4)
- front 18/19, 3/4 16/19 (as built), 24 params, locality 0.42 (twist 0.42 / radius 0.42), smoothness extra 0, loft deviation <= 0.00 mm at <= 39 sections, constraints OK, buildable

### 2026-11-29 23:12 — Fusion build F3-1 verified (kernel v4)
- user built fusion/M11 in Fusion (23 bodies); DumpCanvas vs kernel as built: mean 0.003 / max 0.011 mm -> buildable, the param placement works in Fusion

### 2026-11-29 23:28 — correction (found by the M12 runner) (kernel v4)
- MODEL.md says the fitted base is ~0.015 BELOW the custom spline at the flank; recomputed it is ABOVE at the flank (0.7607 vs 0.7452 at 28.5 deg) and below only at the valley

### 2026-11-29 23:40 — made the ACTIVE model (kernel v4)
- user decision 2026-11-29 after the M12 control; ACTIVE_MODEL.json points here; M03 entry backed up in work/history/

### 2026-11-30 00:00 — S10 segment loop closed: candidate not applied (user decision) (kernel v4)
- candidate (a) (waist v/s knots, verified ACCEPT, work/verify/20261129-2355_M11_S10_a_waist-vs) passes S10 only at exactly 80 % (36/45; one checkpoint moved 1.19 -> 0.96 mm)
- S10 failures = two neighbouring drawn ribs beside the crossing fold, off in opposite directions (x0 +0.1: +1.6 mm, x0 +20.0: -1.2..-1.4 mm); recorded as drawing limit
- picture: work/probes/s10_view/S10_before_after.png; M11 stays as is: front 18/19, 3/4 16/19

### 2026-11-30 00:47 — E0 fit (kernel v5)
- start (as built): front 6/19, 3/4 19/19, ribs 0.56 mm
- result (as built): front 18/19, 3/4 19/19, outline max 0.41, ribs 0.28 mm / 96 %, 3/4 mean 0.33
- exact curves: front 18/19, 3/4 19/19
- 24 params, 1315.4 s, nfev 15, cap hit [False, False, False], constraints OK
- multi-start (cost per start): own start (P0) 38.0, pool:M01_E0 45.6, pool:M05_E0 35.9, pool:M02_X1c 52.7, pool:M01_E0v2 46.5, pool:M02_E0v2 39.9, pool:M03_E0v2 44.6, pool:M04_E0v2 38.3, pool:M05_E0v2 37.7, pool:M06_E0v2 36.4, pool:M07_E0v2 36.5, pool:M08_E0v2 37.3, pool:M09_E0v2 39.5, pool:M10_E0v2 36.4 -> best: pool:M05_E0
- Fusion script: models\M11_rhino_nurbs\fusion\M11\M11.py
- command: python models/M11_rhino_nurbs/E0_fit/run.py

### 2026-11-30 00:47 — E1 triangle count (kernel v5)
- N=12: front 7/19, 3/4 11/19, outline max 1.56, ribs 0.28 mm (96 %), 3/4 mean 0.79; Δ outline bias mean -0.51 (range -1.29..+0.00), Δ rib mean +0.00 mm
- N=16: front 11/19, 3/4 17/19, outline max 0.92, ribs 0.28 mm (96 %), 3/4 mean 0.52; Δ outline bias mean -0.22 (range -0.58..+0.00), Δ rib mean +0.00 mm
- N=22: front 18/19, 3/4 19/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.36; Δ outline bias mean -0.02 (range -0.09..+0.02), Δ rib mean +0.00 mm
- N=23 (own): front 18/19, 3/4 19/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.33; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- N=30: front 18/19, 3/4 18/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.38; Δ outline bias mean +0.09 (range +0.00..+0.22), Δ rib mean +0.00 mm
- N=45: front 16/19, 3/4 18/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.35; Δ outline bias mean +0.16 (range +0.00..+0.30), Δ rib mean +0.00 mm
- command: python models/M11_rhino_nurbs/E1_tri_count/run.py

### 2026-11-30 00:47 — E2 triangle width (fill) x placement (kernel v5)
- arc f=0.5: front 18/19, 3/4 18/19, outline max 0.40, ribs 0.31 mm (95 %), 3/4 mean 0.41; Δ outline bias mean +0.13 (range -0.12..+0.29), Δ rib mean +0.05 mm
- arc f=0.7: front 18/19, 3/4 18/19, outline max 0.35, ribs 0.31 mm (95 %), 3/4 mean 0.40; Δ outline bias mean +0.09 (range -0.15..+0.24), Δ rib mean +0.05 mm
- arc f=0.85: front 18/19, 3/4 19/19, outline max 0.34, ribs 0.31 mm (95 %), 3/4 mean 0.39; Δ outline bias mean +0.05 (range -0.17..+0.18), Δ rib mean +0.05 mm
- arc f=1.0: front 18/19, 3/4 19/19, outline max 0.36, ribs 0.31 mm (95 %), 3/4 mean 0.40; Δ outline bias mean +0.01 (range -0.21..+0.12), Δ rib mean +0.05 mm
- angle_half f=0.5: front 15/19, 3/4 19/19, outline max 0.44, ribs 0.34 mm (94 %), 3/4 mean 0.40; Δ outline bias mean +0.12 (range +0.00..+0.25), Δ rib mean +0.10 mm
- angle_half f=0.7: front 17/19, 3/4 19/19, outline max 0.41, ribs 0.34 mm (94 %), 3/4 mean 0.40; Δ outline bias mean +0.08 (range +0.00..+0.18), Δ rib mean +0.10 mm
- angle_half f=0.85: front 17/19, 3/4 19/19, outline max 0.41, ribs 0.34 mm (94 %), 3/4 mean 0.40; Δ outline bias mean +0.05 (range -0.04..+0.13), Δ rib mean +0.10 mm
- angle_half f=1.0: front 17/19, 3/4 19/19, outline max 0.42, ribs 0.34 mm (94 %), 3/4 mean 0.40; Δ outline bias mean +0.00 (range -0.12..+0.08), Δ rib mean +0.10 mm
- command: python models/M11_rhino_nurbs/E2_tri_width/run.py

### 2026-11-30 00:47 — E3 triangle height (kernel v5)
- H=1.5: front 0/19, 3/4 16/19, outline max 0.83, ribs 0.28 mm (96 %), 3/4 mean 0.58; Δ outline bias mean -0.50 (range -0.50..-0.50), Δ rib mean +0.00 mm
- H=2.0 (own): front 18/19, 3/4 19/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.33; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- H=3.0: front 0/19, 3/4 1/19, outline max 1.41, ribs 0.28 mm (96 %), 3/4 mean 1.03; Δ outline bias mean +1.00 (range +0.99..+1.00), Δ rib mean +0.00 mm
- H=4.0: front 0/19, 3/4 0/19, outline max 2.41, ribs 0.28 mm (96 %), 3/4 mean 2.03; Δ outline bias mean +2.00 (range +1.99..+2.00), Δ rib mean +0.00 mm
- H=5.0: front 0/19, 3/4 0/19, outline max 3.41, ribs 0.28 mm (96 %), 3/4 mean 3.06; Δ outline bias mean +2.99 (range +2.98..+3.00), Δ rib mean +0.00 mm
- command: python models/M11_rhino_nurbs/E3_tri_height/run.py

### 2026-11-30 00:47 — E4 twist (a: scale whole curve, b: 1-knot bumps) (kernel v5)
- twist x0.94: front 4/19, 3/4 10/19, outline max 2.73, ribs 2.02 mm (40 %), 3/4 mean 1.16; Δ outline bias mean -0.25 (range -2.35..+1.93), Δ rib mean +2.19 mm
- twist x0.97: front 6/19, 3/4 12/19, outline max 1.45, ribs 1.04 mm (54 %), 3/4 mean 0.68; Δ outline bias mean -0.12 (range -1.14..+0.97), Δ rib mean +0.97 mm
- twist x1.0: front 18/19, 3/4 19/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.33; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- twist x1.03: front 6/19, 3/4 13/19, outline max 1.26, ribs 0.98 mm (58 %), 3/4 mean 0.72; Δ outline bias mean +0.11 (range -0.99..+1.06), Δ rib mean +0.89 mm
- twist x1.06: front 4/19, 3/4 10/19, outline max 2.34, ribs 1.92 mm (43 %), 3/4 mean 1.25; Δ outline bias mean +0.22 (range -1.70..+2.08), Δ rib mean +2.06 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 °
- command: python models/M11_rhino_nurbs/E4_twist/run.py

### 2026-11-30 00:47 — E5 radius (a: offset whole curve, b: 1-knot bumps) (kernel v5)
- r0 -2 mm: front 0/19, 3/4 0/19, outline max 2.24, ribs 1.05 mm (54 %), 3/4 mean 1.93; Δ outline bias mean -1.90 (range -2.00..-1.66), Δ rib mean +0.97 mm
- r0 -1 mm: front 0/19, 3/4 3/19, outline max 1.24, ribs 0.62 mm (78 %), 3/4 mean 1.00; Δ outline bias mean -0.95 (range -1.00..-0.83), Δ rib mean +0.43 mm
- r0 +0 mm: front 18/19, 3/4 19/19, outline max 0.41, ribs 0.28 mm (96 %), 3/4 mean 0.33; Δ outline bias mean +0.00 (range +0.00..+0.00), Δ rib mean +0.00 mm
- r0 +1 mm: front 0/19, 3/4 6/19, outline max 1.41, ribs 0.53 mm (87 %), 3/4 mean 0.93; Δ outline bias mean +0.95 (range +0.83..+1.00), Δ rib mean +0.32 mm
- r0 +2 mm: front 0/19, 3/4 0/19, outline max 2.41, ribs 0.99 mm (57 %), 3/4 mean 1.83; Δ outline bias mean +1.90 (range +1.66..+2.00), Δ rib mean +0.89 mm
- 1-knot bumps: mean locality share 0.42 (1.0 = the whole change stays in the 2 segments at the knot), median achieved bump 0.31 of 1 mm
- command: python models/M11_rhino_nurbs/E5_radius/run.py

### 2026-11-30 00:47 — E6 sections (count x placement) (kernel v5)
- uniform_z n=8: loft deviation from exact max 0.22 / mean 0.062 mm; front 18/19, 3/4 19/19
- uniform_z n=11: loft deviation from exact max 0.05 / mean 0.012 mm; front 18/19, 3/4 19/19
- uniform_z n=15: loft deviation from exact max 0.01 / mean 0.002 mm; front 18/19, 3/4 19/19
- uniform_z n=20: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- uniform_z n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- uniform_z n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- adaptive n=8: loft deviation from exact max 0.17 / mean 0.050 mm; front 18/19, 3/4 19/19
- adaptive n=11: loft deviation from exact max 0.12 / mean 0.017 mm; front 18/19, 3/4 19/19
- adaptive n=15: loft deviation from exact max 0.04 / mean 0.004 mm; front 18/19, 3/4 19/19
- adaptive n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 18/19, 3/4 19/19
- adaptive n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- adaptive n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- bezier_t n=8: loft deviation from exact max 0.23 / mean 0.062 mm; front 18/19, 3/4 19/19
- bezier_t n=11: loft deviation from exact max 0.08 / mean 0.016 mm; front 18/19, 3/4 19/19
- bezier_t n=15: loft deviation from exact max 0.02 / mean 0.003 mm; front 18/19, 3/4 19/19
- bezier_t n=20: loft deviation from exact max 0.01 / mean 0.001 mm; front 18/19, 3/4 19/19
- bezier_t n=30: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- bezier_t n=39: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- knots10 n=20: loft deviation from exact max 0.00 / mean 0.000 mm; front 18/19, 3/4 19/19
- own sections: {'mode': 'bezier_t', 'count': 30}
- loft simulator accuracy vs Fusion (Gate B): ±0.5 mm below 15 sections, ≤0.13 mm at 15+
- command: python models/M11_rhino_nurbs/E6_sections/run.py

### 2026-11-30 23:36 — no longer active (kernel v6)
- replaced by M14 (M11 + rib layout) on 2026-12-01; M11 stays as reference
