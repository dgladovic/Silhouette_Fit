# A multi-agent setup for the lamp fit: proposal (2026-12-14)

> **Not part of the workflow.** This is a proposal to discuss. It builds on `docs/04_AGENT_WORKFLOW.md` and the four
> agents in `.claude/agents/`, and on the findings in `REVIEW_2026-12-13.md` and `DESIGN_NOTES_2026-12-14.md`.
> The goal: explore more ideas in parallel, kill wrong ones sooner, and never accept a result the checks can't see through.

---

## 0. Why the current setup stalls

| Symptom | Evidence |
|---|---|
| The agent loop was built for an earlier phase | `docs/04` describes per-segment knot fitting of the M05 pipeline. `fit-verifier` hashes `fit_ribs_result.json` and can't judge M15/M16 |
| Since 2026-12-01 the work runs in the main session, outside any loop | `work/probes/lines/`: 87 scripts, 82 JSON results, 17 logs; `icp_field.py` is steered by 21 environment variables |
| One score family drove the work, with no guard | line count / match / F1 went up while rib identity went wrong. Two candidates and three Fusion builds went by before A1 showed it (traced-rib 0.31 → 1.04 mm) |
| Silent setup errors change the numbers | calling `model.shape(p)` directly drops `orient_deg`: 0.50 instead of 0.31 mm. The M16 Fusion export is turned 0.72° against the fitted model |
| One idea at a time | hypotheses were tried one after another in a single context, which kept filling up and being summarised |
| No list of ideas with their status | what was tried, why, and what killed it lives in long log entries in `docs/06` |
| The slowest step is the user's time in Fusion | builds of candidates that were never cleared (F5-1, F6-1, F7-1 on M15/M16) |

---

## 1. Principles

1. **The unit of work is a hypothesis, not a parameter.** Each one is a card with: the claim, the recipe (how the
   designer would have built it, ≤ 15–30 numbers), the test, the condition that kills it, and a budget.
2. **One frozen measuring bench.** All checks come from one versioned command. Agents can run it but never change it.
   Every bench change must reproduce fixed reference values first (M14: traced-rib 0.31 mm on n 896, outline max 0.32 mm).
3. **Checks in a fixed order, cheapest and hardest first:** rib identity (traced-rib) → outline → front line count →
   line match / F1 → 3/4 hold-out → complexity → buildability. A candidate stops at the first check it fails.
4. **Separate powers.** Whoever proposes never judges. Whoever judges never proposes. Only the orchestrator writes the
   active state. Only the user builds in Fusion and makes design decisions.
5. **Simplest model wins.** Ranking = fit + a penalty per free number. Hold-out data decides ties.
6. **Everything reproducible.** One config file per run (no environment variables), the git hash, the bench version,
   a seed.
7. **Search wide and cheap, then deep.** Run many cards briefly, keep the best third, refine only those (successive
   halving).

---

## 2. The roster

| Agent | Job | Writes | Never |
|---|---|---|---|
| **Orchestrator** (main session) | picks cards, sends out batches, merges results, keeps docs and `PROGRESS.md` true, talks to the user | registry, active state, docs | fits or judges its own candidates |
| **Bench keeper** *(new)* | owns `bench/`: checks, metrics, reference values, crops. Adds a metric only on request; reruns the reference values on every change | `bench/` | changes a reference value to make a result pass |
| **Recipe scout** *(new, 2 in parallel)* | reads the evidence, proposes construction recipes as cards. One scout thinks like a Grasshopper designer, the other like a data analyst (patterns in the fitted fields) | `hypotheses/` | fits anything |
| **Recipe fitter** *(evolves `model-runner`)* | builds one card as a model in its own folder (≤ 30 free numbers), fits it with the bench, reports the full check table | `models/Hxx_*/` | edits the bench, the targets or other models |
| **Skeptic** *(new)* | tries to break every candidate that passes: other explanations, metric gaming (line aliasing!), zoomed crops, hold-out. A1 is exactly what a skeptic runs | `work/skeptic/` | proposes fixes |
| **Gatekeeper** *(rewrite of `fit-verifier`)* | recomputes every check from scratch with the bench, enforces the candidate contract, gives ACCEPT / REJECT | `work/verify/` | trusts a number it didn't recompute |
| **Evidence agents** | reference tracer (identity-preserving line traces + crops for the user to confirm), coverage mapper (which rib/height cells each view sees), source hunter (web search for vector product sheets; never sends user details) | `work/evidence/` | change targets (the orchestrator does, after the user agrees) |
| **Build engineer** *(new)* | STL straight from Python (vase-mode skin), Fusion export, a loft simulator, a parity test, exact step-by-step instructions for the user's Fusion runs, reading `fusion_runs/` (Fusion MCP read-only) | `models/*/fusion/`, `work/build/` | runs Fusion builds itself |
| **lamp-probe** (keep) | sensitivity of one parameter, now through the bench | `work/probes/` | — |
| **segment-fitter** (park) | useful only for knot models; recipe models have global curves | — | — |

