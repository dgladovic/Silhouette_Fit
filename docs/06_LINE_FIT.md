# 6 — Line fit: every rib in its own band (started 2026-11-30)

Read this before working on rib placement, rib count, or anything about the drawn rib lines.

## Why
The study's "rib error" (docs/03, docs/05) followed continuous paths from traced start points. It never checked that the
model's **discrete ribs** sit on the drawn lines. A coloured render of M11 showed bands spilling past the outline and
not containing their lines. The user's reading of the drawing (confirmed): every rib is a triangle, so it shows **two
base lines (valleys, shared with the neighbours) and one ridge line (apex)**. Thick lines only mean a ridge and a valley
overlap or hide each other where the surface turns away; they carry no type information.

## Tools (`work/probes/lines/`, not in the kernel yet)
- `lines.py`: hidden-line renderer (valley + ridge polylines per tooth, tooth-id buffer, silhouette) for the front and 3/4
  views; line metric per 10 mm segment: drawn→model and model→drawn mean distance, and **contained** = share of drawn line
  points within 0.3 mm (front) / 0.6 mm (3/4, about 1.5 px) of a model line; overlays (`overlay`) and coloured bands (`bands`).
- `teeth_ext.py`: extension tooth layout: N full teeth per quarter, **phase**, **drift(z)** (rib phase change at
  z 0 / 63 / 127 / 190), width distribution (`param` / `angle` / `arc` / `mix`), apex height H, apex skew.
- `sweep.py`, `per_segment_N.py`, `phase_drift.py`, `step3.py` (+ JSON results and PNGs).

## Findings so far
| Step | Result |
|---|---|
| 1 Baseline M11 | front contained 32 %, drawn→model 0.65 mm (random lines would give ~18 %); model lines too dense at foot/neck and out of phase |
| 2 Sweep (phase re-optimised per level) | **N 22–23 best**; arc ≈ param > angle; **H 2.0 mm best**; symmetric apex best; phase alone 35 → 42 % |
| 2b Rib count per segment | best N is 22–23 at **every** height: no extra rib at the wide part, constant count (≈ 23/quarter, 92 total) |
| 2c Phase per segment | smooth drift +0.12 → −1.18 ribs bottom→top (N 23): **ribs turn ≈ 5° less than the lobes** |
| 3 Fit phase + drift + 3/4 azimuth | front **34.8 → 54.8 %**, drawn→model 0.56 → **0.34 mm**; 3/4 67.9 → 76.7 % **but** the azimuth moved −1.24° and doubled the 3/4 outline error (0.33 → 0.62 mm): not acceptable as is |
| 3b Phase + drift, 3/4 camera FIXED | combined best: front 40.0 %, 3/4 76.9 %. The views disagree by ≈ 1/8 rib (≈ 0.5°) above the waist: the 3/4-best layout gives S12–S16 96–98 % in 3/4 but 26–36 % in front, and the reverse |
| 4A + width distribution β and apex height H | 58.8 % combined (3b: 58.5 %): β ≈ 0 (uniform arc length), H ≈ 1.97 mm. **Width distribution does not resolve the conflict** |
| 4B + twist + base | never finished (killed at session end) |
| 5 FRONT reference (user decision): front lines = objective, 3/4 lines + outlines = guards | stage 1 (layout) 48.6 %, stage 2 (+ twist, base) **front 57.8 %**, drawn→model 0.33 mm; 3/4 lines 67.9 → 56.7 % (accepted: 3/4 = boundary check, option b) |
| Kernel v6 + M13 | placement 'arcN' with rib phase + drift in the kernel; M13 = M11 + step-5 layout. Kernel checks: front 14/19 (M11 18/19), traced-rib error 0.41 mm (M11 0.28), 3/4 19/19. ~~front 14/19~~ (computed without the drift: wrapper bug, fixed 2026-12-01). With the drift really applied: **front 4/19, traced-rib error 1.72 mm** (M11 0.28). |
| 6 zone-weighted (9 cells), + width warp γ | mean cell 56.3 → 59.3 % (probe, with drift) — superseded by the finding below |
| **Finding** | **The ribs do not drift.** Individual drawn lines stay with the lobes (M11 0.28 mm). The line metric's drift was an identity alias: the twist makes the front centre see a different part of the lobe at each height, so a height-dependent phase imitates a **rib spacing that varies around the lobe**. User's observation (M13 right where the surface faces the camera, wrong going around) matches. |

## Decisions (user, 2026-11-30)
- The 3/4 camera stays **fixed** at its outline-fitted value (kernel v5); letting the line fit move it (step 3) broke the 3/4 outline.
- **The front drawing is the reference for rib placement** (sharper: 0.14 mm/px vs 0.39 mm/px). The 3/4 view becomes a check,
  because the two illustrations disagree by ≈ 0.5° in rib phase, and the 3/4 azimuth is only known to about ±0.5° from the outline.

| 7 **no drift**, rib-spacing profile around the lobe (2 harmonics) + phase + H, M11 shape frozen | mean of 9 zones 32.2 (M11) → 42.0 (uniform) → **49.9 %**; waist centre/middle 16/8 → 45/47 %; traced ribs unchanged (0.28 mm); outlines slightly better; 3/4 lines 55 %. Rib width ±9 % around the lobe. User: "looks good, issues in some places, promising" |

| **M14** | M11 + step-7 layout in kernel v6 ('arcN' + spacing profile): front 18/19, 3/4 19/19, traced ribs 0.31 mm, outline max 0.32 mm, **rib lines 49.6 %**; Fusion script with exact embedded teeth |

| 8 variable apex height H(z) (4 knots, radius compensated) | H = 1.70 / 2.25 / 2.05 / 1.19 mm at z 0/63/127/190: 9-zone mean 49.9 → 51.8 % (mostly top-band sides). **Not adopted** (user 2026-12-01: not worth 4 parameters + a build) |

| Quality bar (user 2026-12-01) | first ≥ 90 %, then lowered to **≥ 80 %** front rib lines; ceiling test: metric reaches 100 % against a synthetic drawing of the model itself, but 0.05 rib (0.2°) error → 70 %, 0.1 rib → 34 % |
| 9 waist corrections (local twist + v/s) | 49.9 → 50.6 % (all starts agree): no local waist fix |
| Calibration check | front canvas calibration is exactly optimal (±0.15 mm / ±0.2 % scale only lose) |
| 10 full-height twist correction (knots every 19 mm) | 49.9 → 51.7 % (corrections ≤ 0.5°) |
| Gap alternation | drawing alternates like triangle ribs (0.42/0.41/0.69 vs model 0.46/0.42/0.79): valley + ridge reading confirmed |
| **Two-sided check** | recall-only 'contained' never penalised extra model lines. New: precision + **F1**. M14: recall 49.6, precision 52.1, **F1 50.8 %**. N re-test with F1: **23 clearly best** (50.5 vs 41–42 for 22/24) |
| Assessment | every lever plateaus at ≈ 51 %; consistent with the traced-rib error 0.31 mm. 80 % at 0.3 mm needs ≈ 0.15 mm mean rib error, at/below the reference's resolution (JPEG, 0.144 mm/px, 0.44 mm lines, tracer spread 0.25 mm). Proposal: F1 as the official check at 0.3 and 0.5 mm, bar 80 % F1 at 0.5 mm; joint fit; better (vector / high-res) reference for the strict level |

