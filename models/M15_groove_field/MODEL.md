# M15 — M14 + rib layout field + rounded-groove ribs (line fit 2026-12-13)

**Status: CANDIDATE** (`work/candidates/20261213-1534_M15_groove_field/`). Not active; M14 stays active until the Fusion
build is checked and the fit-verifier has run.

## What it is
- **Surface**: M14 unchanged (M11 NURBS section, radius, twist; 23 arc-spaced ribs per quarter, spacing profile). `E0_fit/params.json` = M14's.
- **Rib layout field** δ(u, z) (rib units): each rib valley moves along the section; knots every 2 ribs × 10 mm, bilinear,
  periodic. Contains the measured rib drift (~⅔ rib over the height) and the per-quarter differences → **the 4 quarters
  are not copies**; Fusion builds all 92 teeth.
- **Rib profile**: V groove (straight walls up to the shoulders at 0.3 × H) + crest 1 − u⁴, H = M14's 2.032 mm.
  Groove width = **groove field** GW(u, z) (fraction of the pitch; median 0.32, 10–90 % 0.26–0.44; widest at z 85–145).
- **d34** = +0.26 rib: 3/4-view-only orientation offset (user decision 2026-12-13). Not geometry.
- Data: `E0_fit/field.json` (from `work/probes/lines/icp_field_c210_final.json`).

## How it was fitted
`work/probes/lines/icp_field.py` (front-first ICP in surface coordinates, layout + groove fields), `flip_search.py`
(block shifts against half-spacing aliasing), polish. Field resolution chosen by a **hold-out test** (checkerboard of
4 ribs × 20 mm): the same pipeline fitted on half the blocks scores **80.5 % recall / 79.1 % F1 on the unseen half**.

## Results (as built: field at the 30 sections + spline along z; `work/probes/lines/m15_check.py`)
| | front F1@0.5 | front F1@0.3 | 3/4 F1@0.6 | outline front / 3/4 (same method) |
|---|---|---|---|---|
| M14 | 63.4 | 49.6 | 59.4 | 0.089 / 0.384 mm |
| **M15** | **85.0** | **74.6** | **73.7** | 0.074 / 0.338 mm |
Front recall improves in all 19 segments. 3/4 recall drops in S14 (84 → 67) and S19 (86 → 81).

## Fusion
`fusion/M15/M15.py` (1.2 MB, table-driven): 30 sections × 92 teeth; per tooth a closed profile = base spline (6 pts)
+ wall line + crest spline (13 pts) + wall line; profiles matched to teeth by centre; one loft per tooth.
