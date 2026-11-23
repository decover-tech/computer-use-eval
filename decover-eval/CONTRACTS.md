# Contracts — schemas and interfaces

Turn these into code in M1.2 (`harness/models.py`, strict Pydantic). *Changed 2026-11-23 (M1.2): extensions of legacy records (task, rubric, system, run, and their sub-records incl. `Pins`, `Cost`) are in `harness/models.py`; new standalone records (score v3, UX, gaps, suite, campaign, budgets, ledger, targets) are in `harness/contracts.py` and are imported from there (no re-export from `models.py`, which would create an import cycle).* Field names below are the contract; types are indicative. If implementation shows a contract is wrong, fix this file and the code together and log it in `STATUS.md → Plan changes`.

## 1. Compatibility rules

1. **Additive only.** Existing models (`Task`, `Rubric`, `SystemManifest`, `RunRecord`, `ScoreRecord`, …) gain optional fields; existing `Literal` sets gain values but lose none. Every existing task, system, run and score file must still load.
2. Legacy commands behave identically; the V1 scoreboard output stays byte-identical.
3. New records carry `schema_version` (start at 3). Readers accept 1–3.
4. Every record that a model produced carries the model id, prompt version and parameters (`scorer_key`).
5. *Added 2026-11-23:* all legacy models are `extra="forbid"` and `task_hash`/`system_hash` hash the full `model_dump()`. New fields are added to the models themselves; hashes are computed on a dump without new fields left at their defaults, so legacy hashes stay identical; v3 records are written only under `~/.cueval/data/` (`CUEVAL_HOME`), never into the legacy `runs/ scores/ judgments/`.

## 2. Task (extends `Task`)

| Field | Type | Notes |
|---|---|---|
| `use_case` | `legal \| marketing \| sales \| coding \| general` | the suite family; existing `family` keeps its meaning (source bundle for splits) |
| `focus` | bool | true for the four focus families |
| `launch` | bool | true for the 26 new launch tasks (extra repeats in `standard`; never dropped by budget scaling) |
| `suite` | str | e.g. `frontier-v1` |
| `status` | adds `pinned`, `rubric_drafted`, `expert_verified`, `signed_off`, `active`, `retired` | existing `draft`, `admitted` stay valid |
| `data_class` | `public \| synthetic` | suite tasks only; `decover_only`/`client` never in the suite. *Changed 2026-11-23: the type also allows `decover_only` (so legacy-style Decover-only tasks can be labelled); `client` has no value at all; `cueval contracts check` rejects anything but `public`/`synthetic` in `tasks/suite-v1/`* |
| `data_sources.mode` | adds `matter`, `local_folder`, `connector` | |
| `inputs_kind` | list of `web`, `files`, `matter`, `local_folder`, `connector` | tags |
| `deliverable` | list of `text`, `docx`, `pptx`, `xlsx`, `html`, `site`, `app`, `notebook` | tags; `required_artifacts` stays the checkable list |
| `source_mode` | `frozen \| live` | live tasks get 48-hour blocks and gold refresh. *Changed 2026-11-23: a live task's `as_of` is the block start date, rendered into the prompt at run time and stored in the run; each gold refresh is a new rubric version. Frozen tasks keep a fixed `as_of`* |
| `data_class` on legacy tasks | absent | *Added 2026-11-23:* legacy tasks have no data class; new campaign commands refuse a task without one for non-Decover systems; legacy `cueval run` keeps its current behaviour |
| `packet` | `{files: [InputFile], max_bytes: int}` | core packet for every system (matter tasks) |
| `matter_scale` | `{bundle: str, matter_ref: str}` or null | full corpus variant (Decover matter; others `unsupported_capability`) |
| `connector` | `{kind: gdrive \| gmail \| gcal \| slack, sandbox_ref: str, action: bool}` or null | |
| `open_set` | `{n_requested: int, window_days: int, fit_criteria: [str]}` or null | |
| `ux_script` | list of `{turn: int, at_s: int, text: str}` or null | UX scenarios only |
| `caps_min` | `{R/M/F/A: 30, T: 10, C: 5}` via existing `run.caps_min` | same for every system |

Held-out tasks use the same schema with opaque ids `H-<8 hex>` and live only under `~/.cueval/custodian/frontier-v1/`.

## 3. Rubric (extends `Rubric`)

| Field | Type | Notes |
|---|---|---|
| `answer_key` | list of `{claim, locator, passage, tolerance?, as_of?}` | evidence for every material fact |
| `checklist` | existing `ChecklistItem` | ≥ 30% weight on `MUST_FLAG`+`SOURCE`; ≥ 1 critical |
| `seed_list` | list of `{unit, evidence}` | open-set tasks |
| `hidden_tests` | list of `{kind: html_cases \| ui_script \| notebook_values \| xlsx_values, path}` (*Changed 2026-11-23 at CP1: a list, as in `harness/models.py`, since one task may carry several kinds*) | apps, calculators, models |
| `planted` | list of `{what, where}` | synthetic bundles: facts deliberately planted |
| `expert_time_min`, `signoff`, `second_reviewer` | existing | |
| `status` | `draft \| verified \| signed_off` | |

