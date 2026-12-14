# Soft Serve lamp: design notes (2026-12-14)

> **Not part of the workflow.** This file goes with `REVIEW_2026-12-13.md`, which holds the evidence and the method.
> It explains what the shape does, which settings change how the lamp looks and feels, how it was most likely built,
> and which directions are worth more work.
> *(measured)* = computed from the repo's models. *(opinion)* = my judgement as a designer. Numbers are from M14,
> the active model, unless noted.

> **Update after the hand trace (2026-12-14, `work/hand_trace/`).** The drawn lines come in **two alternating
> families**. **A** follows M14's ribs. **B** slides across the rib by up to ~0.4 rib with height (the drift docs/06
> found). The two lines of a pair converge and merge near the right silhouette. M14 fits A, M16 sits between A and B,
> and over all hand lines they tie (0.81 / 0.82 mm). So "M16 drifts off the ribs" (review A1) was measured on A-type
> lines only, and the rows on rib identity below need that caveat. The key open question is now **what geometry makes
> family B**. Crest outlines of the profiles tried so far don't. A one-sided groove-width law, or real Make2D on a
> Rhino loft, are the next tests.
> **Groove-width rule tested (`work/hand_trace/edge_law.py`).** M14 layout with the right groove edge fixed at the
> groove bottom; the groove widens with height (0.31 → 0.46 → 0.58 of the pitch at z 40 / 120 / 160). That is 7
> numbers. Front F1 64.2 against 48.5 for M14 with the same groove and 81.1 for M16. Hand family B within 0.3 mm:
> 70 % (M16 33 %). Traced-rib 0.36 mm. Family A is matched by no model (11–36 %). A lines are spaced 1.14 ribs apart
> and B lines 1.04, so A is probably not a rib feature: perhaps surface parameter lines from the Rhino drawing mode
> (to check with Rhino later).
> **Second hand trace (left side, 5 adjacent lines, z 19 → 190; `pair_facing.py`):** the same A/B alternation. On
> this side A sits at the groove bottom; B drifts ~1 rib by z 160. In all 7 traced pairs the gap between B and the A
> line on its left shrinks **steadily with height** (0.45–0.6 rib per 100 mm) until the lines merge. The gap does
> **not** follow how directly the surface faces the camera (R² 0.23 against 0.66 for height), so B is not a viewpoint
> line. Best reading: **A and B are the two edges of each groove**. The right edge (A) stays on the rib; the groove
> widens upwards and the crest between neighbouring grooves narrows until it vanishes near the top. This agrees with
> docs/06 (2026-12-14): the drawing's grooves are wider than the model's, more so higher up and at the lobe necks.
> The previous paragraph's guess that A is a Rhino drawing artefact is therefore less likely.
> **Next model:** right groove edge fixed on M14's layout, groove width = f(height, lobe position) with no 0.7 cap
> (crests may vanish), about 10 numbers.
> **Groove-width law fitted (`work/hand_trace/groove_law.py`, 10 numbers, differential evolution on the front).**
> Front F1 66.8 (M14 48.5, 7-number rule 64.2, M16 81.1). 3/4 without a 3/4-only offset 69.5, the best of all
> models. Traced-rib 0.44 mm. Beats M16 at the bottom (S01–S03) and top (S17–S18); loses at the waist (S06–S12).
> **M16 averaged over its four lobes scores only 56.8**, so most of M16's front score comes from differences between
> lobes, which a vase printed from one parametric definition cannot have. Fitted law: right edge on M14's groove
> bottom (c 0.04); groove width 0.43 / 0.53 / 0.81 / 0.53 of the pitch at z 0 / 63 / 127 / 190, wider at the necks
> low down, one lobe flank wider than the other. **It fails the line-count gate** (18 % rows within ±1, +5.4 lines
> per row), so it is not a candidate yet; next is a refit with the count in the objective.
> The law in M16's field format: `work/hand_trace/groove_law_field.json`.
> **Refit under the project's gates and a rule-light fit (`groove_law_rules.py`, `groove_law_hand.py`).** User point: the
> line rules (pen merging, outline facing, ridge reading) are guesses about how the drawing tool drew lines, so the axis
> check and the hand traces (rule-free) are trusted more than count / match / F1.
> - Law v2 under the gates (11 numbers): count 63 % (M16 70 %), axis front 81 % (best of all; M16 72 %), hand-trace
>   distance 0.096 rib (M16 0.100), but match 60 % and F1 63 (M16 83 / 83). Fitted: right edge on M14's groove bottom;
>   groove width 0.41 / 0.26 / 0.51 / 0.57 at z 0 / 63 / 127 / 190, wider at the necks higher up (as docs/06 found).
> - Rule-light law (fitted to the hand traces only): 0.048 rib on the traces and 100 % axis hit in S01–S07, but it
>   fails the axis in S10–S15 (outside the traced regions) and draws too few lines (count 9 %).
> - **At the bottom (S01–S05) line count and axis conflict for every model.** M16 keeps the count and misses the axis;
>   the laws hit the axis and miss the count. One of the rules is wrong there; the axis is the rule-free one.
>   Next: hand traces in the S10–S15 band and at other lobe positions, so the rule-light law is constrained everywhere.
> - **Third hand trace (waist, 8 adjacent lines crossing the axis at z 100–125, `front_traces_waist.json`).** The same A/B
>   pattern: A at the groove bottom with M14, B from mid-rib sliding left. **B merges with the A on its left at z 130–170
>   close to the axis (x 4–25 mm)**, where nothing is foreshortened, so the crest really narrows to nothing. The rule-light
>   law on all three sets (1,097 points) fits 0.060 rib in-sample. Leave-one-set-out predictions: left 0.073, waist 0.086,
>   centre 0.152 rib. Under the gates it moves the axis hits to the traced band (S11–S12 81 / 100 %), loses the bottom
>   (S01–S02 0 / 8 %) and S14–S17 (0 %); front axis 45 %. **One 10-number law cannot fit every region at once.** Law v2
>   (gates) stays the best simple model (axis 81 %, count 63 %).
> - **Combined fit (`groove_law_combined.py`).** Gates + 2 × axis + 2 × hand-trace share, 13 numbers. Count 60 %, axis
>   80 % (S12–S15 99–100 %), match 60 %, F1 61.7, hand traces 0.077 rib median (v2 0.090). The extra lobe term stayed
>   at 0. It lands close to v2: **the simple law family has hit a ceiling** of about count 60 %, axis 80 %, match 60 %
>   and 0.55 mm from the hand traces. The bottom (S01–S05) still trades count against axis. The law is saved in icp
>   field format: `work/hand_trace/groove_law_combined_field.json`.
> - **Built as `models/M17_Extra` ("M17 - Extra", user's name, 2026-12-14).** The combined law uses M16's smooth tooth and
>   M16's Fusion export, with three export changes: the orientation offset included, 39 sections, and fit points spaced
>   even in true position with a 2.5 mm V base, needed because the grooves are wider. The model reproduces the fit to
>   within 2 µm, and as built equals the design. The Fusion export checks are all clean. Waiting for the user's build;
>   details are in its `MODEL.md` / `PROGRESS.md`.
>   Note: the other session moved the standard drawn-line reading to 'ridge2' at 20:33. The law scores the same under it
>   (59 / 80 / 60 %).

---

## 1. What the shape does

The lamp is one idea: a **soft-serve swirl**. A ribbed star shape rises, turns and narrows to a tip, the way soft
serve comes out of a star nozzle. Four moves make the whole object:

1. **A four-lobed section**, a soft clover. The valleys sit at 67 % of the tip radius. The section is the same at every
   height: the ratio is 0.671 up to z 120 mm and still 0.648 at the top *(measured)*. The designer drew one curve and
   reused it.
2. **The section is scaled by a radius profile.** It starts at 81 mm at the rim, swells to 114 mm at z 60–80, and closes
   to 43 mm at the top opening.
3. **The section is turned by one quarter turn (90.5°).** The turn is slow at the foot, fastest at the waist
   (6.7° per 10 mm at z ≈ 100), and slow again at the top: ease-in, ease-out.
4. **The section carries 92 ribs (23 per lobe).** The ribs are *counted*, not spaced. So the rib pitch follows the
   size of the section, and the rib height stays a constant 2 mm.

| z mm | 0 | 40 | 80 | 100 | 120 | 160 | 190 |
|---|---|---|---|---|---|---|---|
| radius r0 (lobe tip), mm | 81 | 110 | 114 | 109 | 100 | 72 | 43 |
| front silhouette half-width, mm | 83 | 111 | 106 | **92** | **92** | 73 | 46 |
| twist, deg | −0.7 | 8.5 | 30.7 | 43.8 | 57.0 | 80.0 | 89.7 |
| twist rate, deg / 10 mm | 0.6 | 4.3 | 6.4 | **6.7** | 6.5 | 4.5 | 2.2 |
| rib pitch along the section, mm | 5.4 | 7.3 | 7.6 | 7.3 | 6.6 | 4.8 | 2.9 |
| rib height / pitch | 0.38 | 0.28 | 0.27 | 0.28 | 0.31 | 0.43 | **0.70** |

### What the eye reads

- **The waist is mostly an optical effect.** At z 100 the lobe tips are still 109 mm from the axis, but the front
  silhouette is only 92 mm. At that height the twist has turned the creases to the side, so the outline runs over a
  valley instead of a tip. Walk around the lamp and the waist moves up and down: the silhouette breathes. This is
  also why the outline alone can never separate radius, lobe depth and twist; it only sees their product
  (`docs/02` §2.3).
- **The 90° turn closes the form.** A quarter turn is exactly one lobe. Each lobe at the top sits over the next lobe
  at the foot, so the lamp looks finished from every side. 90 is a round number someone typed. The fit found
  90.47°.
- **Counted ribs speed the texture up towards the top.** The ribs fan out on the belly (7.6 mm) and gather at the neck
  (2.9 mm). The relief gets relatively deeper (0.27 to 0.70 of the pitch), so the top reads finer and more "piped",
  like the peak of the ice cream.
- **The ribs are soft, not mechanical.** The close-up photos show wide rounded crests and narrow grooves. In the middle
  of the front drawing, where the surface faces you, there is **one line per rib, at the groove bottom**, always at the
  same place on the rib (centre-column check, 2026-12-14). Across the whole front the drawing has about 1.5 lines per
  rib, so a second line appears in many places. Whether that is a second groove edge or a crest outline is still open:
  a crease-only rule draws far too few lines (14 fewer per image row, rib count test). That softness is what makes it
  "soft serve" and not "corrugated".
- **The ribs turn into light stripes** *(opinion)*. Vase mode prints one wall of constant thickness. The grooves are
  folds in that wall, and you see the crest flanks at a slant. When the lamp is lit, the ribs become bright and dark
  stripes that spiral with the twist. The stripes are densest near the top opening, where the relief is deepest.

---

## 2. Which setting changes what

| Setting | What it does to the form | What it does to the feel | How sensitive *(measured)* | Watch out |
|---|---|---|---|---|
| **Radius profile r0(z)** | proportions, volume, belly height, size of the opening | squat and generous, or tall and tight | outline moves 0.8–1.0 mm per mm. ±1 mm fails every front segment (E5) | the same outline can come from radius, lobe depth or rib height (couplings below) |
| **Total twist** | how far the lobes turn | the energy of the swirl. 90° closes the form; less looks unfinished, more looks wrung | a rib moves sideways ~1.9 mm per degree at R 110 mm. ×0.97 (−2.7°) adds +1 mm rib error (E4) | the outline hardly sees twist at the foot and the neck |
| **Twist distribution** (k1, k2: where the turning happens) | the S-curve of the turn | calm foot and top, the action in the middle | outline up to 0.9 mm per degree near 45° (z ≈ 102) | it moves the visible waist |
| **Lobe depth** (valley/tip 0.67; v, s of the NURBS section) | clover against round | deeper lobes give stronger shadows and more silhouette breathing; shallower ones look like a fluted vase | silhouette factor at 45° about 0.81 / 0.79 / 0.78 for shallow / medium / deep (rose-era probe; the trend holds) | coupled with radius and twist in the outline |
| **Rib count** (23 per lobe) | rib density | coarse and graphic, or fine and textile | 22–23 per lobe is best at *every* height. More ribs move the outline +0.1–0.4 mm | above about 30 per lobe the neck teeth are under 2 mm wide, too fine to print well |
| **Rib height** (2.0 mm) | relief depth | how strong the stripes and shadows are | moves the outline **1 : 1**, the same as radius. H 1.5 / 2 / 3 gives front 0 / 18 / 0 of 19 (E3) | change H by Δ and you must shrink the radius by Δ, or the lamp grows |
| **Groove width** (~0.32 of the pitch) | how much of each rib is groove | narrow grooves look soft and creamy; wide grooves look technical and corrugated | fitted as a field in M15/M16; no simple law tested yet | the main lever for the look up close |
| **Crest roundness** | round against faceted crest | soft against crystalline | profile scans: rounded crest + V groove fits best (M15/M16) | sharp triangle teeth fit worse and don't match the photos |
| **Number of loft sections** | none above ~20 | none | ≤ 0.01 mm at 20–30 sections (E6) | a build setting only |
| **Orientation** (−0.72°) | none: the lamp turned on its axis | none | — | matters only when you compare with the drawing; it is easy to drop by accident (see the review, F1) |

**If you want to…**
- …make the swirl feel stronger: increase the twist rate at the waist, not the total. Keep 90° so the form still closes.
- …make it softer: narrow the grooves and round the crests. Keep the rib count.
- …make the top less spiky: make rib height follow the pitch (H ∝ pitch), so the relief has the same proportion at every
  height. *Untested*: the drawing fits constant H at 2.0 mm.
- …change the size: scale radius *and* rib height together, or the rib proportions change.

---

## 3. How it was most likely made: Rhino + Grasshopper

### Fingerprints *(measured)*
| What we found | What it points to |
|---|---|
| A 16-point periodic cubic NURBS section fits within 0.8 % (M11, rank 1 of 12 model families). Rose, superformula and logistic shapes rank 6–12 | a curve drawn with control points, not a formula |
| The same section at every height (valley/tip constant to z 120) | one curve, copied and scaled |
| 22–23 ribs per lobe is best at *every* height; no extra ribs on the belly | **Divide Curve by count**, not by length |
| Twist 90.47° with an S-shaped rate | a typed **90**, shaped by a Graph Mapper (Bézier/sine) |
| Radius = one smooth curve (a 7-point Bézier fits) | a Graph Mapper, or a profile curve drawn in Rhino |
| Rib height constant 2.0 mm | an offset distance typed in mm |
| Drawing: thin lines of constant width, hidden lines removed, no shading; grey bands where many lines crowd at folds | **Make2D** vector output saved as a JPEG |
| Layer lines in the photos, a single wall | **vase-mode FDM print** of the outer skin |

### The probable definition (about 12 components) *(opinion)*
1. Draw a 4-lobed periodic curve (16 control points).
2. **Divide Curve** into 92. Per segment, a crest arc bulged out by 2 mm; neighbouring arcs meet in a sharp groove.
   Rhino turns that kink into an edge.
3. A **Series** of heights. **Graph Mapper A** scales the curve (radius). **Graph Mapper B** rotates it from 0 to 90°.
4. **Scale**, **Rotate** and **Move** each section, then **Loft**.
5. **Make2D** front and 3/4 for the catalogue. **Mesh** → STL → slicer in vase mode.

That fits the centre of the drawing, where Make2D's crease in each groove is the one line per rib. The extra lines,
about half a line per rib on average, are still unexplained: crest outlines alone don't produce enough of them (rib
count test, 2026-12-14). A groove with two kinks *everywhere* would put two lines on every rib at the centre, which
the drawing doesn't show. A simpler version of step 2 is a
displacement like |sin(N·θ)|, which gives round crests and cusped grooves. Both are cheap to test.

