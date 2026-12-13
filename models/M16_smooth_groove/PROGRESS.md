# M16 progress (append-only below the status block)

**Status (2026-12-13):** candidate `work/candidates/20261213-2037_M16_smooth_groove`, awaiting the user's Fusion build
(fusion/M16, tooth mode) + DumpCanvas; not verified, not active.

## 2026-12-13 — created
- From the M15b work (docs/06_LINE_FIT.md, 2026-12-13 evening / late): smooth tooth, C2 fields, smoothness regulariser,
  line rules, line count + match as the first check; drawings are the reference (photo rejected, user decision).
- Field: icp_field_rules.json. model.py reproduces the fit exactly (design and as built: count 73 %, match 83.1 %,
  front F1 82.8, 3/4 74.8).
- Fusion script exported: 30 sections x 1 closed spline (1472 points), 897 KB, compiles.

## 2026-12-13 — Fusion script: per-tooth mode (ring mode too slow)
- User: the ring build (1 closed spline of 1472 points per section, 1 loft) took 20+ min in Fusion.
- New default MODE 'tooth': per tooth a base spline (p1, 4 base points, p2) + ONE smooth tooth spline p1 -> crest -> p2,
  one small loft per tooth (92 lofts, like M15 but without the shoulder corners: one edge per valley = the groove bottom).
  'ring' / 'quarter' kept as options. NPT 16 -> 10 points per tooth: a spline through the 11 points deviates from the smooth
  tooth by median 0.019 mm, max 0.085 mm. Script 904 KB, compiles.

## 2026-12-13 — Fusion build F6-1 (user, tooth mode) + triangle question
- Build: 90 of 92 bodies (2 tooth lofts failed; which ones not yet known). Outline = model: max radius diff mean 0.007 mm,
  max 0.064 mm (z 0 / 190). Dump fusion_runs/F6-1_M16.txt. User: looks good, but the ribs may really be triangles.
- Drawing's stand (straight ribs, reference/1.jpg rows ~1500): line spacings alternate wide / narrow towards the sides and are
  even in the middle (16, 17, 17, 16, 18 px) = symmetric TRIANGLE ribs (lines = valley + apex). On the shade the waist lines are
  even (half a rib apart = symmetric triangle), bottom / top uneven (0.3 / 0.7) = groove pair OR an asymmetric triangle whose
  apex position changes with height (user: "the gap between them changes going up / with the twist").
- Tests on the M16 layout (`work/probes/lines/tri_test.py`, `tri_asym.py`; line rules as M16): symmetric triangles no gap
  count 54 % / match 33.9 % / F1 40.7; triangles + flat gap (apex drawn / not) count 5–65 %, match 42–74 %, F1 49–75;
  asymmetric triangle (same line positions as M16 by construction): count 41–52 %, match 59–68 %, F1 63–69 — the steep faces
  hide many lines. None beats M16 (73 % / 83.1 % / 82.8) WITHOUT a refit; a fair test needs the layout refitted for the
  triangle model (ICP residuals for lines at valley + apex).

## 2026-12-13 — missing teeth fixed (Fusion profiles no longer cross themselves)
- Cause found (`work/probes/lines/m16_dipcheck.py`, every tooth of every section, spline-vs-spline like Fusion): in 544 of 2760
  tooth profiles the tooth spline ran below its base spline (up to 0.15 mm; mostly wide-groove teeth 47–72, z 105–140):
  the surface is measured from the chord while the base follows the convex arc, and the smooth tooth stays flat near the
  valley; plus spline end-tangent dips right next to the valleys. Fusion tolerated most; 2 lofts failed (F6-1: 90/92).
- Fix (export only; the fitted outer surface is unchanged):
  - base = 5 STRAIGHT segments through p1, the 4 base points pulled below both the chord and the base arc (0.3 mm x sin
    weights + the arc height above the chord), p2;
  - tooth spline points: NPT 14, half equal-length / half even spacing, plus one pin point next to each valley (t 0.012 /
    0.988) fixing the spline's end tangent.
  - Result: 0 of 2760 profiles cross (smallest clearance 15.7 µm); Fusion spline vs true tooth max 33 µm (median 4).
  - Tried and dropped: measuring the tooth from the base arc (+0.02 mm) — no crossings either, but the crests at the lobe
    tips rise ~0.2 mm and the front outline error goes 0.085 → 0.228 mm.
- Re-checked as built: count 73 %, match 83.1 %, front F1 82.8, 3/4 74.8, outline 0.084 / 0.349 mm (unchanged).
  Script re-exported (1127 KB, compiles). Needs a new Fusion build (expect 92 of 92 lofts).
