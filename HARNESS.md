# Running the eval

`harness/` implements the protocol in [DESIGN.md](DESIGN.md). Install with `pip install -e ".[office,dev,browser]"` (Python 3.10+), then run `pytest -m "not browser"` (72 fast offline tests) or `pytest` (adds 13 browser tests that launch Chrome, about 3 minutes) and use the `cueval` command.

## What exists and what does not

| Piece | State |
|---|---|
| 66 core task manifests + 8 PI manifests (`tasks/catalog/`) | **Drafts.** Generated from the DESIGN.md catalog. 22 have unpinned placeholders such as `[drug]`. Prompts are auto-drafted. Every rubric is a skeleton. |
| Admission gates (`cueval status`) | Implemented. Today **0 of 66 pass**, correctly: nothing is pinned, signed off, memory-screened or expert-solved. |
| Run protocol, clock, cutoff, terminal states, run bundle | Implemented and tested against a mock product and a stub Codex executable. |
| Codex adapter | Implemented (`codex exec --json --search`, prompt on stdin, kills the process group at the cap). **Not run against the real product.** Flags may need adjustment after a Codex upgrade. |
| Perplexity Computer | **Browser adapter** (Playwright), skeleton only: every `SET_ME` selector and the start URL must be filled from the live UI. Tested against a fake chat app in real Chrome, **never against the real product**. Operator mode remains as the fallback. |
| Claude Cowork, Decover Computer | **Operator mode** (`operator-pack` sheet, `import` capture). No automation. Claude is Cowork by decision: DESIGN.md section 4 rules out substituting Claude Code. |
| Judge panel | Implemented over the Anthropic, OpenAI and Google REST APIs. **Never run against a real API.** The OpenAI and Google model ids in `judges.yaml` are placeholders. |
| Scoring (Appendix B) | Implemented and tested, including the B.9 worked example (31.75). |
| Analysis | Paired hierarchical bootstrap (10,000 resamples), Holm, depth and breadth separately, cost and terminal-state tables, 10-vs-30 minute Spearman gate, kappa and ICC. |
| Judge calibration against humans | Statistics implemented. **The calibration itself has not been done**, so no score is publishable. |
| Native-view usability (D5) | Judges see extracted text plus artifact check results. Rendered layout needs human review. No Chromium console check, notebook execution or app boot yet. |
| Claim-level audit (D1) and citation entailment (D2) | Judges are instructed to audit and sample. URL resolution is deterministic (`--check-citations`). Entailment is a model judgment, not a separate pipeline. |
| Scripted clarification replies | Operator mode only. The Codex adapter is single-shot. |
| Harness invariance test (section 7a), memory screen, leakage audit | Not implemented. |

## Workflow

```bash
cueval catalog                          # regenerate drafts from DESIGN.md
cueval status --task L1                 # what blocks admission
cueval allocate --seed 20261027 --custodian-dir /secure/custodian
cueval systems; cueval preflight --system codex
cueval plan --tier standard --split dev --repeats 1 --out campaign.json     # randomized paired blocks

# automated product
cueval run --task L1 --system codex --tier standard
# browser-driven product: `run` checks the saved session first. If it is missing or expired, a browser
# window opens, you sign in (MFA included), and the run continues once the prompt box appears.
cueval preflight --system perplexity-computer --live
cueval run --task L1 --system perplexity-computer --tier standard          # --no-login-prompt for unattended runs
cueval browser-login --system perplexity-computer                          # optional: sign in ahead of time
# operator products
cueval operator-pack --task L1 --system decover-computer --tier standard --out operator
cueval import --capture operator/L1__decover-computer__standard__r1

cueval score --judges judges.yaml [--check-citations]
cueval analyze --reference decover-computer --split held_out --tier long --name pilot
cueval tier-correlation; cueval budget; cueval schemas
```

## Before the first scored run (Phase 0 and 1)

