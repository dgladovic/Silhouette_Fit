# Photo check of the rib lines at the bottom and top (option 3, 2026-12-13)

Goal: an independent check of the rib / groove positions at the bottom (S01–S04) and top (S16–S19), using a real photo rather than
the illustration. The question is whether the drawing's irregular bottom and top are illustration style or geometry the model misses.

## Photo
- `reference/2.webp` (1346 × 1835 px, product shot with an alpha channel): sharp and evenly lit, with the silhouette taken straight from
  the alpha mask. Shade rows 315–1140 were used; the base and cable are excluded.
- Rejected photos:
  - 4.jpg: cream wall and window behind the lamp, so no clean silhouette.
  - 3.jpg: backlit.
  - 6.png: low resolution.
  - top_view_insta.webp: top view, wrong angle.
- Size variant unknown. The fit is up to scale and the result is about 4.32 px/mm.

## Camera calibration (`calib3.py` → `camera_2.json`)
- Parametrisation: the same as the 3/4 view (`score.project`, `[az, el, s, cx, cy, invD, mirror]`). Note that **cy is the image row of z = 0**.
- Residual: smooth. For each model height (M14 shape, all 92 teeth, as built), the leftmost and rightmost points of the projected section are compared
  with the photo edge, interpolated at that image row. A multi-start least-squares fit was run over az (0–90°), el and both mirror settings.
- Result: `az 71.5°, el 9.9°, s 4.323 px/mm, cx 671.0, cy 1141.2, invD 5.6e-4, mirror +1` (the same chirality as the 3/4 drawing).
- **Silhouette error: mean 3.15 px = 0.73 mm.** Per segment, as the left / right mean signed error in mm (+ = model inside):

  | Segment | Left (mm) | Right (mm) |
  |---|---|---|
  | S01 | −0.44 | −1.12 |
  | S02 | −0.18 | −2.24 |
  | S03 | −0.75 | −1.60 |
  | S04 | −0.08 | −0.74 |
  | S05–S12 | within ±0.35 | within ±0.7 |
  | S13 | +0.38 | **−2.59** |
  | S14 | −0.25 | **−4.22** |
  | S15–S19 | within ±0.4 | +0.36 … +0.90 |

  The right edge at S13–S14 is where the lobes cross at the silhouette. The per-height extreme is only an approximation of the true contour there.
- Earlier attempts (`calib.py`, `calib2.py`) used per-row extents rounded to whole rows. That residual is stair-stepped, so the optimiser stalled at
  2.5 mm. It is kept only as a record.
- The lobe phase (rotation about the axis) is set by az. With 4-fold symmetry, az is only defined modulo 90°. The silhouette chose 71.5°. The
  rib-frequency phase at the bottom (below) matches M14 to within 0.06 rib, which supports this az.

## Groove extraction (`grooves.py`)
- Method: Hessian eigenvalues at σ 1.5 / 2.5 px, then thresholding and skeletonising. Grooves are dark ridges; crests are bright ridges. Output in `groove_s*.npy`, `crest_s*.npy`, `grooves_s*.png`.
- Contrast on the white lamp is low. The detected lines alternate groove / crest well in the middle, but are noisy at the top (faint) and at the bottom
  (double edges).
- So the line-based numbers in `photo_check.py` (recall / precision / phase from the detected lines) are **not reliable**: coherence R is only 0.02–0.36,
  and the grooves per rib come out as 2.0 at the bottom and 0.35 at the top. Those numbers are in `photo_check.json` and are not used for the conclusions.

## Detection-free check (`rib_freq.py`) — the main result
Per image row, the photo brightness is resampled against the model surface coordinate s (rendered through the photo camera, visible only, rows with
an occlusion jump skipped). The shading is removed and a periodogram is taken over f, in cycles per model rib. f = 1 means the photo's rib spacing
equals the model's (92 ribs). The groove phase is the f = 1 component (photo − model, in ribs). R is the agreement across the rows within a
segment (1 = all rows agree).

**M14 layout** (`teeth` from the M14 kernel, no field):

