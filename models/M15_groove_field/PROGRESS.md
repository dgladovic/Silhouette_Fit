# M15 — progress (append-only; status block on top may be overwritten)

**Status (2026-12-13):** candidate. Front F1@0.5 85.0 % (as built), 3/4 73.7 %. Needs: Fusion build + DumpCanvas, fit-verifier.

## 2026-12-13
- Created from the line-fit probes (docs/06 2026-12-13 sections): M14 surface + layout field + groove-width field +
  rounded-groove profile (hs 0.3, p 4). field.json from icp_field_c210_final.json.
- m15_check.py: design 85.1 / as built 85.0 % front F1@0.5; @0.3 74.6 %; 3/4 73.7 %; outline no worse than M14.
- Fusion script exported (`fusion/M15/M15.py`), compiles; teeth closed (p2(k) = p1(k+1) exactly). Not yet built in Fusion.
- Candidate: work/candidates/20261213-1534_M15_groove_field (per-segment table, line overlays). 3/4 regressions S14, S19.
