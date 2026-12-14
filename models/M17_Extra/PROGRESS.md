# M17_Extra progress (append-only below the status block)

**Status (2026-12-14):** Fusion script `fusion/M17_Extra/M17_Extra.py` exported and checked. Waiting for the user's Fusion
build and DumpCanvas. This is a model for visual comparison with M16. It is not a candidate in `work/candidates/`, not
verified and not active. Its background (the hand traces and groove laws) is in `DESIGN_NOTES_2026-12-14.md`, outside the
docs workflow.

## 2026-12-14 — created and exported
- User: "build it in fusion, call it M17 - Extra". The model is the combined groove-width law
  (`work/hand_trace/groove_law_combined.py`):
  - 13 numbers, the same on all four lobes;
  - fitted to the gates (×1, axis rule ×2) and to the three hand-trace sets (×2).
- Folder layout: `model.py` is a copy of M16's `model.py` (M16 itself not touched), with these changes:
  - ID / TITLE;
  - `oriented_shape()`, so orient_deg = −0.72° is in the export;
  - 39 sections, uniform every 5 mm;
  - `inv_remap()` / `dense_t()`: fit points even in actual position;
  - BASE_DEPTH 2.5 mm.
  - `E0_fit/params.json` = M16's (M14 + orient).
  - `E0_fit/field.json` = `groove_law_combined_field.json`, with g → g_ref, M16's profile, and the law numbers and formula.
- **Reproduction** (`work/hand_trace/m17x_check.py`):
  - twist identical;
  - teeth vs the fit's teeth max 2.05 µm;
  - groove width identical;
  - as built 39 / 30 sections vs design 1.1 / 2.4 µm.
- **Gates, 'ridge' reading** (the reading the fit used): count 60 % (+0.5), axis front 80 %, axis 3/4 66 %, match 60.2 %,
  F1 61.7, 3/4 F1 70.6. This equals the combined fit exactly.
- **Gates, 'ridge2' reading** (axis_check default since 20:33, set by the other session): 59 % / 80 % / 66 % / 60.1 % / 62.1.
  M16 under the same check: 72 % / 72 % / 65 % / 82.2 % / 83.2.
- **Per segment ('ridge')**:
  - count: 42 60 71 13 50 49 85 35 68 100 100 91 24 84 18 57 85 82 28
  - axis: 48 63 83 52 49 77 100 100 100 100 100 100 100 99 99 85 28 75 89
  - match: 43 47 41 40 42 46 57 65 67 65 68 69 74 75 78 65 66 75 74
- **Outline and smoothness, as built:** front half-width mean 0.116 / max 0.340 mm; 3/4 residual 0.317 mm; rib bend max 0.019;
  tooth width 0.94–1.06; apex max 0.89 mm.
- **Fusion export checks** (`work/hand_trace/m17x_fusioncheck.py`, `m17x_npt_probe.py`):
  - First pass, M16's export settings unchanged:
    - spline vs true tooth reported as 0.37 mm. That was an artefact: the reference was sampled even in t, and the steep
      remap of wide grooves puts those samples ~0.6 mm apart near the valley.
    - valley corners down to 15.6°.
  - Fixes:
    - fit points even in actual position, half of them by true curve length (MIX 0.5), NPT 14. Spline vs true max 34 µm,
      median 8 µm (M16: 48 / 8). Closest fit points 234 µm.
    - V base 1.5 → 2.5 mm: valley corners at least 28.5°, median 42.2°.
  - Result: 0 self-crossing profiles, 0 neighbour overlaps, tooth ends equal the base ends (0.00 µm).
  - Probe:
    - NPT 18 gives 23 µm, but the closest fit points drop to 185 µm;
    - a 3.0 mm base gives corners of at least 34°.
- **Export:** `fusion/M17_Extra/M17_Extra.py`, 1.25 MB, compiles. Dry run with a stand-in adsk API (`work/hand_trace/dryrun/`):
  39 planes, 78 sketches, 3,588 splines, 7,176 lines, 92 lofts × 39 sections, all profiles matched, log written.
- **Next:**
  1. User Fusion build (new empty design), then DumpCanvas → `fusion_runs/F9-1_M17_Extra.txt` (or the next free run number).
  2. Visual comparison with M16 (F8-1).
