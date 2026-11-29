
## Diagnosis (shared by all 4 candidates; raw output in `work/candidates/20261123-2334_M03_S08-S11_scripts/diag_output.txt`)
- Excluded checkpoints: only the kernel's (rib x0 = −40.7, tracer spread > 1 mm, all of z 15+). None were added.
- Signed rib errors in S08–S11 are **not a common shift**: at z = 96 they are −0.31, −0.92, +0.23, −0.28, +0.53, +0.37,
  **+2.03**, −0.42, **−1.90** mm (mean ≈ −0.1). As angles (local base θ → deg): 1.3° +1.4, 7.6° −0.3, 16.3° −1.9,
  19.4° −0.2, 25.7° −0.7, 34.3° +0.2, 62° −0.2, 77° +0.3, 85° +0.2. A twist bump can't fix this, and neither can a
  smooth base change: neighbouring ribs only 3° apart differ by 1.7°.
- **3 drawn ribs cause the whole rib failure**: x0 = 0.1 (θ 1.3°, +1.5…+2.3 mm from z 70 up), x0 = 20.0 (θ 16.3°,
  −1.2…−1.9 mm), x0 = 40.6 (θ 46.5°, −5.5 mm at z 84, where the drawn rib merges into the right outline at x = 81.6
  together with rib 49.2, so it is almost certainly a tracer error). Without them S07–S13 have ribs 0.23–0.47 mm and
  97–100 % within 1 mm, so every segment passes on ribs. Their tracer spreads are ≤ 0.6 mm, so the kernel keeps them.
  Whether to exclude them is a kernel/targets decision for the orchestrator.
- The crease term can't move these ribs: cos8θ − 1 ≈ 0 at θ ≈ 0° and 45°. With angle_half placement it only scales
  the radius at a fixed θ. This differs from M07, whose arc placement lets the base shape move rib angles.
- **Outline in S11**: the drawing has a sharp waist corner at z = 102 (half-width 90.15, then +0.36 mm in 1 mm). The
  model's corner is softer, so it sits 0.6–0.76 mm low from z 103 to 108. The 8θ crease is a strong outline lever
  (c = 0.005 shifts the outline by about 0.4–0.5 mm near the lobe hand-over). Twist barely helps.
- **Conflict**: raising the outline in S11–S12 makes the 3/4 view worse in S12 (+0.10 to +0.17 mm), because the 3/4
  drawing wants a smaller outline there (MODEL.md E3).
- Evaluation: built, with the E0 3/4 camera fixed (as in the E1–E6 sweeps). Refitting the camera moved v34 in segments
  whose shape had not changed, by up to ±0.25 mm, so refit numbers appear only as a secondary line.
