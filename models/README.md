# Model study — index

Plan: `docs/05_EXPERIMENTS.md`. Kernel: `_common/` (history in `_common/PROGRESS.md`). Judge: `judge/`.
Every model folder: `MODEL.md` (definition, hypothesis, conclusions), `PROGRESS.md` (append-only history),
`model.py`, `E0_fit/` … `E6_sections/` (each with `run.py`), `fusion/<ID>/` (Fusion script), `summary.json`.

| ID | Folder | What | Rank | Front / 3/4 | State |
|---|---|---|---|---|---|
| M01 | `M01_spline_cubic` | custom spline base + keyframe radius + cubic twist (k1, k2, max angle) | **4** (0.705) | 11/19 · 17/19 | kernel v5 |
| M02 | `M02_spline_beztwist` | custom spline base + keyframe radius + 5-point Bezier twist (t, deg) | **5** (0.650) | 13/19 · 13/19 | kernel v5 |
| M03 | `M03_spline_bez2d` | custom spline base + 7-point 2D Bezier radius + cubic twist at Bezier t | **3** (0.804) | 15/19 · 19/19 | kernel v5 |
| M04 | `M04_spline_keyframes` | custom spline base + keyframe radius + keyframe twist (Catmull-Rom, refined per segment) | **7** (0.642) | 11/19 · 15/19 | kernel v5 |
| M05 | `M05_rose_bezier` | rose k(z) + 2D Bezier radius + Bezier twist | **9** (0.460) | 6/19 · 10/19 | kernel v5 |
| M06 | `M06_rose_knots` | rose k(z) + 10 mm knots radius + 10 mm knots twist | **8** (0.508) | 7/19 · 11/19 | kernel v5 |
| M07 | `M07_rose8_knots` | rose + 8θ harmonic c(z) + 10 mm knots radius + 10 mm knots twist | **6** (0.668) | 15/19 · 12/19 | kernel v5 |
| M08 | `M08_superformula_knots` | superformula n1(z), n2(z) + 10 mm knots radius + 10 mm knots twist | **11** (0.439) | 6/19 · 8/19 | kernel v5 |
| M09 | `M09_rose_logistic` | rose (constant k) + 2D Bezier radius + logistic twist | **12** (0.384) | 1/19 · 9/19 | kernel v5 |
| M10 | `M10_rose_ribangle` | rose k(z) + 10 mm knots radius + 10 mm knots rib lean angle (twist = integral tan(alpha)/r0) | **10** (0.438) | 5/19 · 8/19 | kernel v5 |
| M11 | `M11_rhino_nurbs` | Rhino/GH-style 16-pt NURBS section (fitted v, s) + M03 radius/twist, ribs at uniform u (kernel v4) | **1** (0.850) | 18/19 · 19/19 | kernel v5 · active until 2026-12-01 |

| M12 | `M12_spline_fitted` | M03 with the custom spline r_mults fitted (control for M11) | **2** (0.820) | 19/19 · 16/19 | kernel v5 |

| M13 | `M13_rhino_ribdrift` | M11 + rib drift (line fit step 5) | rejected | — | the drift put ribs on the wrong drawn lines (traced ribs 1.72 mm) |
| M14 | `M14_rhino_ribspacing` | M11 + 23 arc ribs with a spacing profile around the lobe (line fit step 7) | **ACTIVE** (since 2026-12-01) | 18/19 · 19/19 · rib lines 49.6 % (M11 34.8 %) | Fusion-verified (F4-1, 0.012 mm) |

Results: `judge/RESULTS.md`, local page `judge/results.html`.

Quick start for a model folder:
```bash
python -c "import sys; sys.path.insert(0,'models/_common'); import study; study.init_model_dir('models/M0x_name')"
python models/M0x_name/E0_fit/run.py      # then E1_tri_count … E6_sections
python -c "import sys; sys.path.insert(0,'models/_common'); import study; study.write_summary('models/M0x_name')"
```
