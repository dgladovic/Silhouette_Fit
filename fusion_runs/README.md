# Fusion runs — ground truth from real Fusion builds

The Python kernel *simulates* what Fusion builds. The files here are what Fusion *actually* built, measured
with the `DumpCanvas` script. They check the loft simulator (section positions, E6), the custom spline base and
the equal-angle tooth placement. See `docs/05_EXPERIMENTS.md` §5.10, steps 0 and 3–4.

## F1 — what to run (manual, ~4 builds)

**Rule for every run:** start from a **new, empty design** (File → New Design). DumpCanvas measures *every visible
body* in the design, so leftovers from an earlier build would mix into the numbers.

DumpCanvas always writes to `Silhouette_Fit/fusion_dump.txt`. **After each run, move that file into this
folder under the name in the table.** (The original `fusion_dump.txt` is in git; Claude restores it afterwards.)

| Run | Script to run in Fusion | Change before running | Then | Save the dump as |
|---|---|---|---|---|
| F1-1 | `Silhouette_Fit/Grasshoper_full` | in `run()`: `num_sections = 8` | run `Silhouette_Fit/DumpCanvas` | `fusion_runs/F1-1_M05_sections08.txt` |
| F1-2 | `Silhouette_Fit/Grasshoper_full` | `num_sections = 15` (the current value) | run DumpCanvas | `fusion_runs/F1-2_M05_sections15.txt` |
| F1-3 | `Silhouette_Fit/Grasshoper_full` | `num_sections = 30` | run DumpCanvas | `fusion_runs/F1-3_M05_sections30.txt` |
| F1-4 | `Lamp_scripts/BaseScript` | nothing, run as it is (11 sections, custom spline base, 22 equal-angle teeth, 2.4 mm) | run DumpCanvas | `fusion_runs/F1-4_M01_basescript.txt` |

After F1-3: **set `num_sections` back to 15** in `Grasshoper_full.py`.

Notes:
- Don't change anything else in the scripts. The kernel reproduces them exactly as they are on disk now.
- If a build fails or shows a warning (for example, "generated N wedge profiles instead of M" in
  `generator_debug.log`), save the dump anyway. Also copy the log here as `F1-x_generator_debug.log`.
- Roughly how long each build took is useful (the section count costs build time). Note it below.

## Log
| Run | Date | Build time | Notes |
|---|---|---|---|
| F1-1 | | | |
| F1-2 | | | |
| F1-3 | | | |
| F1-4 | | | |

## F2 — build the top 2 models (manual)

The kernel generated one Fusion script per model (table-driven, one quarter, the model's own sections and teeth).
**These generated scripts have not been run in Fusion yet**, so this is also their first test.

| Run | Script folder to add in Fusion's Scripts dialog | Then | Save the dump as |
|---|---|---|---|
| F2-1 | `Silhouette_Fit/models/M03_spline_bez2d/fusion/M03` (30 sections, 23 teeth, equal angle) | DumpCanvas | `fusion_runs/F2-1_M03.txt` |
| F2-2 | `Silhouette_Fit/models/M02_spline_beztwist/fusion/M02` (15 sections, 22 teeth, arc) | DumpCanvas | `fusion_runs/F2-2_M02.txt` |

Same rules as F1: a new empty design for each run, move `fusion_dump.txt` after each run, note the build time and any
warning. Claude then compares each dump with the kernel's as-built prediction (as in Gate B/C).

### F2 results (2026-11-24)
| Run | Bodies | Outline (maxY) vs kernel as built | Note |
|---|---|---|---|
| F2-1 M03 | 23 | **mean 0.003 / max 0.007 mm** | generated script = kernel exactly (30 Bézier-t sections) |
| F2-2 M02 | 22 | **mean 0.031 / max 0.21 mm** | exact curves differ from the build by up to 1.3 mm at the rim/neck (15 sections); the loft simulator predicted it |
Both top models pass the buildability gate in real Fusion. The dumps were first saved inside `models/*/fusion/*/fusion_runs/` and then moved here.

## F3 — build M11 (manual)
| Run | Script folder to add in Fusion's Scripts dialog | Then | Save the dump as |
|---|---|---|---|
| F3-1 | `Silhouette_Fit/models/M11_rhino_nurbs/fusion/M11` (30 sections, 23 teeth, 'param' placement: first real test of this branch) | DumpCanvas | `fusion_runs/F3-1_M11.txt` |
New empty design; note build time and warnings. Save the dump into `fusion_runs/` (last time it landed in the model's fusion folder, which is also fine).
| F3-1 | 2026-11-29 | — | M11 Fusion build vs kernel as built: outline mean 0.003 / max 0.011 mm, 23 bodies. The 'param' placement works in Fusion. |

## Canvases for measuring (`InsertCanvases/`)
Run `Silhouette_Fit/InsertCanvases` in the design with the built lamp (e.g. after `models/M11_rhino_nurbs/fusion/M11`).
It inserts `target_front` (the front drawing on the YZ plane, exactly where the original 'rel_size' canvas sat) and
`target_view34` (the 3/4 drawing on a plane perpendicular to M11's fitted 3/4 camera, through z = 95 mm), then turns
the view to the 3/4 camera (`VIEW` at the top: '3/4', 'front' or None). Opacity 50 %. The 3/4 drawing has slight
perspective (camera about 1.5 m away), so expect up to about 1 mm drift far from the plane centre.
First run: report any API error message; the script is new and untested in Fusion.

## F4 — build M14 (manual)
| Run | Script folder | Then | Save the dump as |
|---|---|---|---|
| F4-1 | `Silhouette_Fit/models/M14_rhino_ribspacing/fusion/M14` (30 sections, 23 teeth per quarter, exact tooth points embedded) | DumpCanvas; then `InsertCanvases` to compare by eye | `fusion_runs/F4-1_M14.txt` |
New empty design. The script is 166 kB (the tooth table); first build of the embedded-teeth branch.
| F4-1 | 2026-12-01 | — | M14 build (embedded teeth) vs kernel: outline mean 0.003 / max 0.012 mm, 23 bodies. maxX rows at z 80/100 = quarter cut edge (as before). |

## F5 — build M15 candidate (manual)
| Run | Date | Notes |
|---|---|---|
| F5-1 | 2026-12-13 | `models/M15_groove_field/fusion/M15`, 92/92 bodies. Outline = model (max radius diff ≤ 0.06 mm). User: profile promising, too many valley lines, local bulges, twist not smooth → smoothness rework (see models/M15_groove_field/PROGRESS.md). |
| F6-1 | 2026-12-13 | `models/M16_smooth_groove/fusion/M16` tooth mode: 90/92 bodies, outline = model (mean 0.007 mm). Ring mode (one 1472-point spline per section) took 20+ min and was abandoned. User: looks good; ribs may be triangles. |
| F7-1 | 2026-12-14 | `models/M16_smooth_groove/fusion/M16` tooth mode after the 'missing teeth' fix (pins + straight lowered base): 83 bodies of 92 (worse than F6-1); user: ~75 % of teeth visible. Export rebuilt (no pins, V base, even/odd sketches, split retry + build log). |
| F8-1 | 2026-12-14 | `models/M16_smooth_groove/fusion/M16` tooth mode, V base + even/odd sketches + split retry: 92/92 teeth in one loft each (lofts 167 s). Outline = model (mean 0.023 mm; 7 single-axis extremes short 0.2–1.1 mm with maxRadius exact -> likely DumpCanvas skipped slices, now logged). User: all teeth, model fits. |
