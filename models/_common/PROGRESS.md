# models/_common (kernel) — progress

## Status  (overwrite this block only)
- Version: **v4** (2026-11-29; v1 2026-11-23, gates A, B, C passed). v4 adds placement 'param' (M11); M01–M10 scores unchanged.
- Known limits: loft simulator ±0.5 mm below 15 sections (exact enough at 15+); the drawn rim edge (z = 0–4 mm)
  is a rounded corner no smooth radius curve follows, so S01's outline fails for every model.
- Next: none planned. Model runners report kernel problems here via the orchestrator.

## Log  (append only, newest at the bottom)

### 2026-11-23 22:40 — v1 built
- Modules: `targets.py`, `curves.py`, `bases.py`, `geometry.py`, `score.py`, `study.py`, `plots.py`, `fusion_template.py`, `fusion_check.py`.
- Targets (`targets/`): front outline + 15 traced ribs; 3/4 outline (136 rows) + start camera.
- Noise floors (`targets/front/noise.json`): outline left/right asymmetry → half-width noise **0.03 mm** (≤ 0.06 per segment).
  Tracer repeatability (snap 1/2/3 px): mean 0.25 mm, but 8.5 % of points disagree by > 1 mm.
- **Rib exclusion**: points where the 3 tracer runs disagree by > 1 mm are skipped for every model. In practice that is
  the rib starting at x0 = −40.7 mm from z ≈ 15 mm up (runs 3–4 mm apart). It was the worst rib in S12–S15 before.
- Rib count in the drawing: line spacing 3.1 / 3.6 / 4.2 mm at z = 20 / 40 / 60 → **≈ 41–49 ribs per quarter**.

### 2026-11-23 22:45 — Gate A (kernel vs model.py)
- M05 with the active fit, exact curves, no rib exclusion: all 19 segments within 0.01 mm of `docs/03_SEGMENTS.md` §3.4.
- 3/4 residual identical to `views/fit_joint.py` (0.697 vs 0.696 mm) after sampling model points every **0.5 mm**
  (1 mm gave 1.08 mm: rows near the rim need the finer sampling).

### 2026-11-23 22:50 — Gate B (loft simulator vs Fusion, fusion_runs/F1-1..3)
- Outline (quarter maxY) vs Fusion, cubic not-a-knot interpolation of tooth vertices through the sections:
  8 sections mean 0.12 / max 0.54 mm · 15: 0.017 / 0.13 · 30: 0.003 / 0.016. Natural/Akima/PCHIP/linear are worse.
- The exact curves themselves differ from Fusion by only 0.16 mm mean at 8 sections, so **section count is a small lever** for the outline.
- Isolated 2 mm maxX differences come from the cut edge of the single quarter (never part of the real outline). Ignored.

### 2026-11-23 22:55 — Gate C (custom spline base, ../BaseScript vs fusion_runs/F1-4)
- Clamped uniform degree-5 B-spline + equal-angle half-tooth placement + 11-section loft: **0.05 mm mean / 0.20 mm max**. Passed.

### 2026-11-23 23:10 — implementation decisions (differences from the plan in docs/05)
- **Knot curves = value-only Catmull-Rom on the 10 mm grid** (`curves.catmull_keys`), not Hermite with slopes: half the
  parameters, and fits stay fast. A knot reaches 4 segments instead of 2. E4b/E5b measure the real locality.
- **Fusion export is table-driven** (`fusion_template.py`): each model's curves are sampled at its sections into the
  script, which draws the bases and teeth and lofts. No pure-Python curve copies are needed. Checked: generated teeth = kernel within 0.0025 mm.
- Smoothness penalty weights `study.SMOOTH_W`: 0.05 per mm (radius keys), 0.05 per degree (twist keys), 2.0 per unit of k.
- Fit: `least_squares` trf, soft_l1 (f_scale 1.5), x_scale 'jac', 2 stages (diff_step 1e-3, 1e-4), max_nfev 200 each.
- E4b/E5b: bump = linear least-squares change of the model's own parameters (other curve held, ridge 1e-2), applied as a
  small step (≤ 0.2 % per parameter) and scaled back to 1 °/1 mm. Linear and realized changes agree within 0.05.