Use the strongest model for the scouts, the skeptic and the gatekeeper, where judgement matters. Use a cheaper model
for mechanical sweeps and exports.

---

## 3. The loop

```
             ┌──────────── hypotheses/ (cards: open · running · killed · accepted) ◄──── scouts add cards
             │
 orchestrator picks a DIVERSE batch of 3–6 cards
             │
             ├─► recipe fitter × 3–6 in parallel (each in its own git worktree, time budget)
             │        └─► bench: checks in order, stop at the first fail, crops for every fail
             │
             ├─► the best third goes on: refine (2nd budget) ─► skeptic tries to break it
             │
             ├─► gatekeeper: recompute everything, contract, ACCEPT / REJECT
             │
             ├─► user: look at the crops and the 19-segment table, decide
             │
             └─► build engineer: STL / Fusion script + exact instructions ─► user builds
                      └─► fusion_runs/ ─► bench compares build vs model ─► log, card closed
```

Every card ends with a status and a one-line reason ("killed: traced-rib 1.04 mm > 0.5"). The registry index is the
first thing every agent reads.

---

## 4. Build these first (in this order)

1. **`bench/`, one command:** `python -m bench run <model_dir> [--config run.json]`
   - loads models only through `study.load_model` (orientation included) and asserts the 29-value parameter layout
   - checks: traced-rib with layout fields (`work/probes/lines/traced_check.py` is the start), outline front + 3/4,
     front line count per height, line match / F1 front, 3/4 hold-out, number of free values, Python ↔ Fusion parity
   - output: `gates.json`, the 19-segment table (S01–S19 before → after against the active model), crops of the
     worst places (like `traced_check_zoom.png`)
   - `bench anchors`: reruns M14's reference values; must pass before any bench change is merged
2. **Model contract v7.** A model exposes `shape(p)`, `layout(k, z)` (rib positions), `profile`, `n_free`,
   `export_stl()` and `export_fusion()`; settings come from one JSON file; no environment variables.
3. **Hypothesis registry.** `hypotheses/INDEX.md` (one line per card) + `hypotheses/Hxx.md` cards.
4. **Candidate contract.** Each candidate names the model folder, config, git hash, bench version and checks. The
   gatekeeper refuses anything else.
