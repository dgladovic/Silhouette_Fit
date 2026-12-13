# M15 — progress (append-only; status block on top may be overwritten)

**Status (2026-12-13):** candidate. Front F1@0.5 85.0 % (as built), 3/4 73.7 %. Needs: Fusion build + DumpCanvas, fit-verifier.

## 2026-12-13
- Created from the line-fit probes (docs/06 2026-12-13 sections): M14 surface + layout field + groove-width field +
  rounded-groove profile (hs 0.3, p 4). field.json from icp_field_c210_final.json.
- m15_check.py: design 85.1 / as built 85.0 % front F1@0.5; @0.3 74.6 %; 3/4 73.7 %; outline no worse than M14.
- Fusion script exported (`fusion/M15/M15.py`), compiles; teeth closed (p2(k) = p1(k+1) exactly). Not yet built in Fusion.
- Candidate: work/candidates/20261213-1534_M15_groove_field (per-segment table, line overlays). 3/4 regressions S14, S19.

## 2026-12-13 — Fusion build F5-1 (user) + diagnosis
- User built fusion/M15 (92 of 92 bodies) and ran DumpCanvas → `fusion_runs/F5-1_M15.txt`. Outline vs model max radius: ≤ 0.06 mm
  at every 5 mm (build = model). maxR vs M14 build +0.01…+0.09 mm.
- User's view: profile promising, BUT (1) too many lines in the valleys, (2) some places bulge outwards, (3) the twist going up is not
  smooth. User's suggestion: a smooth tooth, not "starts as a triangle then goes to a smooth tooth" (straight walls + round crest).
- Diagnosis (model numbers, work/probes/lines):
  - lines: each tooth = straight wall to the shoulder (hs 0.3) + crest spline → edge at each shoulder + body seam at the V
    = 3 edges per valley in Fusion. A single tangent-continuous curve per tooth gives 1 (the V).
  - bulges: the layout field stretches / squeezes teeth to 0.49…1.44 × the M14 width at unchanged height (worst: rib 16 at z 160–165
    narrow, ribs 66–67 at z 156–158 wide); apex stands out of its neighbours up to 1.18 mm (M14 0.81).
  - twist: bilinear field with 10 mm knots = piecewise-linear rib drift with kinks; F spans −2.19…+0.83 rib, 2nd difference
    along z up to 1.07 rib per knot; rib path bend 99th pct 0.045 vs M14 0.019 mm/mm² (max 0.132 vs 0.019), worst at z 40 (ribs 35–37)
    and z 140 (ribs 73–74). Block flip search + local S14 repair made the field rougher.
- S14 3/4 repair (s14_local.py): local F/GW knots u 34–42 × z 130/140 → 3/4 S14 67 → 78, front 85.05 → 85.21 (s14_local.json);
  wider window stuck at 78, stopped. Not applied; superseded by the smoothness rework.

## 2026-12-13 (evening) — M15b steps + line-count gate
- smooth tooth (σ 0.06) costs ~0.3 F1; smooth layout inside the fit (icp_field_sm_e: ICP_REG 0.1,0.01,0.25): front 84.4, 3/4 75.1,
  rib bend ≈ M14, tooth width 0.72–1.30; local 3/4 repair (s14_smooth.py) S14 → 77, S19 → 84 (running).
- NEW first gate (user): front line count must match. M15 fails: +1.7 lines/row (51 % rows within ±1), S04–S07, S15, S19 too many.
  Pen-merge rule (pair closer than 1.46 mm drawn as one line) → +0.5, 64 %, F1 85.8. See docs/06.