### 2026-11-23 23:15 — reference runs
- M05 (orchestrator): E0 front 8/19, 3/4 7/19 (as built), E1–E6 done.
- M01 (orchestrator): E0 front 3/19, 3/4 14/19, E1–E6 done.

### 2026-11-23 23:45 — fit-stall check (raised by the M04 runner)
- Observation: stage 1 of `study.fit` stops on xtol (status 3) after ~15–25 evaluations while optimality is still ~6e3.
  Rib visibility and interpolation make the objective non-smooth, so the trust region shrinks.
- Test from the E0 results with diff_step 1e-2 / 3e-3: M01 no change (cost 198.19 → 198.19, a real minimum).
  M05: cost 171.8 → 164.7 (−4 %), but front pass **8 → 6** and 3/4 7 → 8. The pass counts are threshold-sensitive.
- Decision: protocol unchanged (identical for every model, so comparisons stay fair). **Read pass-count differences of
  ±2 segments as optimiser noise**; the judge report says so. The docstring of `refine` is corrected to the real call signature.

### 2026-11-24 00:20 — kernel v2: multi-start E0 (raised by the M02 runner)
- **Problem**: M02's runner showed that M02 reaches cost 102.8 / front 13/19 from another start, against 223.5 / 4/19 from
  its historical start. v1 E0 results depended on the start, not just on what the model can represent. The earlier stall
  check (restart from the result) could not see this.
- **Fix (v2)**: `fit_multistart`. Each model is fitted from its own start AND from every curve set in
  `start_pool.json` (M01 E0, M05 E0, M02 X1c), each projected onto its parameters (`project_start`: least squares on
  r0(z), twist(z)); the lowest cost wins. All start costs are logged. The fit gets 3 stages: diff_step 1e-2 → 1e-3 → 1e-4
  (the coarse stage steps over the non-smooth rib terms).
- Effect: M02 217 → 101.6 (front 4 → 12/19), M03 → 84.5 (front 6 → 14/19), M05 171.8 → 163.8 (front 8 → 5/19!),
  M01, M04 unchanged (198, 209: real minima). The cost and the pass counts don't always move together (M05).