## 4. System (extends `SystemManifest`)

| Field | Type | Notes |
|---|---|---|
| `label` | `Decover \| App (operator) \| App (CLI) \| App (MCP + operator) \| App (agent, permitted) \| API` | enforced in every report. *Changed 2026-11-23: adds `App (MCP)` for a vendor's official MCP route (Perplexity, if approved at CP1)* |
| `target` | `local \| stage \| prod \| vendor` | |
| `surface_kind` | `computer_web \| computer_desktop \| chat \| chat_deep \| app \| cli \| mcp \| api` | |
| `data_classes_allowed` | list | non-Decover: `[public, synthetic]` only |
| `settings_expected` | dict | e.g. effort, plan, mode; preflight compares with observed |
| `profiles` | list of `lean \| standard` | which profiles include the system |

## 5. Run (extends `RunRecord`) and bundle

New fields: `campaign_id`, `block_id`, `target`, `profile`, `pins` (§5.1), `settings_observed` (dict), `cost` (§5.2), `ux_ref` (path to `ux.json`), `trace_ref` (path to the raw event log used by the gap analyst).

**5.1 Pins:** `{origin, backend_commit|unknown, skills_catalog_version, index_type|unknown, effort, skill_used, client_features, model_routing, adapter_version, app_version, cli_version, plan}` (fields not applicable are null). *Changed 2026-11-23 (M1.2): adds `computer_skills_catalogue` (Computer's own catalogue, from bootstrap), `effort_observed`, `routing_as_expected`; `model_routing` is the list of models that actually ran. Changed 2026-11-23 at CP1: on `local`, `backend_commit` is the local backend checkout's `HEAD` short hash (read-only `git`), with `-dirty` when it has uncommitted changes: the slot hot-reloads that checkout, so this is the code that served the run only when nothing changed during it; remote targets stay `unknown` until R-3.*

**5.2 Cost:** `{usd: float|null, basis: measured | estimated | credits | unknown, source: str, tokens: {in, out, cached}}`. *Changed 2026-11-23 (M1.2): `tokens` = `{input, output, cached, reasoning}` (`in` is a Python keyword; Codex and Computer report reasoning tokens) plus `credits` for `basis: credits`; `measured`/`estimated` require `usd`.*

**Bundle** (unchanged layout + additions): `final_message.md`, `artifacts/`, `sources.json`, `run.json`, **`ux.json`**, **`pins.json`**, `raw/` (never shown to judges).

## 6. Score v3 (extends `ScoreRecord`)

*Changed 2026-11-23 (M1.2): a separate record `ScoreV3` (`schema_version: 3`) sharing `ScoreRecord`'s identity fields (`run_id`, `task_id`, `system_id`, `rubric_version`, `usable`, `needs_human`). The legacy record requires the DESIGN B.2 0–100 fields, which have no meaning for the five dimensions; legacy `ScoreRecord` is unchanged. `needs_human` reasons are `needs_human_reasons: [str]`. Validation: `overall10` ≤ min(mean of the five ×2.5, every applied cap); a run with a critical error is never usable.*

| Field | Type | Notes |
|---|---|---|
| `deterministic` | dict of check → `{passed, detail}` | §2 of SCORING |
| `checklist` | list of `{item_id, score, critical, evidence_quote, quote_verified, judge_ids}` | |
| `checklist_coverage` | float 0–1 | |
| `citations` | `{audited, supporting, partial, contradicting, unreadable, fabricated, primary_share, precision, coverage}` | |
| `openset` | `{claimed, verified, precision, seed_recall, coverage}` or null | |
| `dimensions` | `{bridge_accuracy, verdicts_reasoning, sourcing_locators, verification_cutoff, presentation}` each 0–4 (panel result) | display ×2.5 |
| `overall10` | float | mean of the five ×2.5, after caps |
| `caps_applied` | list of `{rule, cap}` | |
| `critical_errors` | list of `{kind, evidence}` | |
| `usable` | bool | SCORING §5 |
| `trap_score`, `control_score` | float or null | DESIGN B.6 |
| `judges` | list of `{judge_id, family, model, prompt_version}` | after family exclusion |
| `needs_human` | bool + reasons | |
| `scorer_key` | str | hash of all scoring versions; cache key with the bundle hash |

## 7. UX

**`ux.json` (telemetry):** `{t_first_progress_s, t_first_content_s, t_deliverable_s, turns, clarifications, interventions, errors, retries, source: api | ui_driver | operator, precision_s}`.

**UX rating:** `{run_id or scenario_run_id, rater: human:<id> | judge:<id>, dims: {speed, visibility, control, artifact_experience, conversation, design}: 0–4, evidence: [screenshot or timestamp], notes}`; `capabilities: {<capability_id>: yes | no | n/a, evidence}`.

## 8. Gaps

**`Gap`:** `{gap_id, campaign_id, task_id, decover_system_id, trigger: {overall_delta, dims_delta, usable_flip, ux_delta}, best_competitor_id, type: skill | harness | connector | ux | eval_defect | none, subtype, evidence: [{kind: event | quote | metric, ref, verified: bool}], competitor_behaviour, suggestion: [str ≤ 200 chars] (1–3), confidence: 0–1, target_tasks: [task_id], analyst: {model, prompt_version}, second_opinion: {type, agrees: bool} | null}`. Dev tasks only.

**`GapCard`:** `{card_id, gap_ids, type, subtype, title, impact, mean_confidence, suggestion, target_tasks, guard_set: [task_id], status: open | accepted | rejected | fix_landed | verified | not_verified | reopened, triage: {by, date, note}, ticket_draft_path, verification: {baseline_ref, candidate_ref, repeats, delta, noise_sd, failure_gone_share, guard_regressions, verdict} | null}`.

## 9. Campaign, suite, blocks

**Suite (`suites/*.yaml`):** `{id, version, tasks: [task_id | selector], systems: [system_id], repeats: {decover_launch, decover_other, competitors}, primary_comparisons: [[decover_system, competitor_system]], heldout: {count, rotation}}`.

**Campaign:** `{campaign_id, suite, profile, target, month, created_utc, blocks: [{block_id, task_ids, window_start_utc, window_end_utc}], estimate_usd, cap_usd, status}`; stored under `~/.cueval/data/campaigns/<id>/`.

## 10. Budget and ledger

**`config/budgets.yaml`:** `profiles: {lean: {phase1, phase2, month, day, per_run: {decover_computer, decover_chat, codex, api_reference}, judging_per_output}, standard: {…}}`, *added 2026-11-23:* `key_week: {<provider key name>: usd}` (weekly cap per shared API key), `default_profile: lean`, `scale_down_order: [api_references, second_repeats, rotate_catalog]`, `never_drop: [calibration, verification, heldout_min_15, launch_tasks]`.

**Ledger entry (JSONL, append-only, file-locked):** `{utc, entry_id, campaign_id|null, phase, profile, purpose: system_run | judge | analyst | memory_screen | calibration | test, system_id|null, provider, model, tokens_in, tokens_out, tokens_cached, usd, basis, request_hash}`.

## 11. Targets (`config/targets.yaml`)

`{local: {origin: http://localhost:9080, auth: dev_identity}, stage: {origin: <owner>, auth: device_login, org: <id>, matters: {<bundle>: <matter_id>}}, prod: {…, enabled: false}}`. Tokens live in `~/.cueval/auth/<target>.json` (mode 600), never in config or git. *Changed 2026-11-23:* stage origin `https://staging.decover.ai`; `matters` must include `web` (an empty matter: every chat call needs `matterId`); refresh tokens rotate on every use, so one refresher per target writes the token file under a lock in `~/.cueval/locks/`.

## 12. Interfaces

- **Adapter** (existing `harness/adapters/base.py`): `preflight(system) -> list[str]`, `prepare(system, interactive)`, `execute(task, system, workdir, cap_s, raw_dir, prompt) -> RawResult`. New adapters implement the same protocol; registry name in the system YAML.
- **Meter:** `meter.call(provider, model, request, *, purpose, campaign_id, system_id) -> response` (the only way to call a model); `meter.record_external(cost, *, purpose, system_id, campaign_id)`; `meter.estimate(plan) -> usd`. The guard raises `BudgetExceeded` before a call that would cross a cap.
- **Judge client:** `judge(prompt_id, inputs, *, judge_id) -> JudgeResult` through the meter; results cached by `(scorer_key, bundle_hash, item)`.
- **Scorers:** pure functions of `(bundle, task, rubric, judge results)`; no network except citation re-fetch (cached, snapshotted).
- **Report:** `build_report(campaign_id) -> path.html`; `export_sheet(campaign_id) -> path.xlsx, path.csv`; held-out content is refused by both unless the caller is the custodian export.

## 13. Files and git

Never committed: `runs/`, `judgments/`, `scores/`, `reports/v2/`, `operator/`, anything under `~/.cueval/`, keys, sign-in tokens, held-out tasks or outputs, browser sessions, competitor outputs beyond small test fixtures made from **public** dev runs. `.gitignore` enforces this; `cueval contracts check` fails if such files are staged.
