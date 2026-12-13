# M16 — smooth groove ribs (M15 made smooth)

**Why:** the user's Fusion build of M15 (F5-1, 2026-12-13) showed too many lines in the valleys (straight groove wall +
round crest = a corner edge at each shoulder, plus tooth seams), local bulges (teeth squeezed to 0.49 / stretched to 1.44 x)
and a twist that was not smooth (bilinear layout field = a kink in every rib at every 10 mm knot).

**What:**
- Base: M14 (M11 NURBS section, radius, twist; 23 ribs per quarter, equal arc length = Grasshopper Divide Curve).
- Rib layout field and groove-width field: knots 2 ribs x 10 mm, **C2** (periodic cubic around, cubic up), fitted with a
  smoothness regulariser (`ICP_REG=0.1,0.01,0.25`).
- **Smooth tooth:** M15's profile convolved with a Gaussian (sigma 0.06 rib): one smooth curve valley → crest → valley.
- Fit: `work/probes/lines/icp_field.py` with the line rules (pen 1.1 mm + top ramp to 2.2 mm, contour facing < 0.6),
  line count + match as the first check; data `E0_fit/field.json` (from `icp_field_rules.json`).
- Reference = the drawings (front main, 3/4 check). The photo 2.webp conflicts with both drawings and is not used (user, 2026-12-13).
- Fusion (`fusion/M16/M16.py`, MODE tooth): per section 2 sketches (even / odd teeth); per tooth a fitted spline through 15 points (spaced by curve length) + a V base 1.5 mm deep; one loft per tooth (92), failed lofts retried in pieces; log `fusion/M16/M16_build_log.txt`. MODE ring (one closed spline, one loft) is too slow (20+ min).
  Fallback `MODE = 'quarter'` (4 bodies).

**Result (as built, vs M14):** line count rows within ±1 42 → 73 %, match 63.7 → 83.1 %, front F1 63.4 → 82.8 (@0.3 68.4),
3/4 F1 59.4 → 74.8, outline 0.089 / 0.384 → 0.085 / 0.353 mm; rib bend max 0.020 (M14 0.019, M15 0.132), tooth width
0.80–1.30, apex stand-out max 0.95 mm (M14 0.81, M15 1.18).
Regressions: count S18 (78 → 66), match S19 (69 → 64), 3/4 recall S14 (84 → 75), S18 (75 → 70), S19 (86 → 81).
Open: line count S05–S07, S13–S16 (+1..2 lines).
