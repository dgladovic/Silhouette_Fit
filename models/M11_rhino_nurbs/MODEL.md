# M11 — Rhino / Grasshopper construction: periodic cubic NURBS base, teeth at uniform curve parameter u

Spec: `docs/05_EXPERIMENTS.md` §5.13. Kernel **v4** (placement `'param'`, `models/_common/PROGRESS.md`).

## Definition
| Part | Representation | Parameters |
|---|---|---|
| Base (section) | closed periodic **uniform cubic B-spline** (NURBS, unit weights) through **16 control points per turn**, 4 per quarter: two tip-side points at θ = ±A, radius 1 (A = 15.43°, fixed); two valley-side points at θ = 45° ± s(z), radius v(z); repeated every 90°. ρ(θ) = \|C(u)\| / \|C(0)\| (tip radius = r0). One quarter = 4 uniform knot spans (½ tip, flank, valley, flank, ½ tip) | — |
| v(z), s(z) | Catmull-Rom (`curves.catmull_keys`) on 4 knots z = 0, 63.3, 126.7, 190; smoothness penalty `SMOOTH_W['k']`·Δ²v, `SMOOTH_W['deg']`·Δ²s | 4 + 4 |
| Teeth / ribs | kernel v4 `'param'`: N slots uniform in u with a half tooth at u = 0 (the `'angle_half'` layout in u), mapped to θ by uth(z) = θ(u); rib invariant = u. As v, s change with height, the same u lands on a different θ → **ribs drift inside the lobe** | — |
| Radius r0(z) | M03's 7-point 2D Bézier (r, z)(t) (P0 z = 0, P6 z = 190 fixed) | 12 |
| Twist | M03's cubic (k1, k2, max angle) at the Bézier t of the radius curve | 3 |
| Orientation offset | appended by the kernel (v3) | 1 |
| **Total** | | **24** |

Settings: M03's — N 23 per quarter, H 2.0 mm, 30 sections uniform in Bézier t, placement `'param'`.
Start: M03 E0 fit (radius + twist values, `models/M03_spline_bez2d/E0_fit/params.json`), v = 0.6548 and s = 15.53° at all 4
knots (one constant fit to M03's custom spline, `model.fit_custom_spline()`).

**Why 16 control points, not 8** (the choice the spec left open): with 8 points (tips at 0°, valleys at 45° + s) any s ≠ 0
breaks the quarter's symmetry about 45°. The symmetric alternatives were fitted to `bases.custom_spline()` (M03's base):

| Layout per quarter | best max \|Δρ\| | rms |
|---|---|---|
| 8 / turn: tip 0°, valley 45° (no s) | 0.064 | 0.040 |
| 12 / turn: tip 0°, valley pair 45° ± s (s runs to its 0.5° bound) | 0.049 | 0.028 |
| 12 / turn rational (tip weight free) | 0.017 | 0.010 |
| **16 / turn: tip pair ±A, valley pair 45° ± s (chosen)** | **0.0078** | 0.0043 |

0.0078 × r0 ≈ 0.9 mm at the bulge; 0.049 would be ≈ 5.6 mm, too far to be M03's base. The chosen layout keeps (1) ρ(0) = 1
the outermost point (max ρ = 1.000 at the start), (2) ρ(θ) single-valued and (3) uth monotone; all three are checked
in `constraints()` at 1 mm height steps. A is fixed so that the base has the two free curves the spec asks for (v, s).

Start scores (M03's radius/twist + its orientation −1.33°, as built, M03 camera): front 10/19, 3/4 13/19, ribs 0.43 mm,
outline max 0.70 mm (M03: 15/19, 14/19, 0.40 mm). The base mismatch costs ~5 front segments before fitting.

## Hypothesis (written before running)
- E0 will first re-absorb the 0.0078 base mismatch (v, s near the custom-spline values) and land near M03: front 14–16/19,
  3/4 13–14/19, ribs ≈ 0.38–0.40 mm.
- The new lever is the rib drift: changing s(z) moves the u-uniform ribs between flank and valley with height. The
  S09–S11 waist error of the drawn ribs x0 = +0.1 and +20.0 (M03 2.02 / 1.68 mm mean \|error\|) should drop, my guess to
  ≈ 1.0–1.4 mm, enough to pass 1–2 of S09–S11.
- Risk: v and s also change the section's shape, so the outline couples to the rib drift (same trade as M03's t(z)
  coupling); the fit may use s mainly for the outline. Only 4 knots (63 mm apart) → the drift is smooth, it can't be
  confined to S09–S11.
- 3/4 held out: about M03's 14/19; risk of losing 1–2 if v(z) changes the lobe depth away from the custom spline.
- E2: 'param' ≈ 'angle_half' at the start (fixed base: 0.00 mm difference in ribs), but after the fit the difference
  shows how much of the gain comes from the u placement vs the base change.
- Locality (E4b/E5b): same as M03 (≈ 0.4), radius/twist are M03's.
- E6: as M03, 30 Bézier-t sections ≈ exact.

## Conclusions (after running)
Kernel **v4**. All numbers as built (30 Bézier-t sections), each model with its own saved E0 camera. Comparison table:
`compare_M03.md` (`python models/M11_rhino_nurbs/compare_M03.py`).

**E0 fit**: front **18/19**, 3/4 **16/19**, outline max 0.41 mm, ribs **0.28 mm / 96 %** ≤ 1 mm, 3/4 mean 0.56 mm (exact
curves: 18/19, 16/19). 24 params, cost **35.9** (M03 68.0 under the same targets; a refit of M03 from its E0 stays at
68.02). 338 s, best start pool:M05_E0. Every start reached 36–53, own start 38.0. Constraints OK. Fitted: v = 0.639 / 0.638 /
0.637 / 0.623, s = 12.0 / 11.8 / 12.3 / 14.9° at z 0 / 63 / 127 / 190; orientation −0.72°; k1 0.03, k2 0.81, max 90.5°.

