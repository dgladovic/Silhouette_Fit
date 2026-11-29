# M03 S08–S11 — crease-tuned

Free: c8@80 = +0.0000, c8@95 = +0.0000, c8@110 = -0.0020 (all M03 params frozen)  
Cost 72.94 → 71.95 · constraints OK · regressions none  
Command: `FIXED=0,0,-0.002 python work/candidates/20261123-2334_M03_S08-S11_scripts/fit_candidate.py crease-tuned c`

## As built, before → after

| Seg | front | sil_max | sil_bias | rib_mean | within1 % | v34_mean | 3/4 |
|---|---|---|---|---|---|---|---|
| S01 | F→F | 0.70→0.70 | +0.46→+0.46 | 0.13→0.13 | 100→100 | 1.84→1.84 | F→F |
| S02 | P→P | 0.32→0.32 | +0.22→+0.22 | 0.19→0.19 | 100→100 | 1.16→1.16 | F→F |
| S03 | P→P | 0.23→0.23 | +0.19→+0.19 | 0.18→0.18 | 100→100 | 1.13→1.13 | F→F |
| S04 | P→P | 0.19→0.19 | +0.07→+0.07 | 0.24→0.24 | 97→97 | 0.95→0.95 | F→F |
| S05 | P→P | 0.18→0.18 | -0.08→-0.08 | 0.28→0.28 | 97→97 | 0.62→0.62 | P→P |
| S06 | P→P | 0.17→0.17 | +0.09→+0.09 | 0.35→0.35 | 94→94 | 0.73→0.73 | P→P |
| S07 | P→P | 0.16→0.16 | -0.05→-0.05 | 0.44→0.44 | 84→84 | 0.42→0.42 | P→P |
| S08 | F→F | 0.20→0.20 | +0.09→+0.09 | 0.60→0.60 | 77→77 | 0.29→0.29 | P→P |
| S09 | F→F | 0.31→0.32 | -0.16→-0.17 | 1.02→1.02 | 73→73 | 0.44→0.44 | P→P |
| S10 | F→F | 0.26→0.28 | +0.04→+0.05 | 0.77→0.77 | 78→78 | 0.52→0.52 | P→P |
| S11 | F→P | 0.76→0.55 | -0.46→-0.29 | 0.68→0.70 | 88→88 | 0.60→0.65 | P→P |
| S12 | P→P | 0.45→0.25 | -0.20→-0.06 | 0.71→0.73 | 86→86 | 0.55→0.64 | P→P |
| S13 | P→P | 0.34→0.35 | -0.21→-0.20 | 0.61→0.61 | 83→83 | 0.54→0.55 | P→P |
| S14 | P→P | 0.17→0.18 | +0.01→+0.01 | 0.48→0.48 | 91→91 | 0.49→0.50 | P→P |
| S15 | P→P | 0.14→0.14 | -0.01→-0.01 | 0.35→0.35 | 100→100 | 0.53→0.53 | P→P |
| S16 | P→P | 0.10→0.10 | +0.01→+0.01 | 0.37→0.37 | 100→100 | 0.50→0.50 | P→P |
| S17 | P→P | 0.14→0.14 | +0.10→+0.10 | 0.40→0.40 | 100→100 | 0.44→0.44 | P→P |
| S18 | P→P | 0.22→0.22 | +0.12→+0.12 | 0.45→0.45 | 100→100 | 0.57→0.57 | P→P |
| S19 | P→P | 0.22→0.22 | +0.07→+0.07 | 0.45→0.45 | 100→100 | 1.02→1.02 | F→F |

Totals: front 14→15/19, 3/4 14→14/19, ribs 0.427→0.429 mm, within1 91.8→91.8 %, 3/4 mean 0.743→0.751, outline max 0.76→0.70
Refit 3/4 camera (secondary): 3/4 14->14/19, mean 0.742->0.750
Exact curves: front 14→15/19

Note: hand-set, not fitted. The protocol fit gives c8@110 = -0.0029, which moves S12 v34 by +0.17 (a regression). c8@110 = -0.002 is the largest value that keeps S12 v34 within +0.1 (+0.096). Cost 71.95 vs 71.77 fitted: the objective is flat here. Margins are thin: S11 bias -0.291 (limit 0.30), S12 v34 +0.096 (tolerance 0.10).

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
