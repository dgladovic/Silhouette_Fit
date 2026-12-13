# Silhouette Fit — progress notes

Goal: find the curve parameters for the generative lamp shade so the model generated in Fusion 360
matches the reference drawing (front + right view canvases) — outline **and** the twist of the ribs.

Shade height is 190 mm (the shade only, not the base). The lamp has 4-fold symmetry (4 lobes),
so the front and right views show the same outline.

> **Reference docs** (2026-11-23): `CLAUDE.md` → `docs/01_MODEL_AND_METHODS.md` (model + fit methods),
> `docs/02_PARAMETERS.md` (what each parameter does, incl. triangle size/count), `docs/03_SEGMENTS.md`
> (segments S1–S5, targets, status), `docs/04_AGENT_WORKFLOW.md` (multi-agent loop, phase plan).
> This file stays the running log + current best numbers.

---

## How the model works (same maths as the Fusion scripts)

At every height `z` (0–190 mm) the cross-section is a 4-petal rose, scaled and rotated:

```
r(θ)  = r0(z) · (1 + k(z)·cos 4θ) / (1 + k(z))      r0 = petal-tip radius, k = lobe depth (shape_ratio)
twist = twist(z / 190)                                 whole section rotated about Z
```

- `r0(z)` — Bezier `BEZIER_CONTROL_POINTS` (radius mm, height mm), evaluated by height.
- `twist(t)` — Bezier `twist_points` (height fraction, degrees), via `calculate_bezier_twist2`.
- `k(z)` — lobe depth curve `LOBE_DEPTH_Z / LOBE_DEPTH_K` (Catmull-Rom through 6 values), `shape_ratio_at(z)`.
- Ribs: triangles (Grasshoper_full: 22 per quarter, 9 mm wide, 3 mm tall) or a continuous pleated wall
  (LampWall: 45 ribs per quarter, 1.5 mm tall). Ribs keep their **arc-length** position inside their quarter.

`model.py` is a Python replica of this geometry. It has been checked against Fusion: the bodies sliced in
Fusion (DumpCanvas) match the Python outline within 0.05 mm, and Fusion's own `calculate_bezier_twist2`
and `shape_ratio_at` give the model's values within 0.01°.

---

## Current status (best result so far)

| Check | Result |
|---|---|
| **Active fit** | **joint fit to both drawings** (`fit_ribs_result.json`; front-only kept as `fit_ribs_result_front_only.json`) |
| Outline vs front canvas (every 2 mm) | max 1.24 mm (triangles), 0.26 mm (LampWall) |
| Drawn ribs vs model ribs, every 10 mm (15 traced ribs, 190 checkpoints) | mean 0.82 mm, 73 % within 1 mm, worst 4.3 mm |
| Outline vs 3/4 drawing | mean 0.70 mm, max 3.3 mm |
| Twist | 0° → 88.6° |

Full per-rib table: `checkpoints_report.txt`. Picture: `checkpoints.png` (green = drawn rib, red = model rib).

Not yet verified in Fusion with these exact values (last Fusion check was on an earlier fit).

---

## Scripts

| File | What it does |
|---|---|
| `Grasshoper_full/` | Fusion script: the quarter lamp with triangle ribs — **current fitted values** |
| `Grasshoper_TwoTriangles/` | Fusion debug script: only the first + last triangle of each of the 4 quarters |
| `LampWall/` | Fusion script + `lamp_wall.py`: continuous pleated wall → STL → inserted as mesh. Standalone: `python lamp_wall.py` |
| `DumpCanvas/` | Fusion script: writes `fusion_dump.txt` (canvas placement/scale + real body outline every 5 mm) |
| `model.py` | Python replica of the geometry (section, twist, lobe depth, triangles / wall) |
| `measure_canvas.py` | Canvas → mm calibration (from `fusion_dump.txt`), writes `silhouette_front.csv`, `rib_slope_center.csv` |
| `checkpoints.py` | Traces drawn ribs, prints the **10 mm checkpoint table** for the current fit |
| `fit_ribs.py` | Main fitter: profile + twist + lobe depth vs outline and traced ribs → `fit_ribs_result.json` |
| `apply_ribs_fit.py` | Writes `fit_ribs_result.json` into all three Fusion scripts (+ refits the LampWall profile) |
| `fit.py` | Older fitter: outline + centre-line rib slope only (`--wall`, `--section=`, `--ktop=`, `--out=`) |
| `expected_triangles.py` | Where the TwoTriangles bodies should land in front/right view |
| `render_folds.py`, `rib_error_map.py`, `trace_ribs.py` | Diagnostics: fold lines, rib-angle error map, single-rib traces |
| `section_experiment.py`, `ktop_experiment.py` | Experiments on the cross-section shape (results in `experiments/`) |