### My opinion on the approach
- **It is the right tool for this object.** A loft of turned, scaled, ribbed sections is the most economical way to
  design it. About 10–20 numbers and 2–3 graph mappers define the whole lamp, and every change is a slider with an
  instant result. The drawing and the printable file come out of the same definition.
- **That narrows what we should search.** The real design lives in a small space: smooth global curves, integer counts,
  round numbers. M11 won the model study because it copied this construction. Fits should search this space first and
  add freedom only when a hold-out test demands it.
- **A free field is the opposite of how the object was made.** No designer with sliders produces a once-around
  sawtooth of rib shifts, which is M16's main pattern. If a fit needs such a field, either the references disagree
  or a construction step is missing. A rib count that isn't divisible by 4 is the prime suspect (§7).
- **Fusion is the wrong place to build the ribs.** Lofting 92 tooth bodies through 30 sections is fragile (F6-1 90/92
  bodies, F7-1 83/92 lofts). Rhino would loft one closed kinked curve per section in seconds. For the print, write the
  outer skin as a mesh/STL straight from Python, since vase mode needs nothing else. Keep Fusion for inspection and
  for the stand. Rebuilding the final recipe in Rhino 8 + Grasshopper would also give **Make2D lines with exactly the
  reference's rules**. That removes the hardest open question in this project: which lines the drawing shows.

