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

## Next
1. Refit with the 3/4 camera held at the outline-fitted (kernel v5) value, or with the outline residual in the objective.
2. Then free the base shape (v, s) and twist in the line objective (front + 3/4), M11 extension.
3. If it holds: move the extended layout (N, phase, drift, arc distribution) into the kernel + Fusion template, rebuild in
   Fusion (DumpCanvas + `InsertCanvases`), update M11.
GPU: not needed so far (render + metric ≈ 0.8 s; fits run in parallel processes). AMD on Windows → OpenGL (moderngl) if needed later.
