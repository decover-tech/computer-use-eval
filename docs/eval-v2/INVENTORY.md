# Inventory: what Eval v2 reuses, extends or replaces

Audit of `akshay/next` @ `1476495` (2026-11-23), the branch point of `akshay/eval-v2`. Default is **reuse**; nothing listed here is deleted. Legacy commands keep their behaviour and the V1 scoreboard stays byte-identical (checked against `~/.cueval/data/legacy-golden/`).

## Baseline

- Fast suite: `pytest -m "not browser"` → **109 passed, 19 deselected** (38 s) in `wt-eval` at the branch point. HARNESS.md's "72 fast / 13 browser" is stale.
- Not hermetic at the branch point (fixed or recorded in M1.1):
  - `tests/test_browser_adapter.py` probed for a browser at import, so collection launched Chromium even under `-m "not browser"` → probe made lazy (same tests, same assertions).
  - `tests/test_decover.py::test_citation_support_rates_pairs_against_fetched_pages` serves a page < 5,000 characters, so `citation_support.rendered_text` starts headless Chromium against `127.0.0.1`. Local only, no network; kept.
  - `test_judges_and_validators.py::test_validators_xlsx_html_docx` runs `soffice` when it is on `PATH` (no assertion on it).
- No test reads the repo's `runs/` or `scores/`; all use `tmp_path`.

## Data layout

- Legacy: code and data share `--root` (default `.`): `runs/`, `scores/`, `judgments/` (all gitignored), `reports/<name>.md`; `compare` and `sourcing` write relative to the current directory and `compare` embeds a timestamp.
- v2: everything produced goes under `CUEVAL_HOME` (default `~/.cueval`, `harness/home.py`, `cueval paths`).
- Legacy snapshot `~/.cueval/data/legacy/` (read-only, `MANIFEST.json`): the main checkout's runs, scores, per-run judgments and pairwise verdicts for tasks whose file exists in `tasks/` (238 runs; the 55 runs on legacy held-out ids were skipped by name and never opened). `~/.cueval/data/legacy-root/` = this worktree's `tasks/` + the snapshot, used as `--root` for legacy checks. Golden scoreboards in `~/.cueval/data/legacy-golden/` (14, `SHA256SUMS`); four were checked byte-equal to the main checkout's own output.

## Modules