## Next (2026-12-01)
Step 7: **no drift**; richer rib-spacing profile around the lobe (2–3 smooth terms, asymmetric allowed) + phase + H; front lines
with 9 equally weighted zones = objective; traced-rib check (≈ M11), 3/4 lines (boundary) and outlines = guards.

## Earlier plan (2026-11-30, superseded)
1. Read `step4_result.json` (stage B). If twist/base resolved the conflict, use it; if not, refit with the **front lines as the
   objective** (3/4 lines and both outlines as guards), starting from step 3 (front 54.8 %) and stage-B values.
2. Then free base/twist further in that front objective; check 3/4 lines and both outlines; show the coloured bands.
3. If it holds: move the extended layout (N 23, phase, drift, arc distribution, H) into the kernel + Fusion template,
   rebuild in Fusion (DumpCanvas + `InsertCanvases`), update M11.
GPU: not needed so far (render + metric ≈ 0.8 s; fits run in parallel processes). AMD on Windows → OpenGL (moderngl) if needed later.

## 2026-12-01 — breakthrough hypothesis: rounded ribs, view-dependent lines
- **Photos 2 and 4** (close-ups in the session): ribs are **scalloped**: wide rounded bright crests, narrow dark grooves; FDM
  layer lines (vase-mode print), so the ribs are in the CAD. Not sharp triangles.
- **Test** (`work/probes/lines/viewdep.py`): position of every drawn line across its model rib vs how much the surface faces
  the camera. Front: facing ≈ 1 → lines at ≈ 0.04 and 0.8–0.9 (both around the GROOVE); facing 0.5–0.7 → 0.04 and 0.46
  (groove + CREST middle). The second line moves with the viewing angle → the drawn lines are **view-dependent**: groove
  shoulders (creases) + occluding contours of the rounded crests (appear only at a slant). Explains the front/3/4 phase
  conflict (≈ 1/8 rib), the even ~50 % plateau, and M13 "right where facing, wrong around".
- **Ideas (unlimited resources), in order**: (1) rounded-rib profile (crest height, roundness, groove width) + a Make2D-style
  line renderer (visible creases + occluding contours, exact hidden lines); decisive test = ONE layout fits front AND 3/4
  → M15. (2) Photos as calibrated real-world views (perspective camera per photo; compare grooves). (3) Full rib map:
  order-preserving multi-line tracker in both views → infer the generating rule. (4) Search Grasshopper recipes
  (section type × rib displacement rule × graph-mapper types) with the new renderer. (5) GPU (OpenGL/moderngl, works on
  AMD/Windows) → global optimisation (CMA-ES, 30–50 params). (6) Blender render with photo-2 camera as a final check.
  (7) Printing constraints (groove = extrusion width?) as hints.

## 2026-12-01 (late) — first test of the rounded-rib hypothesis: NOT confirmed yet
- New renderer `work/probes/lines/rounded.py`: rib profile = V groove (width g, shoulder height hs) + crest (1 - u^p);
  lines = visible creases + occluding contours (image-space depth/surface jumps) + outline. Sharp teeth through it reproduce
  lines.py (front F1@0.5 63.4 vs 65.2 %, 3/4 F1@0.6 59.4 vs 59.7 %), ~1 s per render.
- `scan_rounded.py` (results `scan_rounded.json`): 16 profiles x 24 rib phases (whole-layout shift, ribs), both views.
  * sharp M14: front best 63.4 @ 0, 3/4 best 72.2 @ -0.417 (front there 53.9) -> the two views still want different phases.
  * rounded profiles: front best 53-63 % (never above sharp), 3/4 best 62-71 %; phase gap 0.125-0.5 rib in all of them.
  * contours alone: ~25 % -> the drawn lines are mostly creases, not crest contours.
- Conclusion so far: a rounded profile with this line set does NOT give one phase for both views and does not lift the front.
  Open: (a) why the 3/4 prefers a ~0.4-0.6 rib shift (valley/ridge swap? 3/4 camera rib-level registration?);
  (b) finer profile families (asymmetric crest, groove offset from the valley); (c) ideas 2-4 in the list above.

## 2026-12-13 — rib map: drift is real, lines come in groove PAIRS, quarters differ
Scripts in `work/probes/lines/`: `diag34.py`, `quarter_phase.py`, `ribmap.py` (+ `ribmap_q*.png`), `slopes.py`,
`drift_test.py`, `pair_quarter.py`, `pair_fit.py` (+ `pair_fit.json`). `rounded.py` now takes free line positions
(`tlines`) and one phase per quarter.
1. **Rib map** (drawn line points in M14 surface coordinates, rib index x z): the drawn lines are smooth curves SLANTED
   against the model ribs. Both views agree in the upper half: about -0.3 to -0.9 rib / 100 mm, ~0 below z 30;
   integrated D(z) = 0, -0.015, -0.105, -0.195, -0.30, -0.465, -0.615, -0.665 rib at z 0, 30, …, 180, 190.
   With D(z) applied the map lines are vertical (slope -0.4 -> ~0). The earlier "no drift" (M13) was hidden by rib identity.
2. **About 2 drawn lines per rib in both views (1.8–2.2), but close together** (~0.2–0.3 rib apart, then a wide empty gap) = the
   two edges of a narrow groove, crest without a line (photo 2). The model's valley + ridge lines are 0.5 apart -> can hit
   only one of each pair -> the ~50–65 % plateau.
3. With drift + pair lines, the best phase per quarter is **consistent over height**, and the quarter-to-quarter step agrees
   in both views (q1 -> q2 ≈ 0.65 rib) -> **the 4 quarters are not identical copies** (geometric, both views agree).
   A constant 3/4-only offset of ~0.24–0.32 rib (~1–1.25° lamp rotation in the 3/4 camera) remains.