**E1 triangle count** (12/16/22/23/30/45): ribs unchanged (0.28 mm); outline bias −0.51 / −0.22 / −0.02 / 0 / +0.09 /
+0.16 mm. Front 7/11/18/18/18/16, 3/4 7/15/15/16/16/16. N 22–30 is flat, and the own N = 23 is the best.

**E2 width × placement** (incl. the one-off `run_param.py`): **param** f 0.5–1.0: front 17–18, 3/4 16, ribs 0.28.
**angle_half**: 15–17 / 15–16, ribs 0.34 (+0.10 mm). **arc**: 18 / 14–15, ribs 0.31, outline max 0.34–0.40. Without a refit,
the own placement 'param' is best on ribs and 3/4.

**E3 triangle height**: 1 : 1 outline shift. H 1.5 / 2 / 3 / 4 / 5 gives front 0 / **18** / 0 / 0 / 0 and 3/4 14 / 16 / 1 / 0 / 0.
The radius is tuned to H = 2.0.

**E4 twist**: ×0.97 / ×1.03 raise the rib mean by +0.97 / +0.89 mm (front 6 / 6). ×0.94 / ×1.06 raise it by about 2 mm. Bumps:
locality **0.42**, median achieved 0.31 of 1° (M03's family, the same as M03: 0.42).

**E5 radius**: ±1 mm gives front 0/19 both ways (bias ±0.95 mm). Bumps: locality **0.42**, achieved 0.31 of 1 mm (M03 0.41).

**E6 sections**: Bézier-t loft deviation 0.23 / 0.08 / 0.02 / 0.01 / 0.00 / 0.00 mm at 8/11/15/20/30/39 sections. Uniform-z
20 gives 0.00. Pass counts stay 18/19 front and 15–16/19 3/4 at every count. Buildable, and the Fusion script's teeth match
the kernel within 0.0035 mm (not yet built in Fusion).

### vs M03 (active model), per segment
| | front | 3/4 | ribs | outline max | 3/4 mean | rib x0 +0.1, S09–S11 | rib x0 +20.0, S09–S11 |
|---|---|---|---|---|---|---|---|
| M03 | 15/19 | 14/19 | 0.402 | 0.76 | 0.743 | 2.02 | 1.68 |
| **M11** | **18/19** | **16/19** | **0.280** | **0.41** | **0.565** | **1.63** | **1.06** |
| M11 params, angle_half | 17/19 | 15/19 | 0.342 | 0.42 | 0.614 | 1.63 | 1.07 |

```
M03  front ·███████···████████   3/4 ····██████████████·
M11  front █████████·█████████   3/4 ···████████████████
```
- Gained front: S01 (rim, outline max 0.70 → 0.41 mm, bias +0.46 → +0.18), S09 (ribs 0.69 → 0.43), S11 (outline bias
  −0.46 → −0.08). Gained 3/4: S04 (0.95 → 0.49), S19 (1.02 → 0.74). **No segment lost**, front or 3/4. Rib mean is lower
  in every segment from S02 up.
- Still failing: front **S10** (ribs 0.52 mm but only 78 % ≤ 1 mm, needs 80 %); 3/4 S01–S03 (rim, 1.0–1.6 mm, as for every model).
- Waist ribs: x0 +0.1 2.02 → **1.63** mm (−19 %), x0 +20.0 1.68 → **1.06** mm (−37 %). Better, but still well above 1 mm.

### What made the difference, limits, hypothesis
- **The base shape, not the rib drift.** The fitted base sits 0.015 below M03's custom spline at the flank (28.5°) and
  the valley (ρ 0.671 vs 0.681), and is nearly constant up to z 127. M03's base was never fitted (fixed r_mults), and M11
  is the first custom-spline-like model with a free base. Running M11's parameters with 'angle_half' keeps most of the
  gain (17/19, 15/19, the same waist ribs 1.63 / 1.07). The u placement adds 0.06 mm global rib mean and one segment
  each, front and 3/4, but nothing on the two waist ribs.
- **The rib drift the model was built for is small**: θ at a fixed u moves ≤ 0.1° from z 0 to 95 and ≤ 1.5° by z 190
  (s rises only above z 127). With 4 knots 63 mm apart and the outline coupled to v and s, the fit didn't use s to
  re-space ribs in S09–S11. A second version could unfreeze A (the tip-side points) or add knots in the waist, if more
  is needed there.
- **Main limitation**: S10 / waist ribs (x0 +0.1 still 1.63 mm). The twist is M03's 3-parameter cubic at t
  (locality 0.42), so the waist ribs can't be fixed locally. That is the same limit as M03, just smaller.
- **Hypothesis**: partly held, and the result was better than expected. Front 18 beat the guessed 14–16, and 3/4 16 beat
  "about 14". The waist ribs improved (1.63 / 1.06) but less than the guessed 1.0–1.4 for x0 +0.1. **Wrong** on the
  mechanism: I expected the gain to come from the u-placement drift; it comes from the fitted base. The risk "v, s used
  for the outline" partly came true: s/v stayed nearly constant, and the base moved as a whole. Locality (0.42) and E6
  (≈ exact at 30) were as predicted.
- **Success criterion (§5.13)**: met. Both drawn ribs are better in S09–S11, and no held-out 3/4 segment is lost (16 vs 14/19).
  Next: fit-verifier, the Fusion build, and the user's decision.