- All of M01–M05 re-run (E0–E6, summaries) under v2 and re-verified (`judge/verify_e0.py`: all confirmed).
- **Gate fix**: the buildability gate now uses the best section placement at ≤ 20 sections (the plan's wording). v1 checked
  only 20 uniform sections, which wrongly failed M03 (uniform 0.36 mm, adaptive 0.09 mm, own 30 sections 0.05 mm).
- Planned: after all 10 models have run under v2, add every model's best curves to the pool and run one more E0 round for
  all ("pool round 2"), so no model misses a good start found by another.

### 2026-11-24 01:30 — kernel v3: orientation offset, gate, pool round 2 (final round)
- **Orientation offset** (raised independently by the M04 and M06 runners): the rotation of the whole lamp relative to the
  drawing is not part of the shape, but twist(0) = 0 fixed it for the keyframe/knot models. Bézier models could imitate it
  with a control point at t ≈ 0 (M02/M03/M05 fits dip to about −1° at the rim). Evidence: M04 E0 + a constant −1° costs
  148.6 vs 209.5 without any refit; M06 with twist(0) free costs 159 vs 195. v3: `study.load_model` appends a free
  `orient_deg` (±15°) to EVERY model (`_wrap_orient`); twist(z) → model twist(z) + offset. model.py files are unchanged.
- **M04 refinement** is disabled in v3: its internal refits bypass the wrapper. It added 0 keys in v1 and v2; v3 runs M04 on
  its 11 historical keys.
- **Buildability gate**: loft deviation ≤ 0.3 mm at **≤ 39 sections** (best placement). The knot models (M06, M07, M08, M10)
  deviate only in the two end segments (Catmull-Rom end intervals vs the loft spline, 0.4–0.7 mm at ≤ 20 sections, 0.08 at
  39 uniform). The judge scores everything *as built* at each model's own sections, so this deviation is already in their
  scores; the gate only has to ensure a practical Fusion build.
- **Pool round 2**: `start_pool.json` = round 1 (3 curves) + every model's v2 E0 curves (10), so every model starts from the
  best shapes any model found.
- Then all 10 models re-run (E0–E6, summaries) with `judge/run_round.py`, logs in `work/round_v3/`.

### 2026-11-24 02:10 — final round results (kernel v3)
- All 10 models re-run (E0–E6, summaries, 1st–10th in `judge/RESULTS.md`), all E0 numbers confirmed by `judge/verify_e0.py`.
- The orientation offset was the biggest single fix: M01 198 → 91, M04 210 → 91, M06 195 → 160, M10 169 → 160 (cost).
  Fitted offsets are all −0.5 … −1.7°: the drawing's lamp is rotated about 1.4° against twist(0) = 0.
- **Base shape decides the rest**: custom spline (M01–M04) and rose + 8θ (M07) reach cost 73–95, while the plain rose (M05, M06,
  M08, M10) stays at 160–176, whatever the radius/twist representation. M08 shows the superformula can't do better than a rose.
- Known limitation: `project_start` matches only r0/twist; base-shape parameters (k, c, n1/n2) start from the model's P0
  for every pool start. M07 v3 (79.3) is therefore slightly above its v2 cost (74.9). Its pass counts still went up.

### 2026-11-24 — F2: generated Fusion scripts verified
- M03: Fusion = kernel within 0.007 mm; M02: within 0.21 mm (as built). The table-driven export works; the top 2 are buildable.

### 2026-11-29 — target change: manual trace cut (user-confirmed)
- `targets.MANUAL_CUTS`: the drawn rib starting at x0 = +40.6 mm is cut above **z = 68 mm**. There the rib goes behind the
  rotating lobe at the fold and the tracer jumps to another line (slope 0.34 → 0.73). The user confirmed it by eye on
  `work/probes/rib_check/rib_x0_+40.6.png`. The ribs at x0 = 0.1 and 20.0 were also checked: good traces, real model error.
- Effect on M03 (same params and camera): front 14 → 15/19 (S08 passes), ribs 0.427 → 0.402 mm, rib max 6.58 → 2.35 mm.
- **Models M01–M10 in `judge/RESULTS.md` were scored before this cut**; their ranking is unchanged until a re-run
  (`python judge/run_round.py`).

### 2026-11-29 — kernel v4: placement 'param' (Rhino/Grasshopper-style rib placement), for M11 (docs/05 §5.13)
- What: a Shape may provide `uth(z)` → θ(u) of the section curve on a uniform grid of its parameter u over one quarter,
  (nz|1, NU), monotone 0 → π/2. New placement `'param'`: tooth slots uniform in u with the same half-tooth-at-0 layout as
  `'angle_half'` (W = 1/(N − 0.5) in u), the 6 base points per tooth uniform in u, then mapped to θ through uth. Rib
  invariant = u (local θ at the start height → u through the inverse of uth there; θ(z) = uth_z(u)).
- Changed: `geometry.py` (`Tables.uth`, `u_grid`, `_teeth_local(..., uth)`, `teeth_world`, `rib_start`, `rib_xy`);
  `study.py` (`Shape(..., uth=None)`, the orientation wrapper and `_Wrap` pass uth through, `KERNEL_VERSION = 4`);
  `fusion_template.py` (`UTHS` table: θ(u) at 201 uniform u per section; `teeth(..., uth)` 'param' branch). The loft
  path needs no change (teeth are built per section and interpolated as before). E2 is unchanged (still arc / angle_half).
- Gate: M03, M01, M07, M05 re-scored from their saved params with the saved camera, as built: every segment metric,
  every rib residual, the outline and the 3/4 residual identical to before the change (max |Δ| = 0.0). Generated Fusion
  script for M03: teeth identical to the v3 script (max |Δ| 0.0; only the new UTHS = None line and the branch were added).
  Self-test: 'param' with an identity θ(u) = (π/2)·u reproduces 'angle_half' to 4e-14 mm.
- M05 / judge/verify_e0.py: recomputation identical before and after v4. It does not match M05's saved metrics.json in
  S08 rib_mean, S09 rib_mean / within1 only — that is the 2026-11-29 trace cut (x0 = +40.6 above z = 68), not the kernel.
- Affects: no existing model (none uses 'param'); no re-runs triggered. Used by M11.

### 2026-11-30 — kernel v5: 3/4 camera calibration fixed (found by the M11 3/4 runner)
- **Bug**: `score.fit_camera` used one fine finite-difference step (1e-4). The 3/4 residual is stair-stepped in the camera
  (image rows are rounded), so the calibration stopped where it started. Every model's 3/4 score in v1–v4 was computed
  with an under-fitted camera.
- **Fix (v5)**: multi-start on azimuth (±1, ±2°) and image row (±2 px), each refined coarse-to-fine (diff_step 1e-2 → 1e-3 → 1e-4);
  the best mean |residual| wins (~130 s per calibration). Shapes are untouched: the camera is still the only thing fitted to the 3/4 drawing.
- Test: M11 with unchanged shape → 3/4 **16 → 19/19**, mean 0.565 → 0.334 mm, front 18/19 (camera az 59.99 → 60.95°, cy 535.6 → 533.5).
  The candidate `work/candidates/20261130-0021_M11_v34_camera-given` (same camera) confirms it.
- All 12 models re-run with `judge/run_round.py` (logs `work/round_v5/`), then verify + judge.

### 2026-11-30 — v5 round results
- All 12 re-run and verified (judge/verify_e0.py all confirmed). Ranking: M11 0.850 (18/19, 19/19), M12 0.820, M03 0.804, M01 0.705 …

### 2026-12-01 — kernel v6: rib placement 'arcN' with rib phase + drift
- `geometry`: placement `'arcN'` = N full teeth per quarter, uniform arc length, pattern starting at the rib phase
  `shape.rib_phase(z)` (in ribs; start + drift with height). The rib-path check (`rib_start` / `rib_xy`) follows the same phase.
- Gate: M03 and M11 recompute unchanged (judge/verify_e0.py). Existing placements ignore the phase.
- First user: M13 (`models/M13_rhino_ribdrift`, the line-fit candidate from docs/06 step 5).
- Open question: the traced-rib check (M11 0.28 mm, no drift) and the line check (drift +1.2 ribs) disagree; decided by eye
  from `work/probes/lines/M1{1,3}_front_bands_upper.png`. Fusion template has no 'arcN' branch yet.

### 2026-12-01 — bug fix: the orientation wrapper dropped `rib_phase`
- `study._wrap_orient` (v3) and `_Wrap` rebuilt the Shape and passed only r0, twist, rho, zt, uth. So every kernel
  evaluation of M13 ran with **no rib phase or drift**. The M13 kernel numbers logged earlier today (front 14/19, rib 0.41 mm,
  and the zone table) were wrong. Fixed: both wrappers keep `rib_phase`. Check: kernel 'arcN' teeth = probe teeth (0.000 mm);
  M03 and M11 still verify unchanged.
- **Finding with the fix:** M13 with its drift really applied scores front 4/19, traced-rib error 1.72 mm (3.3 mm at S15),
  against M11's 0.28 mm. Individual drawn lines followed from the rim do NOT drift; the line metric's "drift" was a
  rib-identity alias: the lamp twists, so the front centre sees a different part of the lobe at each height, and a phase
  change with height imitates a rib SPACING that varies around the lobe. Next (step 7): no drift, richer rib-spacing
  profile around the lobe. M13 as it stands is rejected.

### 2026-12-01 — v6 rib-spacing profile + embedded Fusion teeth; M14
- `geometry.spacing_map` + `Shape.rib_spacing` in placement 'arcN' (forward map for teeth, inverse for the rib-path check);
  wrappers pass `rib_phase` and `rib_spacing` through.
- `fusion_template`: for 'arcN' the kernel's exact tooth points are embedded (TEETH table); the Fusion script only draws and lofts.
- M14 = M11 + step-7 layout: kernel = probe (4e-5 mm); front 18/19, 3/4 19/19, rib lines 49.6 %. M03/M11 verify unchanged.