4. **Joint fit** (`pair_fit.py`: 4 quarter phases, drift scale a, pair width g, 3/4 offset d34; M14 surface unchanged):
   front F1@0.5 63.4 -> **67.8 %**, 3/4 F1@0.6 59.4 -> **76.4 %** (a 1.06, g 0.29, d34 0.32, phases -0.33/-0.47/+0.10/-0.10).
   Not yet 80 % on the front. Open: d34 conflicts with the "3/4 camera fixed" decision (needs the user's call);
   per-quarter (non-4-fold) ribs mean Fusion would have to build all 4 quarters.

## 2026-12-13 (2) — front-first layout field + real rounded-groove ribs: front 63.4 -> 77 %
`work/probes/lines/icp_field.py` (env: ICP_DU/ICP_DZ knot spacing, ICP_LINES pair|three, ICP_ROUND 'hs,p', ICP_START, ICP_TAG):
every rib shifts along the section by a smooth field delta(u, z); fitted by ICP in surface coordinates (residual of drawn
points to the nearest groove line, cell medians, Gaussian smoothing), FRONT drives the field, 3/4 fills unseen cells
(weight 1/5) and sets d34; steps kept only if front F1 + 0.3 x 3/4 F1 improves.
| model (all: M14 surface + field) | front F1@0.5 | front F1@0.3 | 3/4 F1@0.6 |
|---|---|---|---|
| M14 (active) | 63.4 | ~51 | 59.4 |
| pair_fit (4 quarter phases + drift) | 67.5 | – | 76.1 |
| field 2 ribs x 10 mm, pair lines (`icp_field.json`) | 73.9 | 60.8 | 74.8 |
| field 1 rib x 5 mm, pair lines (`icp_field_fine.json`) | 74.8 | 66.3 | 76.0 |
| same field, REAL groove geometry g 0.27 hs 0.3 p 2.5 + crest contours | 76.5 | 68.4 | 76.1 |
| same, profile hs 0.3 p 4 H x1.0 (best of a 27-profile scan) | **77.1** | **69.3** | – |
- Three lines per rib (pair + crest line at 0.5): recall 84 % but precision 60 % -> F1 70.4; crest line drawn only in
  patches (mostly z > 140), not explained by surface facing (tested tau 0.5–0.9: no gain). Left out.
- Contours matter with real geometry (without them 70–72 %): the crest outlines are part of the drawing.
- Weakest heights: S11–S14 (z 100–140), recall 66–72 %. The drawing shows grey shaded bands at folds there.
- Caveats: the field has ~3.6k values fitted to the same drawing (smoothed; the 3/4, mostly not driving it, also rose
  59 -> 76 %). Fusion would need all 4 quarters + the embedded tooth table + a groove profile. d34 (+0.26 rib, 3/4 only)
  still needs the user's decision (camera fixed rule).
- **Decision (user, 2026-12-13): the 3/4-only offset d34 is ALLOWED** (one orientation number for the 3/4 view; the 3/4
  camera itself stays fixed). Turn the field into a candidate (M15) only after a noticeable further improvement.

## 2026-12-13 (3) — z 100–140 and the groove width; HOLD-OUT test (what generalises)
- z 100–140 (S11–S14): the drawing shows EVENLY spaced lines there (~0.5 rib apart), not close pairs -> the groove width
  varies. `icp_field.py` now also fits a groove-width field GW(u, z) (ICP_GFIELD=1; `rounded.py` takes a per-tooth
  groove width 'gmap').
- Fine fields (1 rib x 5 mm) reach front F1@0.5 **86.0 %** (@0.3 78.5 %), but the **hold-out test** (fit on a checkerboard
  of 4 ribs x 20 mm blocks, score recall on the unseen blocks; ICP_HOLD=1) shows this is mostly overfitting:
  | fields | front recall held-out: start -> end | fitted blocks end |
  |---|---|---|
  | layout 1 x 5 | 62.7 -> 66.3 | 79.9 |
  | layout 1 x 5 + groove 1 x 5 | -> 66.9 | 81.5 |
  | layout 2 x 10 | 63.1 -> 68.2 | 73.3 |
  | layout 4 x 20 | 65.0 -> 68.5 | 70.0 |
  | layout 8 x 30 | 63.4 -> 67.8 | 67.7 |
  | layout 4 x 20 + groove 4 x 20 | 68.5 -> **75.1** | 75.3 |
  | layout 2 x 10 + groove 2 x 10 | 68.2 -> **77.9** | 85.8 |
  -> real, predictable structure: a smooth layout field (~+4–5) and a smooth groove-width field (~+7–10).
- **Honest full fits** (all data): 2 x 10 both fields (`icp_field_c210_gw.json`): front F1@0.5 **79.1 %** (@0.3 65.9 %),
  3/4 75.0 %; segments 72 69 69 68 70 73 87 92 94 93 87 85 83 80 81 79 78 68 80. 4 x 20 both (`icp_field_c420_gw.json`):
  front 77.3 %, 3/4 **78.9 %**, bottom S01–S05 64–70 % (too stiff there).
- Groove width (2 x 10 fit): fraction of the rib pitch median 0.32 (10–90 %: 0.26–0.44), wider at z 85–145 (0.35–0.38).
  Weak link to surface facing (front +0.24, 3/4 -0.24) -> mostly not a view effect. NOT a constant width in mm
  (corr with 1/pitch -0.02; mm spread 33 % > fraction spread 23 %).

## 2026-12-13 (4) — 80 % reached; candidate M15
- Bottom band: the layout was half a line spacing out (ICP cannot decide the direction) -> `flip_search.py`: per block
  (4 ribs x 20 mm, > 35 % missed) try shifts -0.25 / +0.25 / +0.5 rib, keep if front F1 rises; then polish (ICP layout +
  groove). Full data: front F1@0.5 **85.1 %**, @0.3 74.7 %, 3/4 73.7 %. Whole pipeline on the hold-out checkerboard:
  unseen blocks recall **80.5 %**, F1 79.1 % -> the bar holds on data the fit never saw.
- **Candidate M15** (`models/M15_groove_field`, `work/candidates/20261213-1534_M15_groove_field`): as built 85.0 / 74.6 / 73.7 %.
  Front better in all 19 segments; 3/4 worse in S14 (84 -> 67) and S19 (86 -> 81).

## 2026-12-13 (evening) — Fusion build F5-1, M15b smoothness, LINE COUNT = FIRST CHECK

**Rule (user):** for every method or fit, the first check is that the number of lines seen in the FRONT matches the drawing,
per height. Only then F1 / 3/4 / outline. Tool: `work/probes/lines/line_count.py` (rows of the front view, central 70 % of the
half width, runs closer than 3 px merged, model lines dilated to 3 px = drawn line width, median 3 px).

**F5-1 (user build of M15):** outline = model (≤ 0.06 mm). Seen: too many lines in the valleys (straight wall + crest = shoulder
edges), local bulges, twist not smooth. → M15b:
- smooth tooth: the piecewise profile convolved with a Gaussian (σ 0.06 rib), `rounded.py` `sigma` / `smooth_h`, power remap for
  the local groove width. Cost on the M15 layout: front F1 85.0 → 84.7, 3/4 73.7 → 73.6.
- smooth layout: C² field (`smoothfield.py`, periodic cubic in u, cubic in z) + regulariser in the ICP (`ICP_INTERP=cubic`,
  `ICP_REG=lz,lu,smax`, `ICP_SIGMA`). Smoothing AFTER the fit kills the front (λ 0.3: 72 %); inside the fit:
  best `ICP_REG=0.1,0.01,0.25` (icp_field_sm_e): front 84.4 (@0.3 72.0), 3/4 75.1, rib bend p99/max 0.020/0.025 mm/mm²
  (M14 0.019, M15 0.045/0.132), tooth width 0.72–1.30 × M14 (M15 0.49–1.44). Penalising variation AROUND the lamp (lu) costs
  the front most; along z costs ~nothing. Tooth height ∝ width does not reduce the apex stand-out (dropped).
- local 3/4 repair under the smoothness limits (`s14_smooth.py`): 3/4 S14 69 → 76, S19 81 → 84, front 84.4 → 84.8.

**Line count (front, central 70 %, model 3 px), drawn / model per segment:**
- M14: +3.8 lines per row, 21 % of rows within ±1. M15: +1.7, 51 % (S04–S07 +2..4, S15 +5, S19 +7 too many; S09–S13 match).
- Split: groove-edge lines alone match the lower half but are too FEW at the top (S19 28 vs 32); contour lines (rib hiding
  the next rib) add 10–20 per row near the bottom and top → too many. Dropping a groove line within 1.75 mm of a contour
  (artist draws one line there): count +0.5, 54 % within ±1, F1 83.5; still +4 in S06–S08 and +7 in S19.
- So the line count is NOT matched yet by any model: this is now the first problem to solve.
- **Drawn lines per visible rib** (`lines_per_rib.py`, central 70 %): S01–S07 ≈ 1.4, S08 1.7, **S09–S12 2.0** (the pair),
  S13 1.8, S14 1.5, S15–S18 ≈ 1.3, **S19 1.0**. The drawn count stays 37–46 per row while the ribs crossed go 19 (waist) → 31
  (bottom / top): where ribs look narrow, the groove pair is drawn as ONE line.
- **Pen-merge hypothesis** (`pen_merge.py`, M15 layout, no refit): model groove lines closer than d px in a row → one line.
  d 10 px (1.46 mm): count +0.54, rows within ±1 64 % (from 51), front F1 85.8 (from 85.0). Still wrong: S15 +5, S19 +5,
  S02 −2. Next: refit the layout WITH the merge rule, line count as the gate, then smoothness / 3/4.
- **Refit with the pen rule** (`icp_field.py` `ICP_PEN_MM=1.46`, count gate in the score `ICP_WCOUNT=1`, start
  icp_field_sm_e_rep = smooth fit + 3/4 repair; result icp_field_pen146.json): line count rows within ±1 **66 %** (M15 51 %),
  mean diff +0.01; front F1 81.8 (@0.3 66.7), 3/4 75.0. The ICP hardly moves (1 step kept): the layout already sits where the
  lines are; what is left is which lines exist. Per segment rows ok: 37 43 62 99 88 69 75 56 57 99 100 100 68 53 **4** 57 78 50 61.
- Pen rule on ALL lines (contours too): worse (57 %). Pen width 1.46 mm is the best (1.0: 52 %, 1.75: 46 %).
- **S15** (z 145 row): groove lines match the drawing line for line (38 vs 39, positions within a few px); the extra 5 are
  contour lines in the middle of the row, between groove lines, where the drawing has none. A higher contour threshold
  (ds_thr 0.5 rib) fixes S14/S15 (90 / 69 %) but breaks S16–S18 (16–24 %), where the drawn lines ARE contours. Not one global
  setting; open question what decides where the artist draws a contour.
- **Step 1, which contours does the artist draw** (`contour_study.py`, `contour_facing.py`, front, contour px > 0.7 mm from a
  groove line): not decided by hidden jump or row position alone (those are proxies), but by **surface facing** at the
  occluding rib: facing < 0.4 → ~100 % drawn, 0.4–0.7 → ~50 %, ≥ 0.7 → 5–14 %, whatever the jump. Line inventory per segment
  (`line_inventory.py`, rows, match ≤ 0.7 mm along the row): drawn contours have median facing 0.2–0.5, extra ones 0.55–0.7
  in every segment → contour rule **facing < ~0.6** (`contour_facing_rule.py`: S14/S15 rows ok 90/81 %).
- But a rule on contours alone cannot pass the count in S16–S18: there the **groove lines are misplaced** (S17: 742 groove
  lines on drawn lines, 405 extra; 23–28 % of drawn lines unexplained), and the contours were standing in for them. Same at the
  bottom S01–S03 (36–37 % of drawn lines unexplained, 560–660 extra groove lines). The waist S09–S15 is fine (4–12 % missed).
  The line count alone can pass with lines in the wrong place → the first check should be **count AND correspondence**
  (inventory: % of drawn lines with a model line within 0.7 mm along the row, per segment).
- **Bottom / top, where do the drawn lines sit** (`rib_position.py`): waist S09–S15 = two sharp peaks at t ≈ ±0.23 (the pair);
  S01–S07 and S16–S19 = smeared over the whole rib, crest included → the drawn lines do not keep step with the model ribs there.
- **Drawn line spacing on screen** (`line_spacing.py`): near-even along a row and smooth with height: 2.8 mm (S01) → 4.0 (S07–S09)
  → 3.5 (S13) → 2.5 (S17) → 1.75 mm (S19).
- **Correction:** the "1.4 lines per rib at bottom / top" from `lines_per_rib.py` was inflated: its ribs-crossed count picks up
  jumps near the lobes. Locally (`row_pitch.py`, drawn spacing vs model rib pitch in 8 bins along rows at z 15/45/85/115/165/185)
  the drawing shows ~2 lines per rib at the bottom and top too. What differs: the model's rib pitch on screen varies ~35 % along
  a row (z 165: 4.8–6.6 mm; z 15: 5.0–6.1 mm), the drawn spacing much less → the model's rib distribution over the lobes does
  not match the drawing at the bottom / top. The tooth-width limit 0.75–1.25 (smoothness) also stops the layout correcting it.
  The pen-merge rule rested on the inflated number; keep it only if it still helps once the layout is right.
- **Rib placement rule** (`place_rule.py`; the lamp was made in Grasshopper): drawn line centres in front rows back-projected
  onto the visible part of the model cross-section at that height, positions expressed in each rule's coordinate; every 2nd
  line = 1 rib; spread (MAD / median) of that spacing along the row:
  equal ARC LENGTH (GH Divide Curve) 2–3 % at the waist, 7–11 % at bottom / top, best at EVERY height; M14's warp just behind
  (2.6–14 %); equal NURBS u (GH Divide Domain) 5–25 %; equal angle (polar array) 9–26 %. → the ribs were most likely placed with
  Divide Curve. Median spacing of 2 lines = 1.00–1.04 rib at the waist, 1.09–1.13 at bottom / top, 1.8 at z 185: up there a
  growing share of groove pairs is drawn as ONE line (≈ 10 % at bottom / top, most of them at the very top).
- Fit check without field (`arc_vs_warp.py`, phase scan, smooth groove ribs): equal arc F1 54.0, match 50.5 % vs M14 warp F1 60.0,
  match 58.0 % (warp fitted together with drift / phase). The warp is a small tweak of equal arc. **Placement over the lobes
  does NOT explain the bottom / top mismatch** (corrects the previous bullet's hypothesis). Remaining candidates: rib drift /
  phase along the height at bottom / top, and partial pair merging (≈ 10 %).
- **Drift measured from the drawing** (`drift_map.py`): drawn and model line centres back-projected to equal-arc rib units,
  first-harmonic phase per 10 mm x 4-rib cell, drawn − model. First version compared drawn lines (incl. contours) with model
  GROOVE lines only → an apparent half-rib shift at the top (S18/S19 median −25/−28 %) = artefact of the contours.
  With model contours included: medians ≈ 0 at all heights (S16–S19: −1, 0, −1, −9 %); what is left are scattered cells off by
  ±0.35–0.5 rib (local half-rib aliasing) at the bottom (ribs 56, 76–80) and top. Drawn coherence R 0.5–0.6 at bottom / top,
  0.3–0.4 at the waist (evenly spaced pairs → phase unreliable there).
- **Applying the map to the field** (`apply_drift.py`, smoothed, `eval_field.py`, pen 1.46): sign confirmed (−1: F1 75.7);
  full map: count 68 %, match 78.5 %, front F1 79.1, 3/4 76.7 (from 66 / 79.8 / 81.8 / 75.0) — better S05–S07, S17–S18 and 3/4,
  worse at the waist; only cells with R ≥ 0.45: count 67 %, match 79.0, F1 79.8, 3/4 76.6. **Not a net front gain**: the cell
  corrections are too coarse; drift alone does not explain the bottom / top. Remaining open.
- **Block search, M15b version** (`block_search.py`: per 4-rib x 20 mm block with > 30 % missed drawn points, shifts
  {drift-map suggestion, ±0.25, +0.5}, tapered; kept only if line count and line match do not drop and 2·match + count + F1 +
  0.3·3/4 improves; smoothness limits bend ≤ 0.035, width 0.7–1.32). **Hold-out** (fit on half the blocks): 4 shifts kept,
  fitted blocks match 78.6 → 80.0, F1 81.5 → 82.5, count rows ok 66 → 74 % (all rows); **held-out blocks match 81.0 → 80.7,
  F1 81.9 → 81.3** → the shifts do not generalise: the remaining bottom / top errors are local, without a pattern.
- **Reference crops** (`ref_drawing_bands.png`, `ref_photo4_bands.png`): the photo shows identical ribs at all heights
  (rounded crest + narrow groove, even spacing). The drawing is clean at the waist but irregular at the bottom / top
  (uneven spacing, thick-thin pairs next to single lines, grey lines, a shaded band in the top-left lobe valley) →
  the illustrator stylised those zones; the last percent there is probably drawing style, not geometry.
- Block search on all blocks (icp_field_bs.json): 5 shifts (z 0–50, 160–190); count rows ok 66 → 73 %, match 79.8 → 80.8,
  front F1 81.8 → 82.1, 3/4 75.0 → 74.2; smoothness kept (bend max 0.033, width 0.79–1.30). Count per segment:
  51 82 93 100 88 94 75 57 57 99 100 100 65 51 3 65 75 60 70. Small, and per the hold-out not transferable → stop chasing the
  bottom / top in the drawing. Still failing the count: S15 (3 %), S14, S08–S09, S01 — S14/S15 are the contour lines
  (facing rule, a line-drawing rule only, no geometry change), S08/S09 and S01 not yet looked at.

### 2026-12-13 (late) — option 2 (all drawing segments equal) + option 3 (photo check, separate agent → work/probes/photos/)
- Line rules now in `icp_field.run_view`: pen merge `ICP_PEN_MM`, top ramp `ICP_PEN_TOP=z0,pen_at_190`, contour facing rule
  `ICP_FACING`. Best: pen 1.1 mm, ramp 175 → 2.2 mm at the rim, facing < 0.6.
  (pen 1.46 alone: S01–S04 and S16–S18 lose lines; pen 1.1 alone: S19 +6 lines; facing rule fixes S14/S15 from 51/3 to 87/76 %.)
- Groove width scan at the bottom / top (`gw_scale.py`): ×1.0 is best — the S01–S03 near-misses (extra model lines a median
  0.85 mm from a drawn line) are not a groove-width error; with drift ≈ 0 and the hold-out result, they behave like irregular
  line placement in the drawing.
- Refit under these rules (icp_field_rules.json, start icp_field_bs, smooth): no step kept (converged).
  **Gate: count rows within ±1 73 %, match 83.2 %**; front F1 82.8 (@0.3 68.4), 3/4 74.8.
  Count per segment: 92 96 100 97 26 58 31 85 74 99 100 100 51 60 46 51 74 71 73 — still failing S05–S07 (+1.7..2.3 lines)
  and S13–S16 (+1..1.5).
- **Option 3, photo check** (`work/probes/photos/README.md`, agent run): `reference/2.webp` (product shot with alpha = exact
  silhouette), camera fitted to the M14 silhouette with the 3/4 parametrisation: az 71.5°, el 9.9°, 4.32 px/mm, mirror +1,
  silhouette mean 0.73 mm (worst right edge S13/S14 −2.6/−4.2 mm, lobe crossing). Main metric = dominant rib frequency and
  phase of the photo brightness along rows in model rib coordinates (groove detection unreliable on the white lamp):
  - spacing: 1.0 cycle / model rib at S01–S15 (92 ribs, even, as the model); S16–S18 0.90–0.92 → ~10 % wider along the row
    at the top (same count → different slant / twist up there; small camera error not excluded).
  - phase photo − model: **M14 bottom +0.02…+0.06 rib (matches the real lamp)**; M15b (drawing-fitted layout) S03–S06
    **−0.30…−0.40 rib** → fitting the drawing's bottom moved the ribs AWAY from the real lamp (overlays confirm: M14 lines in
    the photo grooves, M15b on crests in the right half). Top: M14 drifts +0.1 → +0.3 rib with height (S12–S18) = a real offset.
  - Conclusion: the drawing's bottom irregularity is illustration style; the top mismatch is partly real geometry
    (spacing / slant + drift). The photo shows the side at az 71.5°, which overlaps mostly the 3/4 view, not the front.
- **Photo as a third view** (`work/probes/lines/photo_view.py`; `icp_field.py` `ICP_PHOTO` = update weight, `ICP_PHOTO_SCORE`;
  `PHOTO_CAM`): brightness f = 1 cycle/rib component in 4-rib windows along rows, circular mean per cell (10 mm x 4 ribs; window
  phases alone are noise). Sign checked (model +0.2 rib → offset −0.19). Cell agreement (|offset| < 0.15 rib):
  M14 36 %, c210_final 37 %, pen146 35 %, rules 37 % (mean |offset| 0.22–0.23 rib for all) — the offsets are a SMOOTH field
  drifting with height by up to ~1 rib, the same for every layout; the agent's "M14 bottom within 0.06 rib" was a row
  average of opposite offsets (M14 is 0.2–0.48 off at ribs 52–60, S03–S05).
- Camera refined with the ribs (`work/probes/photos/calib_ribs.py` → camera_2_ribs.json, silhouette kept ≤ 0.9 mm): mean |offset|
  0.228 → 0.194, agreement 36 → 45 %; structure remains (0.17–0.28 rib at S03–S13) → not a camera effect.
- **Photo vs drawings conflict:** ICP with the photo at weight 1: photo 26 → 29 %, drawings unchanged. Weight 20 (photo
  dominant): photo 26 → 66 %, but front F1 82.7 → 65.6, 3/4 74.7 → 70.9, count 70 → 61 %. The 3/4 drawing shows roughly the
  same side as the photo and also loses → the photo (2.webp) and the two drawings disagree about the rib layout on the same
  surface (by up to ~1 rib over the height). Possible causes: the photographed lamp is another size variant / production
  version, or the illustrations were drawn from a different model. Which reference is the truth is a user decision.
- **Decision (user, 2026-12-13): the DRAWINGS are the reference**; the photos are a visual check only.
- **Candidate M16** (`models/M16_smooth_groove`, `work/candidates/20261213-2037_M16_smooth_groove`): M14 + C2 layout and
  groove-width fields (fit icp_field_rules) + smooth tooth; Fusion = one closed spline per section, one loft (no tooth seams,
  no corner edges). As built vs M14: count 42 → 73 %, match 63.7 → 83.1 %, front F1 63.4 → 82.8, 3/4 59.4 → 74.8, outline
  0.085 / 0.353 mm, rib bend max 0.020 (≈ M14). Regressions: count S18, match S19, 3/4 S14 / S18 / S19. Awaiting Fusion build.
- **F6-1 (M16 build) + triangle question** (2026-12-13): see models/M16_smooth_groove/PROGRESS.md. Stand = symmetric triangles; shade waist lines consistent with symmetric triangles, bottom/top with groove pairs or asymmetric triangles; triangle profiles on the M16 layout score below M16 without a refit.
- **Triangle model fitted properly** (`icp_field.py` `ICP_TRI=1`: asymmetric triangle, lines at valley + apex, GW field =
  apex fraction; valley residuals → layout, apex − valley → apex field; same line rules, smoothness, count in the score).
  Starts: short steep face first (tri_start_i) → count 41 %, F1 74.2, 3/4 69.1; long face first (ii) → count 52 %, F1 62.3
  (no step kept); symmetric (a = 0.5) → count 60 %, F1 72.6, 3/4 70.1. M16: count 73 %, F1 82.8, 3/4 74.8.
- Triangles + flat gap, apex drawn only where facing < tau (`tri_gap_facing.py`): best count 64 %, match 74.4 %, F1 74.7,
  3/4 76.0. → sharp-triangle readings fit the drawing clearly worse than the smooth groove.
- **Crest shape** (`crest_shape.py`, M16 layout): crest exponent p 4 → 1 (full crest → straight flanks with a rounded apex)
  leaves match (83.0–83.1 %) and F1 (82.3–82.8) unchanged, 3/4 slightly better (75.6), but the line count drops 73 → 50 %
  (more contour lines from the pointier crests; a stricter facing rule does not recover it: 47–62 %). The drawing barely
  constrains the crest shape; the count gate prefers M16's full crest. The drawing's STAND (straight ribs) is symmetric
  triangles; the shade ribs are better explained by narrow grooves + rounded / full crests.

### 2026-12-13 (night) — line match → 100 % (user: non-negotiable)
- Unmatched drawn lines of M16 (`match_diag.py`): 16.9 % of drawn line centres; 99 % of them have a model line within 2 mm
  (51 % within 0.7–1.0 mm); darkness / width of the marks do not explain them → misplaced rib lines, not non-rib marks.
- The drawn lines themselves are smooth curves (`drawn_smooth.py`: 0 % of points > 0.35 mm off a smooth fit of their own
  line, 4.3 % on short pieces) → a smooth rib geometry CAN in principle match them.
- ICP limits: finer fields (1 rib x 10 / 5 mm, match in the score) 84.5 / 85.7 %; wider inlier window 86.2 %; no limits at
  all (front only, no smoothness, no count) 90.4 % with count 56 % → per-point nearest-line ICP cannot get there.
- **Trace-and-snap** (`snap_fit.py`): row-by-row line tracker (165 traced lines, 95.6 % of drawn points); each traced line
  assigned as a whole to one rib edge (majority), per-rib x 5 mm cells, no averaging across ribs. Without limits: match 91.9 %,
  count 73 %, F1 89.8 — but ribs broken (bend max 0.81, tooth width 0.06–1.95). With M16's smoothness after every step
  (icp_field_snap_r1.json; the run labels were swapped in the log — correction 2026-12-14): **match 90.0 %**, count 76 %, front F1 88.4, 3/4 74.7, bend max 0.022,
  width 0.75–1.30. Match per segment 83 80 80 85 90 91 93 94 96 98 100 96 93 90 90 92 96 92 73.
  Remaining misses: 98 % on traced lines, 51 % within 0.7–1.0 mm, 39 % 1.0–1.5 mm — reachable, held back by the smoothness
  limits, mostly S01–S04 and S19.

## 2026-12-14 — AXIS RULE (user): lines at the axis must be hit
**Rule.** In an orthographic view the image column through the lamp axis (x = 0; = the silhouette midpoint per row, exact
because the lamp is 180°-symmetric) shows the surface meridian facing the viewer: no foreshortening, no contour lines, no pen
merging, no camera unknowns. Every drawn rib line crossing the axis must have a model line there, and vice versa. Gate
order: (1) line count, (2) **axis hit**, (3) line match, then F1 / outline.
- Measure: `work/probes/lines/axis_check.py FIELD.json` — drawn line centre points within ±3 mm of the axis -> PERPENDICULAR
  distance to the nearest model line (hit <= 0.5 mm; along-row distance overstates it ~2x, the ribs cross the axis at a
  steep slant); model lines in the band with no drawn line = extras. Front and 3/4 (3/4 height from the rendered z image).
  Strip image: `axis_strip.py FIELD.json OUT.png [view]` (black drawn, red model, blue band; left = bottom third).
- Why it matters: off the axis a model line can sit next to the WRONG drawn line and still count as a match. At the axis
  M16 is half a rib out of phase at the bottom (S01–S03: red lines exactly between the black ones) although the line match
  there was 65–75 %.

| fit | front axis hit ≤0.5 | front S01–S03 | front S19 | 3/4 axis hit ≤0.5 | line match |
|---|---|---|---|---|---|
| M16 (icp_field_rules) | 73.5 % | 0 / 2 / 17 | 40 | 65.2 % | 83.1 % |
| snap smooth (snap_r1) | 87.7 % | 51 / 35 / 66 | 67 | 63.6 % | 90.0 % |
| snap smooth (snap_r2) | 88.1 % | 52 / 65 / 87 | 49 | 62.9 % | 89.0 % (count 78 %) |
| snap no limits (snap1) | 90.2 % | 71 / 100 / 100 | 46 | 64.2 % | 91.9 % |

3/4 axis weak in S07–S09 and S13–S16 for all fits (the snap fits the front only).
- snap_fit.py now: `SNAP_AXW` (axis-band points weight), `SNAP_AXS` (score = match + AXS x axis hit), `SNAP_END=z_lo,z_hi,wfac,smaxfac`
  (option 1, user 2026-12-14: smoothness relaxed only below z_lo / above z_hi — data weight and tooth-width limit ramp up to
  wfac / smaxfac at z 0 / 190); smoothfield.regularize takes a per-height tooth-width limit.
- What the axis shows at the bottom (`axis_zoom.py`, axis_zoom_bottom.png): NOT a phase error — at the axis the drawing has
  ONE line per rib, the model draws BOTH groove edges ~1 mm apart with the drawn line between them. Off the axis the
  foreshortened pair merges under the pen rule and "matches", so line count / match missed it. The drawing's bottom grooves
  are narrower than the model's.
- Runs from snap_r2 (`SNAP_REG=0.3,0,0.25`, axis weight 8, score = match + axis):
  - B, axis rule only: no step accepted (axis 88.1 %) — the snap pulls one edge onto the drawn line, nothing closes the groove.
  - A, + option 1 (`SNAP_END=40,165,8,2.5`): **front axis 91.9 %, S01–S12 all 100 %**; S13 81, S14 77, S15 86, S19 41.
    Match 88.7 %, count 78 % (S01 48, S16 31, S19 50), F1 88.4 / 3/4 73.5, 3/4 axis 61.5 %; bend max 0.027, tooth width
    0.49–1.46 (relaxed ends). icp_field_axisA.json.
  - S13–S14 at the axis: drawn = close pairs, model pairs ~0.5 mm beside them (mid-height smoothness holds it); S19: model
    lines half a spacing out of phase.
  - C, from A (axis weight 20, score = match + 2 x axis, `SNAP_END=40,160,8,2.5`): stalls — front axis 92.0 % (S13 80,
    S14 74, S15 85, S19 45), match 88.9 %, count 77 % (S01 55, S16 22, S19 44), F1 88.7 / 73.6, 3/4 axis 61.8 %, bend max
    0.035, width 0.46–1.49. icp_field_axisC.json. The nearest-edge snap cannot close grooves or fix a half-spacing phase.
- **Which edges does the drawing show? (Rhino Make2D draws only real edges + silhouettes; hidden lines removed; tangent
  edges optional.)** Test with the same fields, line kinds switched (`ICP_CREASES`):
  - groove RIM edges (2 per rib, current): count 76–78 %, match 89–90 %, front axis 88–92 %;
  - VALLEY edge only (= a Make2D of the smooth M16 as built: the only true edge is where two teeth meet): count 0 %,
    match 25 %, axis 16 % — rejected;
  - valley + rims (3 per rib): count 4–6 % (one line per rib too many) — rejected.
  -> the drawing's lines are edges at the groove rims, and there is NO edge at the groove bottom. The original surface is
  creased (or split into surfaces) at the rims. A line can exist without being drawn only by occlusion (handled), the drawing
  resolution merging close lines (pen rule), or hidden tangent edges (would remove BOTH rims, not one). One line per rib at
  the bottom axis therefore = the two rims closer than the pen width -> step 1 (merged valley: narrow groove).
  Note for Fusion: our build puts its only edge at the valley, the drawing has its edges at the rims.
- snap_fit.py: `SNAP_MERGE=1` (a traced line on the valley centre is assigned to the valley; it moves the valley and closes
  the groove to 0.7 x the pen-merge width), `SNAP_BANDS=z0,z1,wfac,smaxfac;...` (relaxed mid-height bands, 10 mm soft edges).
- D (from A; MERGE + `SNAP_END=40,160,8,2.5` + `SNAP_BANDS=120,155,8,2.5`, axis weight 8): **front axis 93.9 %** (S01–S12 100,
  S13 91, S14 85, S15 92, S16 98, S19 48), match 90.3 %, count 76 % (S01 75, S06 58, S07 37, S14 59, S16 46, S19 42),
  F1 89.2 / 73.5, 3/4 axis 63.1 %; bend max 0.036, tooth width 0.42–1.57. icp_field_axisD.json.
- E (from snap_r1; MERGE only, no relaxation): front axis 89.3 % (S01–S02 52 / 63 — merge alone does NOT fix the bottom; the
  smoothness limits block it), **count 80 %** (best so far), match 89.6 %, F1 88.7 / 74.6, bend 0.022, width 0.75–1.30.
  icp_field_axisE.json.

### 2026-12-14 — S19: the drawing's top lines are faint, the "top ramp" rule was compensating
- Axis S19 failed in every fit (41–60 %). With the top pen ramp off (`ICP_PEN_TOP=175,1.1` = constant 1.1 mm) fit D's
  front axis S19 = **100 %** (total 93.9 → 98.2 %), match 90.3 → 91.1 %, but the S19 line count fell to 0 %.
- Cause (`top_density.py`, `top_S19_drawing.png`): the front drawing's top is not pure black lines — lines fade towards the
  top (peak darkness median ~15–30 mid-height, 90 in S19; grey peaks >= 128: S17 5 %, S18 11 %, S19 21 %) and where lines are
  densest (left, x/hw ~ -0.6) they blur into a grey band. The dark mask (img < 128, used by line count / match) drops them:
  1.0 drawn line per row vs 5–6 model lines there. The 2.2 mm ramp merged model lines to imitate that loss. These are real
  lines (thin / anti-aliased / unresolved), not missing ones.
- With drawn lines from the contrast PEAKS (`axis_check.py` `AXIS_DRAWN=peaks`, peak_lines(): prominence 25, as D['points'])
  and NO ramp: the hole is gone (4.5–6.9 drawn vs 5–6 model per row, all bins within ~1 line); fit D: front axis 98.2 %
  (S19 100), count 78 % (S18 65, S19 52), match 90.9 %, F1 90.4. Peaks also move the count elsewhere (S01 75→89, S06
  58→78, S07 37→59 better; S13 72→65, S14 59→51, S16 46→38, S17 74→53 worse) — to check (thick strokes holding 2 lines?).
- **Adopted (user, 2026-12-14):** drawn lines = contrast peaks (`ICP_DRAWN=peaks`, icp_field.views() swaps D['dark'];
  old mask kept as D['dark_thr']) and NO top ramp (`ICP_PEN_TOP=''`: pen 1.1 mm everywhere). Default in snap_fit.py and
  axis_check.py. All earlier numbers in this file use the dark mask + ramp.
- Refit D2 (from D, same settings: MERGE, END 40,160,8,2.5, BANDS 120,155,8,2.5, axis weight 8): **count 83 %** (best so far),
  match 91.5 %, front F1 91.0, 3/4 F1 75.4, front axis 97.7 % (S02 96, S13 81, S14 91, S15 90, rest 98–100), 3/4 axis 62.2 %;
  bend max 0.040, tooth width 0.48–1.51. Count still failing: S07 59, S14 69, S16 44, S17 53, S18 63, S19 61.
  icp_field_axisD2.json.

### 2026-12-14 — S13–S17 "thick strokes" check: it is shading, not thick strokes
- Dark strokes holding 2+ line peaks are rare in S13–S17 (1–5 % of strokes, <= 2 per row; `thick_check.py`) — not the cause.
- Gate counts for D2 (drawn / model / signed): S13–S15 model +0.3..+0.8 (slightly too many); S16–S18 model -0.9..-1.5 (too
  few), local (one 0.2-hw bin each: S16–S17 at x/hw -0.5 and +0.4; S14 +0.8 AT the axis; S13/S15 +0.4..0.65 at -0.6).
- The front drawing contains **soft grey shading strips** (rendered groove-wall tone, 8+ px wide) besides crisp lines
  (`crop_S16_left.png`, `crop_S19_readings.png`). Readings of the drawing and where each fails:
  - dark mask (< 128, until 2026-12-14): drops faint top lines; turns the dark band into blobs;
  - contrast peaks (standard since 2026-12-14): finds spurious short dashes inside shading strips -> extra "drawn lines" in
    S16–S17 and top-left S19;
  - LINE STRENGTH / ridge (`ICP_DRAWN=ridge`, grey closing 7 px - image, peaks prom/height 40): crisp lines only, shading gone
    (`crop_S16_ridge.png`). D2: count 82 % (S16 44->81, S17 53->94) but S06 90->67, S15 88->66, S19 61->8 (33 drawn vs 38
    model per row: at the top-left the drawing has shading strips with few crisp lines where the model has rim edges).
    k 5–7 / thresholds 15–40 do not change this much.
  - continuity filter (`ICP_DRAWN=traced`, peaks on tracks >= 15–60 rows): rejected — the tracker breaks real lines at
    crossings (count 28–49 %).
  - Axis hit is unaffected (98 %+ with either reading).

### 2026-12-14 — option 1 adopted (ridge reading = standard) + refit D2 -> no step accepted; which parameter should vary?
- `ICP_DRAWN='ridge'` is now the default in snap_fit.py / axis_check.py. Refit of D2 (D3 runs): no snap step accepted, also with
  `SNAP_CLOSE` (close grooves of unmatched model lines, rows with >= 2 extra lines) + `SNAP_CS` (count in the score) — every
  step costs axis hit. D2 under ridge: count 82 % (S06 67, S07 51, S15 66, S18 62, S19 8), match 91.5 %, axis 98.3 %.
- Contour rule test on D2 (`ICP_FACING`): 0.6 -> count S16/S17/S18/S19 81/94/62/8; 0.4 -> 66/88/41/55; 0.25 -> 53/90/12/5:
  the right amount of CONTOUR lines changes with height. Contours depend on tooth depth / shape (creases do not).
- Residual split (`residual_split.py`, D2; ribs x 100): position (twist / rotation) residuals are small everywhere
  (|median| <= 3 % of a rib, except S19 right-mid +8) — the twist is right; mild left/right opposite signs in S01–S02 and
  S15–S16 (spreading = spacing / size, not twist). GROOVE WIDTH residuals are large in patches: S12–S14 centre +10..+20,
  S16–S17 right-mid +15..+17, S19 left-mid +27, S01–S02 right-mid +17..+26, S05 right +18 (drawing's groove wider than the
  model's). GW field already hits its 0.70 cap in every segment above S01; tooth depth (Hrel) is one constant (1.0).
- **Photos as a shape hint (user, 2026-12-14; reference/4.jpg left side, reference/top_view_insta.webp = Grande size):**
  ribs = wide flat/round crests + narrow V grooves (dark thin line pairs); towards the lobe necks the ribs bunch / look
  smaller, on the lobe bulges they spread; top view: crests large on the lobes, smaller and denser near the necks; the
  spiral looks even (no sudden twist change). Qualitative only (perspective, other size) — drawings stay the reference.
- **Lobe-phase test** (`lobe_phase.py`, D2; phase 0 = neck, 1 = lobe tip, from the M14 section radius):
  - position residual vs phase ~ 0 everywhere (|<= 1.3 % of a rib|) -> twist / spacing around the lobes is right;
  - groove-width residual (drawing wider than model): necks +2.6 / +0.3 / +3.9 / +6.6 (bottom / waist / upper / top),
    tips +0.1 / 0.0 / +1.4 / +1.4 -> the drawing's grooves are wider AT THE NECKS, more so higher up;
  - the fitted GW field already drifted that way (waist neck 0.45 vs tip 0.34; grows with height 0.3 -> 0.5).
  -> supports a STRUCTURED tooth variation: groove width (and probably depth) = f(height, lobe phase) — crest smaller at the
  necks, as the photos suggest — instead of a free field pinned at its 0.70 cap.