Typical loop:

```bash
python checkpoints.py        # evaluate current values every 10 mm
python fit_ribs.py           # fit again (continues from fit_ribs_result.json)
python apply_ribs_fit.py     # write the result into the Fusion scripts
python expected_triangles.py # images to compare with Fusion
```

---

## What was tried (in order) and what we learned

1. **Outline-only fit (constant k = 0.2).** Outline fitted to 0.1 mm, twist from the rib slope on the
   centre line. Outline was great, but outline alone cannot separate profile from twist from section shape.
2. **Front view of a single quarter is misleading.** The generated quarter turns away from the front
   camera; only the right view (or 4 quarters) shows the full outline.
3. **Canvas calibration.** The Fusion canvases were 226.75 × 260.08 mm — 2.2 % squeezed horizontally.
   Recalibrated from `fusion_dump.txt` (`measure_canvas.py`). The canvases are also mirrored left–right
   (negative scale) compared with the original drawing.
4. **Fold lines.** Hidden-line render of the model puts its folds on the drawing's folds within ~1 mm.
   A rib (or the first triangle) is *not* supposed to follow the outline or fold — it leaves the outline as
   the lobe twists (the drawing's own ribs do the same).
5. **Cross-section shape test** (`section_experiment.py`): rose k = 0.12 / 0.20 / 0.28 and "star nozzle"
   (union of 4 circles) d = 0.3 / 0.4 / 0.5. Rose k = 0.20 was best; star nozzle 2–4× worse.
6. **Lobe depth towards the rim** (`ktop_experiment.py`): 0.20 → 0.15 above 120 mm helped the top band.
7. **10 mm checkpoint fit** (`checkpoints.py`, `fit_ribs.py`): trace 15 drawn ribs from the bottom rim,
   require the model rib from the same start to stay on it. Fitting profile + twist + 6-point lobe depth
   together: rib error 2.68 mm → 0.78 mm, within-1 mm 18 % → 74 %.
   Fixes along the way: tracer limited to 2 px/row (no line hopping), model rib starts exactly at the
   traced start point, twist control-point t kept in 0..1 (Fusion's lookup needs that).

## Open issues / what to try next

- **Remaining rib errors of 2–3 mm** around z = 70–130 mm on the ribs starting at x0 ≈ −71, 0, +20 mm,
  while neighbours are within 1 mm. Either the drawing is not exact there (it is an illustration) or the
  model misses something. Ideas:
  - rib spacing not uniform in arc length (e.g. equal angle, or denser near the creases);
  - section not exactly a rose: try `r = 1 + a·cos4θ + b·cos8θ` (one extra harmonic) fitted with the ribs;
  - more lobe-depth nodes (8–10) or a 7-point twist (tried once: tiny gain).
- **Second view** — done and applied, see "3/4 view check" below.
- **Verify in Fusion** with `Grasshoper_TwoTriangles` and the original drawing as canvas (not re-scaled).
  If the canvas is re-imported or re-scaled, run DumpCanvas and update `measure_canvas.py` first.
- The 3/4 drawing shows the base slightly off the shade axis (~1.7 mm) — the base is excluded from scoring.

## 3/4 view check (`reference/view34_drawing.png`, scripts in `views/`)

The drawing is a near-orthographic view from ~22° above (vertical base sides stay parallel).

1. **Camera only, shape unchanged** (`python views/fit_view34.py`): fits rotation, elevation, scale,
   position and mild perspective (camera ≈ 4.5 m away). Shade outline error: **mean 0.62 mm, 95 % 2.1 mm,
   max 2.95 mm** (LampWall geometry). Independent confirmation that profile + twist + lobe depth are right.
   Result: `views/view34/camera.json`, overlay `views/view34/overlay_camera_only.png`.
2. **Joint fit to both drawings** (`python views/fit_joint.py`): front outline + 10 mm rib checkpoints +
   3/4 outline (row-by-row edges, triangle geometry, all 4 quarters), camera free.

| | Front outline max | Ribs mean / within 1 mm | 3/4 outline mean / max |
|---|---|---|---|
| Current scripts (front-only fit) | 0.68 mm | 0.78 mm / 74 % | 1.22 / 5.66 mm |
| Joint fit (`views/view34/joint_result.json`) | 1.23 mm | 0.82 mm / 73 % | 0.70 / 3.32 mm |

The joint fit halves the 3/4 error but loosens the front outline by ~0.5 mm. **It is now the active fit**
(applied with `python views/fit_joint.py --apply`; the front-only fit is kept as
`fit_ribs_result_front_only.json` — copy it back to `fit_ribs_result.json` and run `apply_ribs_fit.py` to return). Comparison picture: `views/view34/compare_current_vs_joint.png`.

Ideas: weight the two views differently (`W34` in `fit_joint.py`); the two drawings may simply not be
100 % consistent with each other (both are illustrations).

- The FulLTextureLamp script used the S-curve twist (`k1 = 0, k2 = 0.8`) on the *profile Bezier parameter*
  instead of the height; its hand-tuned angles agree with the fitted twist within ~2° at every 10 %.

---

## Model study (docs/05_EXPERIMENTS.md) — completed 2026-11-24

10 model setups (the user's scenarios M01–M05 + new M06–M10) × E0 fit + E1–E6 sweeps, shared kernel `models/_common/`
(v3), every model with its own `PROGRESS.md` history. Results: `judge/RESULTS.md`, local page `judge/results.html`.

| Rank | Model | Front / 3/4 (of 19) | Ribs | Params |
|---|---|---|---|---|
| 1 | M03 custom spline + 2D Bézier radius + cubic twist at Bézier t | 14 / 14 | 0.43 mm, 92 % ≤ 1 mm | 16 |
| 2 | M02 custom spline + keyframe radius + 5-pt Bézier twist | 14 / 13 | 0.47 mm, 91 % | 19 |
| 3 | M07 rose + 8θ harmonic + 10 mm knots | 13 / 13 | 0.43 mm, 90 % | 52 |
| — | (before the study, active fit M05, same scoring) | 4 / — | 0.82 mm | 27 |

Findings: base shape decides most (custom spline / rose+8θ ≫ plain rose); the drawn lamp is rotated ≈ −1.4° (free
orientation offset); twist is the most sensitive parameter; triangle count/width/height and sections mostly shift the
outline. Still failing: S01 rim edge and parts of the waist S08–S11.
**Not yet done:** the active fit (`fit_ribs_result.json`, Fusion scripts in the repo root) is unchanged — still M05.
F2 done: Fusion builds of M03 / M02 match the kernel within 0.007 / 0.21 mm. Next: the user picks the model.

## 2026-11-24 — M03 is the active model
User chose M03. `ACTIVE_MODEL.json` points to `models/M03_spline_bez2d`; Fusion script `models/M03_spline_bez2d/fusion/M03/`. Old M05 pipeline kept as reference (backup in `work/history/`). Next: segment loop on S01 and S08–S11 (docs/04).

## 2026-11-29 — M11 (Rhino/Grasshopper-style NURBS section) beats M03
Kernel v4 (rib placement by NURBS parameter u; other models unchanged, gate passed). M11: front 18/19, 3/4 16/19, ribs 0.28 mm (M03: 15/19, 14/19, 0.40). Verified. Gain mostly from fitting the base shape. Next: Fusion build F3 of M11, then decide whether M11 becomes the active model.

## 2026-11-29 — M12 control: fitted custom spline
Front 19/19 but 3/4 10/19 (overfits the front). Judge: M11 0.802 > M12 0.725 > M03 0.706. M11 Fusion build verified (F3, 0.011 mm). Recommendation: make M11 the active model (user decision pending).

## 2026-11-29 — M11 is the active model
User switched from M03 to M11 (`ACTIVE_MODEL.json`, CLAUDE.md rule 3). Next: segment loop on S10.

## 2026-11-29 — M11 final
User kept M11 as is (front 18/19, 3/4 16/19). S10 recorded as the drawing's limit beside the crossing fold (two neighbouring ribs off in opposite directions, see work/probes/s10_view/). The S10 candidate (verified) was not applied.

## 2026-11-30 — kernel v5 (3/4 camera fix): all 12 models re-run
The 3/4 camera calibration had been stopping early in every model. Fixed (multi-start, coarse-to-fine), all models re-run and verified. **M11: front 18/19, 3/4 19/19, judge 0.850 (rank 1)**; M12 0.820, M03 0.804. Results: judge/RESULTS.md, judge/results.html.

## 2026-11-30 — where we stand: line fit ("every rib in its band"), in progress
- Active model: **M11** (front 18/19, 3/4 19/19 on the outline/path metrics, Fusion-verified). Unchanged.
- New: `InsertCanvases/` Fusion script (front + 3/4 canvases, calibrated; untested in Fusion).
- New approach (docs/06_LINE_FIT.md): compare the model's discrete rib lines (valleys + ridges, hidden-line render) with the
  drawn lines. Findings: ≈ 23 ribs/quarter at every height; the ribs turn ≈ 5° less than the lobes (phase drift);
  H 2.0 mm best. Step 3 (phase + drift): front contained 34.8 → 54.8 %, but its 3/4 camera move broke the 3/4 outline.
- Next: refit with the outline camera fixed, then free base/twist in the line objective; then kernel + Fusion.

## 2026-11-30 (end of day) — line fit status
- 3/4 camera fixed (user decision). Step 3b: phase + drift on both views → front 40 %, 3/4 77 % contained; the two drawings
  disagree by ≈ 1/8 rib above the waist. Step 4A (width distribution + H): 58.8 % combined, no real gain.
- Decision: the **front drawing is the reference** for rib placement; 3/4 becomes a check.
- Step 4B (twist + base) was still running at the end of the session → `work/probes/lines/step4_result.json`.
- Tomorrow: read 4B, then the front-reference fit (docs/06_LINE_FIT.md "Next").

## 2026-12-01 — M14 is the active model
User switched from M11 to M14 (M11 shape + 23 arc ribs with a spacing profile, no drift). Front 18/19, 3/4 19/19, traced ribs 0.31 mm, front rib lines 49.6 % within 0.3 mm (M11 34.8 %), Fusion F4-1 within 0.012 mm. H(z) tested and not adopted. Next: waist "drift and come back" spots.

## 2026-12-01 — quality checks re-evaluated
Rib-line check made two-sided (recall + precision → F1); M14 F1 50.8 % at 0.3 mm. All levers plateau at ≈ 51 % (waist, twist, rib height, calibration). Proposal to user: bar = 80 % F1 at 0.5 mm (≈ line width), joint fit, better reference for the strict 0.3 mm level. See docs/06.

- 2026-12-01 (late): rounded-rib line renderer (`work/probes/lines/rounded.py`) + profile x phase scan (`scan_rounded.py`).
  Hypothesis not confirmed in its first form (no single phase for both views, front not above sharp). Details docs/06. Active model unchanged (M14).

- 2026-12-13: rib map in model coordinates -> real rib drift (~0.67 rib over the height, upper half), drawn lines are groove
  PAIRS (~0.25 rib apart), quarters not identical. Pair model joint fit: front F1@0.5 67.8 %, 3/4 76.4 %. Details docs/06. Active model unchanged (M14).

- 2026-12-13 (2): front-first rib layout field (icp_field.py) + real rounded-groove ribs: front F1@0.5 63.4 -> 77.1 %, @0.3 ~51 -> 69.3 %,
  3/4 59.4 -> 76 %. Not yet 80 %; weakest S11–S14. Probe only, active model unchanged (M14). Details docs/06.

- 2026-12-13 (3): groove-width field + hold-out validation. Fine fields 86 % front were mostly overfit; validated
  (2 ribs x 10 mm layout + groove width) front F1@0.5 79.1 %, held-out recall 68 -> 78 %. Probe only; M14 active. Details docs/06.

- 2026-12-13 (4): front bar reached (85.1 % F1@0.5, hold-out 79–80 %). Candidate **M15** (models/M15_groove_field, Fusion
  script exported, all 4 quarters). Waiting for the user's Fusion build. M14 still active.

## 2026-12-13 (late) — candidate M16 (smooth groove ribs)
- After the F5-1 build of M15 (extra valley lines, bulges, rough twist): smooth tooth + C2 layout fields with a smoothness
  regulariser; new first check = front line count + line match (`work/probes/lines/line_count.py`); line rules (pen merge,
  top ramp, contour facing); rib placement rule = equal arc length (Grasshopper Divide Curve); photo check: photo conflicts with
  the drawings → drawings stay the reference (user).
- Candidate `work/candidates/20261213-2037_M16_smooth_groove` (models/M16_smooth_groove): count 73 %, match 83.1 %, front F1 82.8,
  3/4 74.8; smooth like M14. Regressions S14/S18/S19 (3/4, count, match). Needs: user Fusion build fusion/M16 + DumpCanvas, fit-verifier.
