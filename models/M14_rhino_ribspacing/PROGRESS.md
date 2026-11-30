# M14_rhino_ribspacing — progress

## Status  (overwrite this block only)
- State: ACTIVE model (since 2026-12-01)
- Best E0 (as built): front 18/19, 3/4 19/19, traced ribs 0.31 mm, rib lines 49.6 %, Fusion-verified (F4-1)
- Next: waist drift-and-return spots: local twist / lobe-shape corrections guarded by the traced ribs

## Log  (append only, newest at the bottom)

### 2026-11-30 23:24 — model created from the line fit (step 7) (kernel v6)
- M11 E0 params + rib layout: phase 0.038, spacing (c1,s1,c2,s2) = (-0.030,-0.025,0.070,-0.025), H 2.032, N 23, arcN
- kernel teeth = probe teeth (4e-5 mm); kernel line metric 49.6 % (= step 7)
- checks with M11 camera: front 18/19, 3/4 19/19, traced ribs 0.31 mm, outline max 0.32 mm
- Fusion script fusion/M14/M14.py with embedded kernel teeth (exact), compiles; not yet built in Fusion

### 2026-11-30 23:33 — Fusion build F4-1 verified (kernel v6)
- user built fusion/M14 (23 bodies); DumpCanvas vs kernel as built: outline mean 0.003 / max 0.012 mm -> embedded-teeth export works in Fusion

### 2026-11-30 23:33 — step 8: variable apex height H(z) (probe, radius compensated so the outline stays) (kernel v6)
- one-knot sweep: bottom and top prefer lower H, middle about 2.0-2.3
- fit H(z) at z 0/63/127/190 = 1.70 / 2.25 / 2.05 / 1.19 mm: 9-zone mean 49.9 -> 51.8 %, mostly the top band (sides 45.6 -> 53.5, middle 52.9 -> 57.5); top centre 47.3 -> 43.9
- 3/4 lines 55.3 -> 56.0 %, outlines unchanged; not applied yet (needs kernel H(z))

### 2026-11-30 23:35 — decision: variable rib height H(z) not adopted (user) (kernel v6)
- gain +1.9 points (9-zone mean 49.9 -> 51.8 %) judged not worth 4 extra parameters and another Fusion build; constant H 2.032 mm stays

### 2026-11-30 23:36 — made the ACTIVE model (user decision 2026-12-01) (kernel v6)
- ACTIVE_MODEL.json points here; M11 entry backed up in work/history/2026-12-01_ACTIVE_MODEL_M11.json