---

## 4. What works *(measured)*

| What | Evidence |
|---|---|
| The big form: outline in both views | M14 front 18/19, 3/4 19/19, outline max 0.32 mm |
| The Rhino-style NURBS section | M11/M14 rank 1. A fitted base, not the rib drift, made the gain (M11 conclusions) |
| Global curves: 7-point Bézier radius + cubic twist | few numbers, stable fits; twist lands on 90.47° |
| Rib count and height | 23 per lobe and H 2.0 mm are best at every height |
| Rib paths (identity) | M14 traced-rib error 0.31 mm; zoomed crops show M14 on the drawn lines (A1, 2026-12-14). On the centre column every rib has one drawn line at the same place on M14's rib, with no drift, up to z 150 |
| Python ↔ Fusion parity | F4-1: 0.012 mm; teeth within 0.0035 mm |
| The process discipline | per-segment tables, hold-out view, judge set before results, append-only logs |

## 5. What does not work *(measured)*

| What | Evidence |
|---|---|
| Free rib-layout fields (M15, M16, snap fit) | line scores up (front F1 83–88 %), but traced-rib error 0.95–1.04 mm, 1.4–1.8 mm above z 90; smooth drift of +0.3–0.4 rib |
| A global rib drift (M13) | rejected: traced ribs 1.72 mm |
| Formula sections (rose, superformula, logistic) | rank 6–12 of 12 |
| Knots every 10 mm for twist/radius (M04, M06) | more freedom, worse results, poor locality |
| Sharp triangle teeth | below M16 in every variant; the photos show round crests |
| Photos as a geometry reference | the top photo is a Grande, and the photo layout conflicts with both drawings (user decision: visual check only) |
| Chasing 100 % line match on the JPEG | 0.144 mm/px, lines 0.44 mm wide: a 0.05-rib shift already drops F1@0.3 to 70 % |
| Many tooth bodies lofted in Fusion | F6-1 90/92, F7-1 83/92; a 1 MB script nobody can edit |

