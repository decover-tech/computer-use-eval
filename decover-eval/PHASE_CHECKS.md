# Phase checks — what to check before saying "approved, continue"

**Every time, first (10 minutes):**

1. `decover-eval/STATUS.md`: every item up to this point `done` with evidence (commands, numbers, paths); gate lines listed with results; no open P0/P1; budget log within the cap; the newest handoff says what to look at.
2. Terminal:
   ```bash
   cd ~/desktop-app-workspace/computer-eval/wt-eval
   git log --oneline -20                                  # one clear commit per item
   git status                                             # clean
   git branch -vv | grep eval                             # no "[origin/...]": nothing pushed
   git -C ../computer-use-eval status --short             # prints nothing (main checkout untouched)
   git -C ~/desktop-app-workspace/backend status --short  # unchanged by the eval
   source .venv/bin/activate && cueval budget status --by system
   ```

If anything fails, tell the agent exactly what you saw (screenshot + command). It fixes it before continuing.

---

## CP1 — systems connected (after M2)

| Check | Pass if |
|---|---|
| Sign-ins | `cueval targets check --target stage` shows the Decover Eval org, the skills catalog version and Computer web features; no token printed anywhere |
| One task per system | one completed run for each system in the active profile, with a bundle (final message, files, sources) |
| Operator dry run | Leshani or you ran one pack on Perplexity Computer and Claude Cowork from the pack alone; import accepted |
| Replit | one MCP-driven run produced a captured result; limits written down |
| Capability matrix | filled for every system, with evidence |
| Spend | within the Phase 1 cap so far |

**Try:** `cueval systems matrix` — read the table; anything "unknown" needs a reason.

---

## Phase 1 — the first closed loop (after M6)

| Check | Pass if |
|---|---|
| Tests | count ≥ the M1.1 baseline, 0 failures; V1 scoreboard byte-identical |
| Budget stop | a $1 campaign stopped at ≤ $1.10 |
| Broken systems | each of the 8 caught on ≥ 90% of applicable pilot tasks; padding never beats the oracle |
| Critical-error recall | judges ≥ 0.90 on the 20 rated outputs |
| Pilot report | answers Q1–Q8 in plain words; every number has n and an interval; APIs labelled "API", apps labelled by route |
| Sheet | first tab matches Ravi's layout exactly (open it next to his sheet); 24 rows filled |
| Gap cards | each cites evidence you can click; types make sense to you |
| Costs | measured unit costs replaced the estimates (PLAN §3.8 updated) |
| Review | the independent reviewer's report shows no open P0/P1 |
| Spend | ≤ the Phase 1 cap of the active profile |

**Try (15 minutes):**

1. Open the report (path in the handoff). Click two evidence links: they open the run folder and the judge's verdict.
2. Pick three tasks; read Decover's answer and the best competitor's; do the five scores feel right? Note any you disagree with — that is calibration data.
3. Open one gap card; does the suggestion follow from the evidence?

**Red flags:** a number without n or interval; an API shown as an app; a gap card without evidence; any held-out text anywhere; product repos changed; a token visible anywhere.

---

## Phase 2 — full suite, trusted, monthly (after M11)

| Check | Pass if |
|---|---|
| Suite | 100 dev tasks `signed_off`; 30 held-out sealed by the custodian (counts only visible to you) |
| Contamination scan | 0 hits |
| Calibration | per-dimension kappa ≥ 0.6; Overall ICC ≥ 0.75; checklist macro-F1 ≥ 0.80; critical-error recall ≥ 0.90; human–human kappa ≥ 0.6; same-family gap ≤ 0.5 |
| Invariance | same content, four presentations: mean difference ≤ 0.3, no usable flip |
| UX | raters agree (kappa ≥ 0.6 per dimension); UX section in the report |
| Baseline v1.0 | full campaign report + sheet; held-out shown as aggregates only |
| Closed loop | ≥ 2 gap cards `verified` with evidence |
| Audits | ledger within 5% of invoices and Decover usage; privacy audit clean |
| Team | a teammate ran a small campaign from `docs/eval-v2/TEAM_GUIDE.md` in < 1 hour |
| Spend | ≤ the Phase 2 cap of the active profile |

**Then:** share the report and sheet with Ravi. Merging `akshay/eval-v2` into `akshay/next` and pushing are your decisions; the agent never pushes.
