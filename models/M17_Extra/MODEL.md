# M17_Extra ("M17 - Extra"): one groove-width law for all four lobes

**Not the same model as `M17_lobe_tooth`.** That folder is the other line of work. The user picked this name on 2026-12-14.

**Why.** The user hand-traced the front drawing three times (`work/hand_trace/`). The traces show that the drawn lines come
in two families:
- **A:** the right edge of each groove. It stays on M14's rib layout at every height.
- **B:** the left edge of each groove. It slides left as the groove gets wider with height, until it merges with the next
  A line.

A law with 13 numbers describes this, and it is the same on all four lobes. It was fitted to the project's gates (line count,
axis rule, line match, F1) and to the hand traces at the same time. User, 2026-12-14: "build it in fusion, call it M17 - Extra".
The point is a visual comparison with M16 in Fusion: a law that a real lamp could have, against M16's free field of
about 1,840 numbers.

Background, outside the docs workflow (`DESIGN_NOTES_2026-12-14.md`):
- `work/hand_trace/groove_law*.py` hold the fits.
- `groove_law_combined.py` is the fit used here.

## Definition

Base: the M14 surface (M11 NURBS section, radius, twist; 23 arc-spaced ribs per quarter), **including** `orient_deg`
(−0.72°, which M16's export dropped). Tooth: M16's smooth tooth (hs 0.3, p 4, Gaussian σ 0.06 rib) and its power remap for
the local groove width.

Notation:
- k = rib index;
- φ = (k mod 23)/23, the position in the quarter;
- λ = lobe phase from the section radius (0 = neck, 1 = lobe tip).

| quantity | law | fitted |
|---|---|---|
| right groove edge (family A) | E(k) = k + c(φ), with c = c0 + c1 cos 2πφ + s1 sin 2πφ (+ c2, s2) | c0 −0.027, c1 −0.055, s1 −0.124 (c2 = s2 = 0) |
| groove width gw(u, z) | A(z) + B_neck (1−λ) + Bz_neck (1−λ) z/190 + C_sin sin 2πφ, clipped to 0.06–0.97 | A 0.408 / 0.238 / 0.508 / 0.348 at z 0 / 63 / 127 / 190 (natural cubic), B_neck −0.072, Bz_neck +0.367, C_sin +0.116 |
| left groove edge (family B) = valley shift F | c − gw/2 | |
| d34 (3/4 view only, not geometry) | | −0.014 rib |

`E0_fit/field.json` holds the law as a table on knots every rib × 5 mm. It is evaluated C² (periodic cubic around the lamp,
cubic up the height), exactly as fitted. The 13 numbers are in its `law` block.

Groove width over the export sections runs from 0.124 to 0.770 of the pitch (M16: 0.12–0.55). The grooves are wider than
M16's in the upper half, most of all at the necks, so the crests there are narrower.

## Result (2026-12-14, `work/hand_trace/m17x_check.py`; as built = 39 sections + spline along z)

| | count rows ±1 | axis front | axis 3/4 | line match | front F1 | 3/4 F1 |
|---|---|---|---|---|---|---|
| M17_Extra, 'ridge' reading (the fit's) | 60 % | 80 % | 66 % | 60.2 % | 61.7 | 70.6 |
| M17_Extra, 'ridge2' reading (standard since 20:33) | 59 % | 80 % | 66 % | 60.1 % | 62.1 | 70.6 |
| M16, 'ridge' / 'ridge2' | 70 / 72 % | 72 % | 65 % | 82.6 / 82.2 % | 83.1 / 83.2 | 76.2 |
| M17_lobe_tooth ('ridge2', its PROGRESS) | 92.3 % | 98.1 % | 62.6 % | 91.5 % | 90.6 | — |

- **Hand traces:** 43 % of the traced points lie within 0.07 rib of their family's groove edge. The median distance is
  0.077 rib (about 0.55 mm). The waist set is closest (0.059 rib).
- **As built vs design:** they match to within 1.1 µm, and every gate is identical.
- **Outline:** front half-width error mean 0.116 mm, max 0.340 mm. 3/4 residual mean 0.317 mm.
- **Smoothness:** rib bend max 0.019 (M14 0.019). Tooth width 0.94–1.06. Apex stand-out max 0.89 mm (M16 0.95).
- **Per segment:**
  - The axis hits are 100 % in S07–S13.
  - The weak spots are S01–S05 (count and axis conflict there for every model), S13, S15 (count) and S17 (axis 28 %).

On every line score the law trails M16 and M17_lobe_tooth. Its two strengths:
- the same rule on all four lobes, with nothing tuned locally;
- it agrees with the hand traces, the evidence that needs no line rules.

The build is for judging by eye whether it looks like the real lamp.

## Fusion (`fusion/M17_Extra/M17_Extra.py`, 1.25 MB, MODE tooth)

The export is M16's (92 of 92 teeth in build F8-1): one loft per tooth, even and odd teeth in separate sketches, a failed
loft retried in halves, a build log. It differs from M16's in four ways:

1. **Orientation offset included** (`oriented_shape()`).
2. **39 sections, every 5 mm** (the field knots). With M16's 30 sections the as-built result is the same within 2.4 µm.
3. **Fit points spaced even in actual position across the rib** (`dense_t()`, `inv_remap()`):
   - M16 spaced them evenly in the reference coordinate. With grooves this wide, the power remap is so steep at the valley
     that the points crowd at the crest and the flat groove bottom gets one or two.
   - Spline vs the true tooth now: max 34 µm, median 8 µm (M16 export: 48 / 8).
   - Closest fit points 0.234 mm apart.
4. **V base 2.5 mm deep** (M16: 1.5 mm). The wide, flat groove bottoms leave the valley along the chord, so with 1.5 mm the
   profile corners at the valleys were as sharp as 18°. With 2.5 mm they are at least 28.5°, median 42° (M16 export:
   at least 23.8°, median 43.6°). The base is inside the wall and not visible.

Checks (`work/hand_trace/m17x_fusioncheck.py`, every section × tooth):
- 0 self-crossing profiles;
- 0 neighbour overlaps;
- tooth ends equal the base ends.

Dry run with a stand-in adsk API (`work/hand_trace/dryrun/`): 39 planes, 78 sketches, 3,588 splines, 92 lofts of 39
sections, every profile matched.
