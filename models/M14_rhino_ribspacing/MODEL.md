# M14 — M11 + rib layout from the line fit (rib-spacing profile, no drift)

## Definition
| Part | Representation | Parameters |
|---|---|---|
| Section, radius, twist | M11 exactly (NURBS v/s, 2D Bézier radius, cubic twist at Bézier t) + orientation offset | 24 |
| Ribs | 23 full teeth per quarter, uniform arc length shaped by a spacing profile around the lobe (density exp(c1 cos2πw + s1 sin2πw + c2 cos4πw + s2 sin4πw)), constant rib phase, apex height 2.032 mm | 5 (+ H as setting) |

Kernel v6 placement `'arcN'` + `Shape.rib_spacing`. Values from docs/06 step 7 (front lines = objective with 9 equally
weighted zones; traced ribs, 3/4 lines and both outlines as guards; M11 shape frozen).

## Result (2026-12-01, M11's camera)
| | front | 3/4 | traced ribs | outline max | front rib lines ≤ 0.3 mm |
|---|---|---|---|---|---|
| M11 | 18/19 | 19/19 | 0.28 mm | 0.41 mm | 34.8 % |
| M14 | 18/19 | 19/19 | 0.31 mm | 0.32 mm | **49.6 %** |
Rib width around the lobe: ≈ 0.96 (tip), 1.09 (¼ to the crease), 0.91 (crease); phase 0.04 (pattern starts at the tip).
User (by eye): "looks correct in theory; in some places triangles and bands drift and come back".

## Next
- Fusion build F4 (`fusion/M14`), DumpCanvas + InsertCanvases.
- Variable apex height H(z) (user question): not tried yet; the ridge position at a slant depends strongly on H, a
  candidate for the "drift and come back" spots.
