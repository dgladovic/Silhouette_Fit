# M12 — M03 with the custom spline base fitted (control experiment for M11)

Kernel **v4**. Purpose: M11 (periodic NURBS base + 'param' rib placement, front 18/19, 3/4 16/19) found that its gain
over M03 (15/19, 14/19 under today's targets) comes mostly from *fitting* the base, not from the NURBS section or the
u placement. M12 tests that directly: M03 exactly, plus the user's own custom spline base with its r_mults free.

## Definition
| Part | Representation | Parameters |
|---|---|---|
| Base (section) | the user's custom spline `bases.custom_spline(r_mults, phi_inc)` (degree-5 clamped control-point spline, 0–45° mirrored to 90°, `create_profile_spline2`), **one shape for the whole height** like M03. r_mults[0] = 1.0 fixed (tip = r0), r_mults[1..9] free in 0.55..1.05; phi_inc fixed at the user's values (control points at 0, 4.06, 10.96, 16.69, 21.71, 24.39, 28.49, 31.60, 39.30, 45.00°). Smoothness `SMOOTH_W['k']`·Δ²(r_mults) | 9 |
| Radius r0(z) | M03's 7-point 2D Bézier (r, z)(t), P0 z = 0 and P6 z = 190 fixed | 12 |
| Twist | M03's cubic (k1, k2, max angle) at the Bézier t of the radius curve | 3 |
| Orientation offset | appended by the kernel (v3) | 1 |
| **Total** | | **25** |

Note on the count: the task said "9 + 15 = 24, the same as M11". M11 is 23 model parameters + the orientation = 24, so
M12 (24 + orientation = 25) has **one parameter more** than M11. Not changed: the spec fixes 9 free r_mults.

Settings: M03's — N 23 per quarter, H 2.0 mm, `'angle_half'` (equal angle, half tooth at 0°), 30 sections uniform in
Bézier t (`../FulLTextureLamp`).
Constraints: M03's (z(t) monotone, r0 ≥ 10 mm) + base single-valued (θ strictly increasing along the spline) + ρ(0) = 1
the outermost point (max ρ ≤ 1.001; the user's base has max 1.00001).
Start: M03 E0 fit (radius + twist, `models/M03_spline_bez2d/E0_fit/params.json`, without its orientation −1.33°; the
kernel appends orient = 0) + the user's r_mults (`bases.R_MULTS`). With M03's orientation and camera the start
reproduces M03 exactly: front 15/19, 3/4 14/19, ribs 0.402 mm, outline max 0.76, 3/4 mean 0.743.

## Hypothesis (written before running)
- M11's own analysis says its gain is the base: its fitted section sits ≈ 0.015 below M03's custom spline at the flank
  (≈ 28°) and the valley (0.671 vs 0.681), constant over height. The custom spline with 9 free r_mults can represent
  that change easily (control points at 24–45° move the flank and valley), and it is the same angle_half placement
  that kept most of M11's gain (M11 params with angle_half: 17/19, 15/19, ribs 0.342).
- So I expect M12 ≈ "M11 with angle_half": front **16–18/19**, 3/4 **15–16/19**, ribs ≈ 0.31–0.35 mm, cost ≈ 38–45
  (M11 35.9, M03 68.0). The remaining gap to M11 (≈ 0.05 mm rib mean, 0–1 segment each view) is the u placement /
  M11's slight change of the base over height, which M12 cannot do.
- Waist ribs (S09–S11 mean |error|): x0 +0.1 ≈ 1.6–1.7 mm, x0 +20.0 ≈ 1.05–1.15 mm (M11 1.63 / 1.06): the base
  change is what helps x0 +20.0; x0 +0.1 sits near the tip, where the base can't move it (ρ(0) = 1 is fixed), so it
  stays a twist problem.
- Fitted r_mults: lower than the user's at 24–45° by 0.01–0.02 (flank / valley), near-unchanged at 0–17° (tip).
  Risk: r_mults near the tip (4–11°) are nearly redundant with r0, and the smoothness weight is small; the fit may
  use them to bend the tip a bit (watch max ρ ≤ 1.001).
- Locality (E4b/E5b): M03's, ≈ 0.4. E1/E3: H 2.0 and N 22–30 flat, as M03/M11. E6: 30 Bézier-t sections ≈ exact.
- Verdict I expect: fitting the custom spline reaches M11 within the ±2 segment optimiser noise; the NURBS / u
  placement adds at most ≈ 1 segment and ≈ 0.05 mm rib mean.

## Conclusions (after running)
Kernel **v4**, today's targets (2026-11-29 trace cut). All numbers as built (30 Bézier-t sections), each model with its
own saved E0 camera. Three-way table: `compare_M03_M11.md` (`python models/M12_spline_fitted/compare_M03_M11.py`).

**model.py changes after the first fit** (PROGRESS "change 1", "change 2"): the first E0 ended with the base bulging
past the tip (max ρ 1.022 at 4.2°, r_mults[1] at its 1.05 bound; front 19/19, 3/4 5/19), so the spec constraint failed.
A soft tip term TIP_W·max(0, max ρ − TIP_TOL) went into `penalty()`: 1000 / 1.0005 still ended at 1.0014 (front 19, 3/4
14, constraint failed); 3000 / 1.0 holds (max ρ 1.00006). Bounds, start, smoothness weight unchanged. Runs 1 and 2 are
kept in `work_run1/`, `work_run2/`.

**E0 fit**: front **19/19**, 3/4 **10/19**, outline max 0.36 mm, ribs **0.226 mm / 97 %** ≤ 1 mm, 3/4 mean 0.82 mm (exact
curves: 19/19, 10/19). 25 params, cost **26.6** (M11 35.9, M03 68.0), 184 s, best start pool:M05_E0, all 14 starts 26.6–36.7
(own start 26.8). Constraints OK. 3/4 fails S01–S03 (rim, as every model) and **S13, S15–S19** (0.80–1.16 mm).

**E1 triangle count** (12/16/22/23/30/45): ribs unchanged (0.23 mm); outline bias −0.61 / −0.25 / −0.02 / 0 / +0.10 / +0.18 mm.
Front 5/14/19/19/17/13, 3/4 4/7/11/10/9/7. N 22–23 is best; front drops faster at N 30/45 than M11's (17/13 vs 18/16).

**E2 width × placement**: angle_half f 0.5 / 0.7 / 0.85 / 1.0 → front 14 / 17 / 18 / **19**, 3/4 8 / 10 / 10 / 10; arc 14 / 14 /
18 / 19, 3/4 8–9. Ribs 0.23 mm in all. Own f 1.0 best.

**E3 triangle height**: 1 : 1 outline shift (−0.50 / +1.00 / +2.00 / +2.99 mm). H 1.5 / 2 / 3 / 4 / 5 → front 1 / **19** / 0 / 0 / 0,
3/4 5 / 10 / 4 / 0 / 0. Radius tuned to H 2.0.

**E4 twist**: ×0.97 / ×1.03 raise the rib mean by +1.06 / +0.94 mm (front 6 / 6). **×1.03 lifts 3/4 10 → 14/19** (3/4 mean 0.82 →
0.77): the held-out view wants more twist than the front fit chose. Bumps: locality **0.42**, achieved 0.31 of 1°.

**E5 radius**: ±1 mm → front 0/19 both ways (bias ±0.96 mm), 3/4 2 / 4. Bumps: locality **0.42**, achieved 0.31 of 1 mm.

**E6 sections**: Bézier-t loft deviation 0.32 / 0.09 / 0.03 / 0.01 / 0.00 / 0.00 mm at 8/11/15/20/30/39; front 19/19 at every
count ≥ 8 (uniform-z 8: 18), 3/4 10/19 everywhere. Buildable (gate 0.0003 mm); Fusion script `fusion/M12/M12.py`
(table-driven, the fitted base is in the ρ table; not built in Fusion).

### Three-way comparison (as built)
| | front | 3/4 | rib mean | outline max | 3/4 mean | cost | params | rib x0 +0.1 S09–S11 | rib x0 +20.0 S09–S11 |
|---|---|---|---|---|---|---|---|---|---|
| M03 | 15/19 | 14/19 | 0.402 | 0.76 | 0.743 | 68.0 | 16 | 2.02 | 1.68 |
| M11 | 18/19 | **16/19** | 0.280 | 0.41 | **0.565** | 35.9 | 24 | 1.63 | 1.06 |
| **M12** | **19/19** | 10/19 | **0.226** | **0.36** | 0.821 | **26.6** | 25 | **0.99** | **0.97** |
```
M03  front ·███████···████████   3/4 ····██████████████·
M11  front █████████·█████████   3/4 ···████████████████
M12  front ███████████████████   3/4 ···█████████·█·····
```
(params include the kernel's orientation offset; M12 has one more than M11, not the same count as the task assumed.)

**Fitted vs the user's r_mults** (control points 0 → 45°): 1 / 1.0029 / **1.0042** / 0.9431 / 0.8645 / 0.8193 / **0.7675** /
0.7232 / 0.6761 / **0.6423** vs user 1 / 1.003 / 0.985 / 0.929 / 0.862 / 0.807 / 0.741 / 0.713 / 0.684 / 0.681. Δ: +0.019 at
11°, +0.014 at 17°, +0.012 / +0.027 / +0.010 at 24 / 28.5 / 32° (fuller shoulder and flank), −0.008 at 39°, **−0.039 at 45°**
(deeper valley). In ρ(θ): +0.012…+0.019 at 10–32°, −0.025 at 45°. Against M11's base (z 95): max |Δρ| 0.014, rms 0.007 —
the same direction at the flank (both ≈ +0.015 above the user's at 25–32°), but M12's valley is 0.014 deeper and its
shoulder (10–15°) 0.01 fuller.

### Verdict, limits, hypothesis
- **On the front (the fitted view), fitting the custom spline reaches and passes M11**: 19/19 vs 18/19, cost 26.6 vs
  35.9, ribs 0.226 vs 0.280, and the waist ribs x0 +0.1 / +20.0 0.99 / 0.97 mm vs 1.63 / 1.06. The NURBS section and the
  u placement are not needed to fit the drawing; the base freedom is what matters (confirms M11's own finding).
- **On the held-out 3/4 it does not**: 10/19 vs 16/19 (3/4 mean 0.82 vs 0.57), failing the top S13, S15–S19. The 9
  free r_mults let the fit trade base shape against radius and twist: r0 is 0.5–1 mm smaller, the flank fuller, the
  valley deeper, and the twist 1.2° lower above z 150 (82.9 / 88.4° at z 170 / 190 vs M11 84.1 / 89.7°). In the front
  view these give the same rib positions; in 3/4 they don't. E4 confirms it: twist ×1.03 alone gives 3/4 14/19. The
  3/4 result is also fragile to the tip constraint (5 / 14 / 10 of 19 across the three fits, front 19 in all).
- So M11's NURBS section adds something real, but not as fitting power: its 2-curve base (v, s, near-constant) is a
  **restriction** that stops the front fit from using the base–twist trade, and that is why its held-out 3/4 holds. The
  custom spline's own family fits the front better.
- **Main limitation**: front-only overfitting through the base (3/4 top S13–S19). Twist and radius are M03's global
  families (locality 0.42), so nothing local. Next if wanted: a joint front + 3/4 fit, or fewer free r_mults (e.g. 3–4 at
  the flank and valley), which is the clean way to keep M12's front gain without the 3/4 loss.
- **Hypothesis**: partly held. Front 19 beat the guessed 16–18, ribs 0.226 beat 0.31–0.35, and the waist ribs (0.99 /
  0.97) beat my guess and M11, so "x0 +0.1 stays a twist problem" was **wrong**: the base fixed it. 3/4 15–16 was
  **wrong** (10). The r_mults guess was half right: the valley went down (−0.039) but the flank went up (+0.027), not down.
  "Reaches M11 within noise" held for the front, failed for the 3/4. Locality 0.42, E1/E3/E6 as predicted.