| Module | Lines | Verdict | Notes for v2 |
|---|---|---|---|
| `models.py` | 270 | **extend** (M1.2) | Every model is `Strict` (`extra="forbid"`). No `schema_version`. Literals: status `draft/admitted`, split `unassigned/dev/held_out`, `data_sources.mode` `web/files/web+files/none`, six terminal states, tiers `smoke/standard/long`, checklist types. v3 fields go on the models themselves (legacy loaders then accept them). |
| `runner.py` | 123 | extend | `task_hash`/`system_hash` = `sha256_json(model_dump())` incl. defaults (`:89`); nothing reads them → hash a dump without v3 fields left at default. Data-class gate and pins (M1.4) go here for new commands only. |
| `bundle.py` | 77 | reuse | Canonical bundle (`final_message.md`, `artifacts/`, `sources.json`, `run.json`) + raw capture hash. v2 adds `ux.json`, `pins.json`, `raw/`. |
| `extract.py` | 183 | reuse | `normalized_view`: the judges' text view (html, docx, pptx, xlsx, pdf, ipynb). |
| `sources.py` | 77 | reuse | URL/DOI resolution (non-model HTTP; on the meter's allow-list). |
| `citation_support.py` | 220 | reuse | Judge lists ≤ 40 claim/URL pairs; each URL fetched once, cached by hash; 401/403/429/999 or a bot wall = blocked; 404/410/DNS = missing → Wayback check; pages < 5,000 chars re-rendered in Chromium; 6 threads. Its judge calls move under the meter. |
| `scoring.py` | 189 | keep (legacy) | DESIGN B.2 0–100 score. v2's five dimensions live in a new scoring package (M4); checklist arithmetic reused. |
| `catalog.py`, `splits.py`, `admission.py` | 229/84/69 | reuse | Catalog generation, seeded split, rubric lint and admission gates. The frontier suite uses `suites/*.yaml`; held-out is the custodian's. |
| `budget.py` | 20 | keep | `core_budget()` counts runs and agent-hours (no dollars). `cueval budget` keeps its output; dollar profiles, ledger and `cueval budget status` are new (M1.3). |
| `util.py` | 49 | reuse | UTC time, hashing, slug. |
| `cli.py` | 499 (branch point 489) | extend | 20 legacy subcommands unchanged; v2 adds `paths`, `contracts`, `targets`, `decover`, `suite`, `campaign`, `operator`, `loop`, `report`, `sheet`, `custodian`, `calibrate`. |
| `adapters/base.py` | 43 | reuse | `preflight`, `prepare`, `execute → RawResult`. |
| `adapters/decover_api.py` | 481 | **extend** (M2.2) | Local only (`is_local_origin`). Device code self-approved with `X-DECOVER-ID` (`:99-120`). 22 client features (no `device.compute@1`). Follows SSE, reconnects after 3 s; 402/429 on create → `budget_exhausted`; **no 503 handling**. Exports docx/pdf/pptx/xlsx. Local-folder and matter-through-app runs shell out to `plugins/computer/scripts/eval-run.ts` (local dev identity only → desktop is local-only until R-8). Cost = `checkpoint.modelAudit` tokens × `adapter_args.prices`; reasoning/cache tokens unpriced, web search unmetered. |
| `adapters/codex.py` | 120 | **harden** (M2.4) | Puts `--search` before `exec` (no longer valid for `exec`; use `-c web_search="live"`). Version and model unpinned; usage summed from events; no dollars; SIGTERM then SIGKILL after 15 s at the cap. Never run against the real CLI. |
| `adapters/operator.py` | 113 | extend (M2.7) | Pack = `OPERATOR_SHEET.md` + `capture.yaml` + `artifacts/`; `load_capture` needs task, system, tier, submit/end times, terminal state. |
| `adapters/api_reference.py` | 283 | extend (M1.3, M2.6) | Own `urllib` transport (moves under the meter). Claude `claude-opus-5-5` + web search/fetch; OpenRouter `sonar-deep-research`; OpenAI `gpt-5.6-sol` (stale). Private tasks → `unsupported_capability`. |
| `adapters/browser.py` | 465 | keep, locked | Perplexity selectors all `SET_ME`. Driving competitor apps stays locked unless `vendors/permissions.yaml` allows it. A Decover web-UI driver is added for UX runs (M9). |
| `adapters/mock.py` | 42 | reuse | Test adapter. |
| `judges/clients.py` | 106 | **replace transport** (M1.3) | `urllib` `_post`; anthropic, openai, openrouter, google, mock; the Google key is sent in the URL query (moves to a header). No Grok client yet (OpenRouter `x-ai/grok-4.7`, M4.3). |
| `judges/panel.py` | 166 | reuse | Same-family exclusion (`:27-31`); < 2 judges left → human. The `roles` lookup (`cli.py:163-167`) does **not** apply exclusion → fix for every role (M4.3). |
| `judges/pairwise.py` | 49 | reuse | Both orders per judge, majority across judges; an unparseable reply counts as a tie (`:34`) → becomes invalid/retry (M4.6). |
| `judges/agent_judge.py` | 180 | reuse | Calls `clients._post` directly (`:132`), bypassing `.complete` → goes through the meter. |
| `judges/prompts.py` | 121 | reuse as base | v2 prompts versioned separately. |
| `validators/artifacts.py` | 230 | extend (M4.1) | `soffice` conversion when installed (`/opt/homebrew/bin/soffice` is). |
| `validators/visual.py` | 205 | reuse | `pdftoppm` renders + vision review (a judge call → meter). |
| `analysis/stats.py` | 136 | **reuse** | `paired_hierarchical_bootstrap` is already stratified: persona weights fixed, tasks resampled within persona, repeats within task, the same picks for every system (paired). v2 passes families as the strata. Also `holm`, `weighted_kappa`, `icc_2_1`, `icc_bootstrap_ci`, `spearman`. |
| `analysis/agreement.py` | 19 | reuse | `calibrate()` for judge–human agreement. |
| `analysis/aggregate.py`, `compare.py`, `scoreboard.py`, `sourcing.py`, `report.py` | | keep (legacy) | `scoreboard` output must stay byte-identical. `sourcing._ask` is a judge call → meter. The Frontier Report and Ravi's sheet are new (M5.4). |

## Model and vendor call sites (all stdlib `urllib`; no SDKs, `httpx` or `requests`)

| Call site | What | v2 |
|---|---|---|
| `judges/clients.py:18-26` `_post` via `JudgeClient.complete` | judges, pairwise, citation support, visual, sourcing | meter |
| `judges/agent_judge.py:132` | agent judge, direct `_post` | meter |
| `adapters/api_reference.py:42-52` `_post` | API references | meter |
| `adapters/codex.py:34,69` | `codex` subprocess | allowed there only; usage via `meter.record_external` |
| `adapters/decover_api.py:83-150` | Decover API (cost inside the product) | non-model HTTP allow-list; `record_external` |
| `sources.py:44`, `citation_support.py:108,142,54-72` | page fetch, Wayback, Playwright render | non-model HTTP allow-list |

## Tasks and systems

- `tasks/catalog/`: 74 tasks + 74 rubrics (66 core, 8 PI), all `draft`/`unassigned`/`auto_drafted`; modes web 50, files 12, web+files 12, every `files` list empty; C3 and Sa3 are F tasks with mode `web`. **22 tasks carry placeholders**: C2, C5, C6, E2, E3, E5, E6, F1, F2, F4, F6, Fo5, H5, H6, M5, PI1, PI5, PI6, S5, Sa6, Sc4, Sc6. Rubric stubs: R/A 1 item, F 2, M 6, T 4, C 3.
- `tasks/decover/`: 34 dev `DC-*` tasks + rubrics; `HELD_OUT.sha256` seals 17 held-out tasks + rubrics held by the legacy custodian. No data-class field anywhere; `DC-PIN-*` uses the Pinnacle matter (possibly client material) and stays out of anything shared.
- Stored runs: 287 with `run.json`, all `DC-*` (none on catalog tasks); 55 on legacy held-out ids. Public-web DC dev tasks run by all four main systems: DC-1798, DC-ADASPLIT, DC-CAPRIV2026, DC-CCPAREPEAL, DC-DECK-AIACT, DC-EDISC, DC-FOMC, DC-GDPR, DC-LEGALAI, DC-NONCOMPETE-Q, DC-NONCOMPETE5, DC-PDF-MEMO, DC-RBRKFIN, DC-REAR, DC-RUBRIK, DC-SECCLIMATE, DC-SMITH, DC-WHIPLASH (M1.5 draws its fixtures from these, minus DC-GDPR/DC-REAR whose references point at private files).
- `systems/`: claude-cowork (operator), claude-opus-api, codex, decover-computer (operator), decover-computer-local[-cheap|-medium|-high], gpt-api, mock, perplexity-api, perplexity-computer (browser, `SET_ME`).
- Judges: `judges.yaml` (Claude Opus 5.5, GPT-5.6-sol, Gemini 3.1 Pro preview), `judges-head-to-head.yaml` (OpenAI + Google), `judges.mock.yaml`.
