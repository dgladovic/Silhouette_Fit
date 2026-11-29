# Verdict: ACCEPT (with caveats). Candidate 20261129-2343_M11_S10_a_waist-vs

- Not stale: sha1(models/M11_rhino_nurbs/E0_fit/params.json) = 5f897c34… = candidate base_params_sha1; base values identical.
- Recomputed independently (own Catmull-Rom bump, matches ext.py to 4e-15). Kernel v4, saved M11 E0 camera fixed, as built + exact.
- Claims: every segment metric and total matches within 0.02 mm / 1 point. No mismatches.
- Regressions (segments.json tolerances, as built and exact): none. No 3/4 pass lost (16 -> 16).
- Constraints: theta(u) strictly increasing (min step 8.0e-4 rad), max rho = 1.000 (tip outermost), s in [11.49, 14.86] deg,
  Bezier z(t) strictly increasing (2000 samples), ends at z 0 / 190, r0 min 43.3 mm, twist non-decreasing. All OK.
- S10: front F -> P (as built and exact). within1 = 36/45 = 80.0 %, exactly at the limit. Deciding checkpoint x0 +20.0 z 90 = 0.958 mm.
  2 checkpoints within 0.05 mm of 1 mm: x0 +20 z 90 (0.958), x0 +20 z 92 (1.048).
- Exclusions: S10 5/57 spread-excluded (8.8 %) + 7 hidden, same set as M11 E0. Without the exclusions S10 fails before and after (within1 70 -> 72 %).
- Look: no wiggles. Bump slope is 0 at 63.3 / 126.7 (no kink). Tiny z-slope step at 85 / 115 (Catmull-Rom on unequal spans), invisible.
- Adoption needs the waist knots added to M11 model.py + Fusion template, a re-export and a Fusion re-check.

Files: recompute.py, recompute_log.txt, recomputed.json, kinks.py, kinks_log.txt, overlay_front_after.png, overlay_front_before.png, overlay_v34_after.png