5. **Run cache.** The config hash maps to results, so nothing is computed twice.
6. **Parallel runs.** One git worktree per fitter (the Agent tool's `isolation: "worktree"`), and a CPU budget per
   agent. The renderer takes ~1 s per view; move it to the GPU only if rounds get slow.

---

## 5. A first concrete round

**Round 1: settle the facts (one day)**
- A1: done (traced-rib: M14 0.31, M15 0.95, M16 1.04 mm).
- Reference tracer: identity-preserving traces of ~10 lines at z 100–190, crops for the user to confirm (A2).
- Coverage mapper: which cells the front and the 3/4 see (A3).
- Source hunter: vector product sheet or press drawing.

**Round 2: recipe tournament (1–2 days).** Cards for the first batch:

| Card | Recipe | Free numbers beyond M14's surface |
|---|---|---|
| H01 | total rib count 89–95 over the full curve (one per agent, or one agent sweeping). *90/91/93/94 done 2026-12-14: 92 wins, dropped* | 1 integer + phase |
| H02 | M14 layout + M16's smooth groove, no field ("M14-soft") | 0–3 (profile) |
| H03 | groove width as a law: constant mm against constant fraction | 1 |
| H04 | twist locked at 90.0° (the typed value), refit the rest | −1 |
| H05 | rib height ∝ pitch | 1 |
| H06 | asymmetric (swirled) section, 2 more control-point offsets | 2 |
| H07 | crest-arc + kinked groove section with Make2D-style lines (stand first) | 2–3 |
| H08 | one rib-twist offset δ(z), 3–4 knots (only if Round 1 shows drift) | 3–4 |

The best 1–2 go to the skeptic, then the gatekeeper, then the user, then a build.

**Round 3: build and print.** STL straight from Python, plus a test band of the waist.

---

## 6. Prompt templates (short, so a fresh agent doesn't need the whole history)

**Recipe fitter**
> Card `hypotheses/H03.md`. Build it as `models/H03_groove_law/` under contract v7 (`bench/CONTRACT.md`). Fit with
> `bench fit`, at most 45 min of compute. Report `bench run` output: the checks table, the 19-segment table against
> M14, and the crops. Don't edit `bench/`, `targets/` or other models. Stop at the first failed check and report it.

**Skeptic**
> Candidate `work/candidates/<id>/`. Find a reason it is wrong. Required: the traced-rib check with crops at the 3
> worst places, line-pair aliasing (does a shift of g or 1 − g rib score almost as well?), hold-out 3/4, and the
> segments with the largest gain (are they real lines or noise?). Report: BREAKS / HOLDS, with the evidence.

**Gatekeeper**
> Recompute everything for `work/candidates/<id>/` with `bench run` at the bench version named in the contract. Apply
> the check order and the regression rule (`segments.json`). Verdict ACCEPT / REJECT / STALE, with the table.

**Recipe scout**
> Read `hypotheses/INDEX.md`, `DESIGN_NOTES_2026-12-14.md` §3 and §7, and the latest gates. Propose ≤ 3 new cards a
> Grasshopper designer could have built with ≤ 5 extra numbers. Each card: claim, recipe, test, kill condition, cost.
> Don't repeat killed cards.

---

## 7. Efficiency rules

- **Cheap checks first.** The traced-rib check costs seconds and would have stopped M15/M16 on day one.
- **Short briefs.** Each fresh agent gets the bench command, its card and the contract, not the project history.
  That saves context and avoids re-deriving facts.
- **Parallel by hypothesis, not by height segment.** The segments are coupled through global curves; segment
  parallelism suited the old knot models.
- **One writer per file.** Agents write only to their own folders; the orchestrator merges.
- **Reports fit on one screen,** plus the path to `gates.json`.
- **Spend the user's time only on decisions and Fusion runs.** Each Fusion run tests a candidate that has already
  been cleared, with exact instructions prepared.
- **Budgets.** If a card hits its budget without passing, it is killed and logged, not extended quietly.

---

## 8. From today's agents to this setup

| Today | Change |
|---|---|
| `lamp-probe` | keep; point it at the bench |
| `segment-fitter` | park; keep for knot models only |
| `model-runner` | becomes the **recipe fitter**: card-driven, ≤ 30 numbers, E1–E6 sweeps optional |
| `fit-verifier` | becomes the **gatekeeper**: bench-based, identity first, field-aware, contract-checking |
| — | new: bench keeper, recipe scout, skeptic, build engineer, evidence agents |
| `docs/04` loop | replaced by §3; the per-segment table and the regression rule stay |

## 9. Risks and answers

| Risk | Answer |
|---|---|
| Agents tune to the bench | a frozen bench, the skeptic, the hold-out view, crops for the user |
| Many agents cost too much | successive halving, budgets per card, cheaper models for mechanical work |
| Python and Fusion drift apart | the build engineer + a parity check in the bench (target ≤ 0.012 mm, like F4-1) |
| Coordination overhead | the registry is the only source of truth; the orchestrator is the only merger |
| The drawing itself is the limit | the source hunter + a "done" bar set by what people can see, not by pixels |