| Seg | f peak | Groove phase (rib) | R | Rows |
|---|---|---|---|---|
| S01 | 1.02 | +0.064 | 0.99 | 12 |
| S02 | 1.02 | +0.061 | 0.99 | 9 |
| S03 | 1.02 | +0.016 | 1.00 | 12 |
| S04 | 1.02 | +0.016 | 0.99 | 14 |
| S05 | 1.02 | +0.059 | 1.00 | 7 |
| S06–S09 | — | — | — | no usable rows (lobes occlude) |
| S10 | 0.89 | +0.336 | 0.62 | 11 |
| S11 | 0.89 | +0.020 | 0.63 | 18 |
| S12 | 0.97 | +0.033 | 0.97 | 16 |
| S13 | 0.97 | +0.106 | 0.99 | 15 |
| S14 | 0.97 | +0.169 | 0.99 | 17 |
| S15 | 0.98 | +0.233 | 0.99 | 16 |
| S16 | 0.90 | +0.299 | 1.00 | 16 |
| S17 | 0.91 | +0.303 | 0.99 | 15 |
| S18 | 0.92 | +0.257 | 0.98 | 10 |
| S19 | 1.04 | −0.218 | 0.40 | 7 |

**M15b layout** (`work/probes/lines/icp_field_pen146.json`, fitted to the drawing):

| Seg | f peak | Groove phase (rib) | R |
|---|---|---|---|
| S01 | 1.02 | +0.029 | 0.98 |
| S02 | 1.04 | +0.037 | 0.98 |
| S03 | 1.06 | **−0.297** | 0.64 |
| S04 | 1.08 | **−0.395** | 1.00 |
| S05 | 1.08 | **−0.345** | 0.99 |
| S06 | 1.08 | **−0.294** | 0.99 |
| S10 | 0.92 | +0.113 | 0.99 |
| S11 | 0.92 | +0.197 | 0.98 |
| S12 | 0.91 | +0.303 | 0.97 |
| S13 | 0.90 | +0.451 | 0.97 |
| S14 | 1.10 | −0.467 | 1.00 |
| S15 | 1.09 | +0.469 | 0.99 |
| S16 | 1.17 | +0.380 | 0.98 |
| S17 | 0.77 | +0.297 | 0.98 |
| S18 | 0.79 | +0.237 | 0.94 |
| S19 | 0.91 | +0.117 | 0.63 |

## Answers
- **(a) Rib count and spacing:**
  - At the bottom (S01–S05), the photo's period is 1.02 cycles per model rib, so it has the same rib count and spacing as the model (92 ribs).
    The overlay `overlay_M14_bottom.png` shows one model groove line per photo groove.
  - At S12–S15 the period is 0.97–0.98, which is also consistent.
  - At the top (S16–S18) the period is 0.90–0.92. Along a row, the photo's ribs are about 10 % wider than the model's. This is not a different rib
    count (the bottom shows 92). It is a different spacing or slant at the top: the twist rate or rib slant of the photographed lamp differs from
    the model's at the top. A camera-perspective error at the top cannot be ruled out (the silhouette error there is +0.4 to +0.9 mm on the right).
- **(b) Groove phase:**
  - **Bottom:** M14 matches the photo to within +0.02 to +0.06 rib (S01–S05). M15b, which was fitted to the drawing, is **0.30–0.40 rib off** at S03–S06.
    So the drawing-driven layout changes at the bottom move the ribs *away* from the real lamp.
  - **Top:** M14 drifts +0.1 to +0.3 rib (S13–S18). There is a systematic offset that grows with height, together with the ~10 % spacing difference.
    M15b is off by 0.24 to 0.47 rib.
- **(c) Is the drawing's bottom pattern real?** The photo does **not** support it. The real lamp has evenly spaced ribs at the bottom, matching
  the plain M14 layout. That bottom pattern is best read as illustration style, and fitting it costs accuracy against the real object.
  - At the top, the photo does show a real deviation from the model: ~10 % different spacing or slant and a 0.1–0.3 rib drift.
  - So part of the top mismatch is geometry, not only style. Its direction (photo ribs wider along the row) needs checking against the drawing's top.

## Limits
- One photo with one camera. The size variant is unknown (shape fitted up to scale).
- No lens-distortion model.
- At about 4.3 px/mm, one rib is about 25–30 px on screen at the bottom and less at the top.
- Low groove contrast on the white lamp.
- S06–S09 could not be measured by the row method (lobe occlusion in every row).
- The silhouette error is up to 4 mm at S13–S14 (right).
- The az (lobe phase) comes from the silhouette alone. It agrees with the rib phase at the bottom but is not independently confirmed elsewhere.

## Files
- Scripts: `calib3.py` (camera), `grooves.py`, `photo_check.py` (line-based, unreliable), `rib_freq.py` (main).
- Data: `camera_2.json`, `photo_check.json`.
- Overlays: `overlay_{M14,M15b}_{bottom,waist,top}.png`, the photo with the model groove centre lines in red (contrast stretched).