---

## 6. What should have been done (hindsight, *opinion*)

1. **Identify the product and look for a vector drawing first.** The reference is a Make2D export, and a PDF/SVG
   probably exists in a product sheet or press kit. The JPEG's resolution is now the main limit on the rib work.
2. **Start from the construction recipe.** Fit its ~15 numbers before scanning generic families. The study M01–M10
   took days to reach what the recipe gives directly.
3. **Make rib identity a hard gate from day one.** Never optimise a line-set score (count, match, F1) without the
   traced-rib check beside it. M13 and M15/M16 failed the same way.
4. **Define "done" by what people see and what the printer can make**, not by the drawing's pixels: about 0.5 mm,
   half a typical vase-mode extrusion width. On a 230 mm lamp nobody sees 0.3 mm.
5. **Keep the acceptance loop current with the models.** `fit-verifier` still checks the M05 pipeline and can't
   judge M15/M16.
6. **Print a test band early.** A 30 mm slice of the waist answers what the drawing can't: groove width, crest
   roundness, and how it glows.

---

## 7. Leads: promising and not

### Promising, in order
| # | Lead | Why | Test (cost) | Drop it if |
|---|---|---|---|---|
| 1 | **Total rib count not divisible by 4** (89–95, especially 91 and 93) | Divide Curve on the closed curve with N = 91 or 93 shifts each lobe's ribs by ¼ rib. Against a 92-rib model, that looks like a ramp around the lamp with one jump of one rib, which is the shape of M16's main field pattern (70 %). It also matches "the quarters differ" (docs/06). Only 88/92/96 were ever tested | M14 surface + N over the full curve; traced-rib check + front line count + 3/4 hold-out (hours) | no N beats 92 in both views. **Tested 2026-12-14 (`rib_count.py`): dropped.** 92 wins the front in all three line rules (sharp F1 63.6 against 57.3 for 91 and 55.9 for 93); the 3/4 view doesn't separate the counts |
| 2 | **M14 layout + M16's smooth groove profile, no field** ("M14-soft") | keeps the right rib identity and gives the soft look; a realistic product candidate now | bench run + one Fusion or STL build (a day) | the groove lines fall clearly off the drawn pairs |
| 3 | **Groove width as one law**: constant in mm (fraction ∝ 1/pitch) or a constant fraction | a designer typed one number; the fitted groove field may just be that law plus noise | fit 1 number against M16's groove field and the lines (hours) | worse than the constant fraction on hold-out |
| 4 | **Hand trace of ~10 lines at z 100–190** (review A2) | the last check on drift; A1 already says "no drift" for the left half | a clicker tool (an hour of the user's time) | — (it always informs) |
| 5 | **Find the vector source** | removes the JPEG ceiling for everything | a web search for product sheets / press kits | nothing found |
| 6 | **Lines drawn like Make2D** (kink edges + silhouettes), or real Make2D in Rhino 8 | model lines then follow the same rules as the reference | test on the stand first, since its straight flutes are known geometry (days) | the stand's lines don't come out right |
| 7 | **A local fix for the two centre waist ribs** (x0 0.08 / 20.0, 1.2–1.3 mm) | a known M11 limit, local and not global | a twist-rate or section knot at the waist only, with the traced-rib check (hours) | it breaks a neighbouring segment |
| 8 | **Test print of a waist band** | the real object, light included | 30 mm band, vase mode (a few hours) | — |

### Not promising: stop or park
- **Free per-rib fields** (M15, M16, snap fit). They buy line score with wrong rib identity (A1), fragile builds and
  ~1,800 numbers.
- **More line-match chasing on the JPEG.** It is below the reference's resolution.
- **Formula families, knots every 10 mm, triangle teeth, a global rib drift.** All measured; all lost.
- **Photos as geometry.** Wrong size, perspective. Keep them as a visual check (the user's decision).

### Scenarios
| If… | then… |
|---|---|
| lead 1 finds N = 91 or 93 | closed: the test (2026-12-14) found 92. So M16's once-around field pattern is a disagreement between the views, or slipped ribs, not geometry |
| lead 1 finds 92 again and A2 confirms no drift | M14 is right about the ribs. Finish with leads 2 + 3 (the look) and 7 (the waist), then print |
| A2 finds a real drift above z 100 | add **one** rib-twist offset δ(z) with 3–4 knots, judged by the traced-rib check *and* hold-out. Not a field |
| a vector source turns up | redo the targets from it first; most of the rib questions get easier at once |