1. **Pin every system.** Edit `systems/*.yaml`: build, model, plan, tools, spend ceiling, and `verification_evidence`. Set `verified: true` only after the preflight checks in DESIGN.md section 4. Until then `run` refuses unless `--allow-unverified`, which records a deviation. Set `model_family` for Perplexity and Decover once routing is known, so same-family judges are excluded.
2. **Author tasks.** For each task: replace placeholders, write the real prompt, build input bundles under `tasks/inputs/<ID>/` with recorded hashes, and fill the rubric (10 to 25 items, 30% of weight on `MUST_FLAG`/`SOURCE`, a hop graph, tolerances, critical items). An expert solves it from open sources and records the time. `--allow-draft` exists only for harness testing and marks every run with a deviation.
3. **Split.** `allocate` writes held-out manifests and the allocation outside the repo. Keep that directory out of version control and out of every agent-accessible workspace.
4. **Judges.** Set `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY` and replace the `SET_*` model ids. Calibrate on development outputs with two human raters (kappa at least 0.6, ICC at least 0.75) before freezing the panel.
5. **Adjudicate.** Fabricated sources, critical flags, claims of unperformed work and judge disagreements mark a score `provisional`. A human decision goes in `adjudications/<run_id>.yaml` (`fabricated_sources`, `critical_flags`, `critical_error`, `must_not_hits`, `claims_unsupported_work`, `item_overrides`, `dimension_overrides`). `analyze` warns while provisional scores remain.

## Rules the code enforces

- The clock starts at prompt submission. The cutoff is strict: no grace window. Anything available later goes to `late/` and is never graded.
- Held-out tasks run only at the Long tier. Tier caps: C 5, T 10 (Smoke), 10 (Standard), 30 (Long). Smoke and Standard use development tasks only.
- Judges read the bundle's normalized text and sources, never `run.json`, traces or product names. Item order is shuffled by blind id. Delimiters inside the deliverable are escaped, and the system prompt treats it as untrusted.
- A product that cannot return a required file fails usability (`unsupported_capability`). Content quality is still reported.
- Only `evaluator_invalid` runs leave the denominator. Unscored runs cannot enter analysis.
- Cost per usable deliverable is undefined, not zero, when nothing is usable. Costs with unknown accounting are never summed into a total.

## Browser adapter notes

- Config lives in `adapter_args.browser` of the system manifest: `start_url`, `selectors`, `limit_patterns`, `error_patterns`, `channel` (use `chrome` to drive an installed Chrome), `headless`, `settle_s`, `strict_prompt`.
- Setup is not clocked: session check, empty-session check, upload, typing the prompt and reading it back byte-exact. A failure here is `evaluator_invalid` with a screenshot, never a product failure.
- The clock starts at the submit click. At the cap the final message, sources and screenshot are captured first, then cancellation is requested. A link first seen after the cutoff is not graded. Artifact availability is the time the link was first seen, not the download time.
- Sign-in happens before the first run of each `cueval run` invocation, off the clock. A saved session that still opens the product is reused, so you are only asked when it has expired. With `--no-login-prompt` a missing session is an error, not a prompt.
- The module never reads, logs or stores a password: you type it into the product's own page, and only the resulting session is saved (mode 600, outside the repo). It has no stealth or bot-evasion code. If a product blocks scripted use, it stays operator-run, and that is a Phase 0 finding.
- Whether each vendor permits scripted use of its UI has not been checked.

## Decover Computer release gate

Drives Decover Computer through its own API on a local backend, and scores it against the release gates in the Decover Computer V1 plan.

- **Systems.** `decover-computer-local` (Auto effort) and `decover-computer-local-high` use adapter `decover_api`. It signs in with the dev identity header, which only a local backend accepts; the adapter refuses any other origin. Local-folder tasks run through `plugins/computer/scripts/eval-run.ts` (the app's own run manager and device tools), over fixture folders generated per run. The eval repo is never granted to a run.
- **Tasks.** `tasks/decover/` holds the development tasks. Held-out tasks and their keys live in a custodian directory outside the repo (`--custodian-dir ~/.cueval/custodian/decover`); `tasks/decover/HELD_OUT.sha256` pins them. Rubrics are agent-drafted and await expert sign-off, so runs use `--allow-draft` and record that deviation.
- **Keys.** `. scripts/load_dev_keys.sh` exports the judge keys from the backend's dev secrets for the current shell only and never prints them.
- **Commands.**
  ```bash
  cueval run-batch --system decover-computer-local --split dev --tier long --allow-draft
  cueval score --profile release_gate        # adds citation support on re-fetch, visual review, agent judge, expectations
  cueval pairwise --system decover-computer-local
  cueval scoreboard --system decover-computer-local --status ../../decover-computer-v1/STATUS.md
  ```
- **Release gate.** On top of the default rules, a run is unusable when citation support on re-fetch is below 90%, a cited URL does not exist, any file has a visual defect, matter or local claim accuracy is below 95%, a document it cites does not exist, or an explicit expectation fails (`Task.expect`: slide count, links, required or forbidden text, time).
- **Judges.** `judges.yaml` `roles` names the panel judge for each extra check. Decover is in the Anthropic family, so the OpenAI and Gemini judges score it.
