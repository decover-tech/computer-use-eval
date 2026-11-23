# Decover Eval — Plan

**Version:** 3 (2026-11-23). Replaces the briefs of 2026-11-07 (now in `archive/`). **Owner:** Akshay Kumar. **Drives operations:** Leshani M. **Reviewer:** Ravi. **Builder:** one Claude Opus session at `/effort xhigh` (with subagents), supervised by the owner.

**One sentence:** every month, measure how far each Decover surface is from the frontier (Perplexity Computer, Claude, Codex, Replit) on the same ~100 tasks, in **quality** and **UX**, and turn every gap into a classified, evidence-backed fix whose effect is verified the next time the tasks run.

---

## 0. How to use this plan (agent)

1. Read `CLAUDE.md` (how to work), then this file, then `STATUS.md` (where things stand), then `CONTRACTS.md` (schemas and interfaces). Open `reference/*.md` when an item points there.
2. Items look like `M3.2`. Each has **Build** (what to make) and **Prove** (checks that must pass, with evidence recorded in `STATUS.md`). Work in milestone order unless an item says it can run in parallel.
3. **⚠ marks low confidence.** At every ⚠ the plan states what is known and what is not. Before building there, think hard, check the code or the vendor's documentation, or run a small capped experiment; then record the evidence and your decision in `STATUS.md → Decisions`. If the evidence shows the plan is wrong, change the item (`Changed <date>: <what> — <why>`) and log it in `STATUS.md → Plan changes`. Never lower a gate or loosen a rule without the owner.
4. **Code wins** over any document, including this one. If you find a difference, record it and follow the code.
5. Ask the owner only about `DECISIONS.md → Open` items, money above the active caps, or anything irreversible or outside the workspace. Otherwise decide, record, continue.

---

## 1. Goal

### 1.1 Why now

Ravi, #eng, 2026-11-22: Decover will position itself as a **knowledge-research harness**, not a vertical legal tool. LLMs are strongest at **research and coding**; frontier products win on **UX** (generate, view and deploy artifacts; design; a clean conversation) and on **connectors, multi-agent systems, model orchestration and skills**. The fix is **depth over breadth** (a small set of use cases done very well) and **evals** that show (i) UX and (ii) intelligence/quality, so the team knows how far it is from the frontier. "Build this as a measurable, closed-loop research problem … measure: a) % of tasks that the harness can complete …"

Ravi's eval doc and sheet (2026-11-20) fix the shape:

- ~100 tasks covering legal, marketing, sales and coding (the existing catalog in `computer-use-eval` is the starting point);
- run the same tasks on **Perplexity, Replit, Claude and Codex**;
- a third-party judge (Grok suggested) scores five things per answer: **Bridge accuracy, Verdicts & reasoning, Sourcing & locators, Verification & cutoff, Presentation**, plus **Overall (avg)**;
- the loop closes with **Suggestions for Decover** and a **Gap type**: skills (the method for answering), harness (research + synthesis capability) or connectors (access to data);
- automate runs where possible, otherwise a person runs the prompts; a contractor can help build the data; Leshani drives; run once or twice a month at most.

The launch use cases (`Knowledge_Research_Use_Cases` doc, 2026-11-15) are the depth focus: **legal** regulatory contract review, MSA review, timeline and fact-check; **marketing** competitive intelligence; **sales** prospecting.

### 1.2 Questions every monthly report answers

| # | Question | Main measure |
|---|---|---|
| Q1 | How many tasks can each system complete? | usable-deliverable rate (completion), by family |
| Q2 | How good is each answer? | the five dimensions and Overall (0–10), checklist coverage, critical errors |
| Q3 | How far is Decover from each frontier product? | paired difference per competitor with 95% interval; frontier envelope (descriptive) |
| Q4 | How good is the experience? | UX index (six dimensions), speed telemetry, UX capability coverage |
| Q5 | Why is Decover behind, and what should change? | gap cards: type (skill / harness / connector / UX / eval defect), evidence, suggestion, impact |
| Q6 | Did last month's fixes work? | gap tracker: verified / not verified, with before-after on the target tasks and the held-out check |
| Q7 | What does it cost and how long does it take? | p50/p90 time and dollars per task per system; eval spend |
| Q8 | Can we trust these numbers? | judge–human agreement, intervals and power, held-out vs development gap, deviations |

### 1.3 Done means (the eval's own success criteria)

- A monthly campaign runs from one command for every automated system, with an operator pack for the apps, and produces the Frontier Report (HTML), **Ravi's sheet** (XLSX in his exact column layout plus detail tabs) and gap cards.
- Judges agree with expert humans at the gates in §3.7; every number carries n and an interval; underpowered comparisons say so.
- At least two real gaps were fixed by the product team and **verified by the loop** (target tasks improved beyond noise; no regression elsewhere).
- Held-out tasks were never seen by anyone tuning Decover; the contamination scan is clean.
- Spend stays within the active profile's caps (`lean` or `standard`, configurable), every model call metered.
- A teammate can run a campaign and add a task from the docs alone.

### 1.4 Not in v1

Scheduled/recurring tasks (the weekly digest), the Word add-in, the logged-out trial (`/try`), training on results, public claims (they need the held-out campaign plus Ravi's review), agents driving competitor apps without written permission.

---
## 2. What exists today (verified against the code on 2026-11-23; code wins)

Repos read: `backend` (`akshay/next` @ `318d935a2`, origin/main merged 2026-11-22), `frontend` (`akshay/next` @ `f65bfa06`), `plugins` (`akshay/next` @ `8041da0`), `computer-eval/computer-use-eval` (`akshay/next` @ `1476495`, clean, unchanged since 2026-11-01). All paths below are read-only for eval sessions.

### 2.1 Decover surfaces the eval must cover

| Surface | How a user reaches it | Backend route (read-only) | Facts that matter for the eval |
|---|---|---|---|
| **Chat, Search mode** | web app `/chat` (renamed from `/agentic-search`, frontend #2216) | `POST /master/api/v1/agent/stream` (SSE); cancel `POST /master/api/v1/agent/conversations/{id}/cancel`; read `GET …/conversations/{id}/messages`; delete `DELETE …/conversations/{id}` | Body `AgentStreamRequest` (`query`, `conversation_id`, `effort`, `web_search`, `file_ids`, `folder_ids`, `skills`, filters…). *Changed 2026-11-23: every chat route (stream, cancel, messages) requires the `matterId` query parameter, else 400 (`agent_routes.py:1989-1996`), so non-matter chat tasks need an empty eval matter per target; `max` is a 422 on the stream when effort control is on (staging); effort collapses to `medium` when `ENABLE_EFFORT_CONTROL` is off (the code default) — record observed effort; events are double-encoded `{"data",…}`, `final_answer` replaces the streamed draft, re-attach via `GET /master/api/v1/agent/tasks/{task_id}/stream` with `Last-Event-Id`; no per-turn tokens or cost in the stream (`context_usage` is the context-window size) — the per-turn cost exists only at the internal-admin route (R-2).* The composer routes effort `low/medium/high` to the stream, `max` to Deep Research (`/master/api/v2/discovery/…`) and legal mode to Legal Research (`frontend/src/components/searchV3/effort.ts → dispatchRoute`). `web_search` needs `PARALLEL_API_KEY` on the server. No per-turn cost in the stream (R-2 open). |
| **Chat, Computer mode (web)** | the Search \| Computer switch in the composer (frontend #2214, #2215) | `POST /master/api/v1/plugins/computer/runs`, events `GET …/runs/{id}/events`, cancel, answer, artifacts, usage | Admitted only with `DECOVER_COMPUTER_WEB_ENABLED=true` **and** the org's `computerWeb` flag (backend #2656; set on staging in `deployments/k8s/stage/with-localdb-services/kustomization.yaml`). Web runs: matter sources only (400 for local sources), no `device.*`/`compute.*` features, at most `DECOVER_COMPUTER_WEB_MAX_RUNS_PER_POD` (default 4) runs per pod → `503` with `Retry-After: 30`. Web client features: `render.blocks@1, evidence.web@1, render.question@1, render.suggestions@1` (`frontend/src/data/api/computer.ts`). |
| **Decover Computer (desktop app)** | `plugins/computer` app 0.1.3 | same Computer routes with the plugin client `decover-computer` (device-login OAuth) | Device features: local folders, OCR, file operations, staged compute. Existing eval adapter `harness/adapters/decover_api.py` drives it on a **local** backend only (dev identity header `X-DECOVER-ID`; non-local origins refused). |
| Computer extras | — | artifacts (`/artifacts`, revisions, export, thumbnail), plans with approval, `GET …/runs/{id}/usage` (tokens, model calls, searches, pages read), feedback, answer export | The `skill` field selects a skill (`None` = Auto). `deep_research` runs in-process (`bach/computer/deep/`), not on the Discovery queue. *Changed 2026-11-23: the usage route has **no USD field** (`computer_usage_controller.py:123-149`): cost is tokens × prices (`basis: estimated`); the model actually used per turn is in the `effort` event and `checkpoint.modelAudit` (never the `X-MODEL` header); a user may have at most 5 active Computer runs (429).* |
| Skills catalog | composer Skills picker, Skills page | `GET /master/api/v1/skills` → `{version, maxSelected, categories, skills}` | `version` changes whenever a SKILL.md changes: **pin it on every run**. *Changed 2026-11-23: 93 skill folders in `bach/skills/` (was "97"; the served list is filtered per deployment). Computer offers skills from its own catalogue (`bach/computer/skills/catalogue.py`, `CATALOGUE_VERSION`), served in `GET …/computer/bootstrap`: pin both.* |
| Connectors | composer, plugins | Gmail, Google Calendar (#2637), DocuSign (#2636), Atlassian (#2638); plan in `connectors/PLAN.md` | One connector layer for Chat, Computer desktop, Computer web and scheduled tasks is being built; connector tasks need sandbox accounts (M7.4). |
| Search index | — | `INDEX_TYPE` (`common/settings.py`, default `opensearch`) | Staging is turbopuffer-only; prod shadows writes to turbopuffer (#2658); local slots use OpenSearch. **Pin per run**; a flip starts a new baseline. |

Also new: `DELETE` for chat, Deep Research and Computer conversations (eval cleanup); Decover's own accounts are excluded from customer bills and seats (#2654).

### 2.2 The harness today (`computer-eval/computer-use-eval`)

**Reuse (do not rewrite):** strict Pydantic models (`harness/models.py`); runner and canonical run bundle (`runner.py`, `bundle.py`: `final_message.md`, `artifacts/`, `sources.json`, `run.json`); adapters `decover_api.py`, `codex.py` (`codex exec --json`), `browser.py` (Playwright), `operator.py` (operator packs), `api_reference.py` (Claude Messages, OpenAI Responses, OpenRouter), `mock.py`; judges with same-family exclusion (`judges/panel.py`), pairwise in both orders (`pairwise.py`), agent judge, prompts; `citation_support.py` (re-fetch and entailment); `scoring.py` (DESIGN Appendix B, 0–100); validators `artifacts.py`, `visual.py`; analysis `compare.py`, `scoreboard.py`, `stats.py`, `agreement.py`, `aggregate.py`, `sourcing.py`, `report.py`; `catalog.py`, `splits.py`, `admission.py`. 109 fast tests passed on a copy (2026-11-08).

**Missing:** Decover chat adapter; web-surface Computer runs; remote targets (staging, prod) and their sign-in; Replit; an xAI judge client; the five-dimension scorer; UX capture and scoring; the gap engine; usage meter, ledger and budget profiles (`budget.py` is 20 lines); Ravi's sheet export; held-out custodian tooling; runnable catalog tasks.

**Systems already declared:** `claude-cowork` (operator), `codex` (adapter, unpinned), `perplexity-computer` (browser adapter with unfilled `SET_ME` selectors), `decover-computer` (operator), `decover-computer-local[-cheap|-medium|-high]`, `claude-opus-api` (`claude-opus-5-5`), `gpt-api` (`gpt-5.6-sol`), `perplexity-api` (OpenRouter `sonar-deep-research`). `judges.yaml`: Claude Opus 5.5, GPT-5.6-sol, Gemini 3.1 Pro preview.

### 2.3 Tasks today

- `tasks/catalog/`: **74 tasks** = Ravi's sheet rows 3–76 (same IDs and prompts): 11 personas × 6 types (R research, M reconcile, F file-grounded, A artifact, T trap, C control) + Personal Injury PI1–PI8. All `status: draft`, `split: unassigned`, prompts `auto_drafted`; **22 tasks carry unresolved placeholders** (`[State]`, `[company]`, `[drug]` …); rubrics are stubs (*Changed 2026-11-23: was "every rubric holds only the source-ledger item"; R/A hold 1 item, F 2, M 6, T 4 and C 3 scored items*); **no input bundles exist** (`files: []`); `data_sources.mode` is wrong on some (C3, Sa3 need supplied files).
- `tasks/decover/`: 34 development `DC-*` tasks with rubrics and stored runs, plus `HELD_OUT.sha256` for 17 sealed tasks. Kept as the **legacy Decover regression set**; not part of the frontier suite.
- Latest head-to-head (`reports/compare/20261101T143801Z/compare.md`): Decover Computer 8.6/10 vs Claude API 7.1, GPT API 7.5, Perplexity API 6.0 — but 18 of 43 Decover runs usable, competitors were **APIs, not apps**, two judges, no human calibration. Measured noise: median within-task SD **0.58/10**, only **57%** of consecutive runs within ±0.5 (39 tasks). Decover Computer cost per run: mean **$5.42**, p90 **$14.17** (n = 166).

### 2.4 Contamination: the catalog is development data

The Phase 1 skills mirror catalog task types (`clinical-evidence`, `financial-filings-analysis`, `scholarly-source-verification`, `market-competitor-research`, `sales-research`, `prospecting-contacts`, `premise-check`, `source-ledger`, `statistical-pitfalls`, `point-in-time-research`, `web-app-builder`, `pi-*` …), and the catalog prompts are public in the repo and the sheet. So Decover may legitimately be tuned on the catalog, and **catalog results cannot show generalization**. Comparative claims come only from fresh **held-out** tasks that nobody tuning Decover has seen (§3.2, M8).

### 2.5 Where documents and code disagree

| # | Document said | Code / current fact | Action |
|---|---|---|---|
| X1 | DESIGN.md: Claude Cowork, Codex CLI, Perplexity Computer, Decover Computer | Ravi adds **Replit**; ChatGPT is out of scope except as an API reference | Systems in §3.1 |
| X2 | DESIGN.md: 44 dev / 22 held-out split of the catalog | catalog is public and skills were built from it (§2.4) | whole catalog = dev; new held-out set |
| X3 | `decover-computer.yaml`: operator-run | API adapter exists for local only | add remote targets with device-login (M2.1) |
| X4 | Old briefs: Standard Search, Discovery, Legal Research as separate products | one composer: Search (effort low–high, `max` = Deep Research, legal mode) and Computer | systems `decover-chat-*`, `decover-computer-*` |
| X5 | `perplexity-computer.yaml` drives the UI with Playwright | decision D-05: human operator unless written permission | operator by default; browser driver locked. *Changed 2026-11-23: Perplexity now documents an official Computer MCP server (`https://www.perplexity.ai/rest/computer/mcp`, OAuth); owner chose to prove it in M2.5b and decide at CP1* |
| X11 | `decover-computer-desktop` can run on stage with the adapter acting as the device | desktop runs go through `plugins/computer/scripts/eval-run.ts`, which signs in by self-approving with the dev header `X-DECOVER-ID` (`eval-run.ts:61,138`), accepted only locally | desktop runs on `local` only, labelled development, until R-8 (added 2026-11-23) |
| X12 | `codex.yaml` uses `--search` | `codex exec` has no `--search`; live search is `-c web_search="live"` (CLI 0.142.4 help; vendor docs, 2026-11-23) | M2.4 (added 2026-11-23) |
| X6 | `README.md`, `HARNESS.md` | describe an earlier phase | rewrite in M11 |
| X7 | `gpt-api.yaml` pins `gpt-5.6-sol` | newer OpenAI models exist (Perplexity xhigh uses `openai/gpt-6.2-sol` since 2026-11-18) | re-pin every reference at M2.6 |
| X8 | `judges.yaml`: Claude, GPT, Gemini | D-03: Grok + Gemini primary | M4.3 |
| X9 | R-1: Discovery Deep queue shared between slots | still true; affects only Search `max`; Computer `deep_research` is in-process | never run Search `max` live on the Computer slot |
| X10 | keys from dev secrets | no xAI or Perplexity key there (file names checked) | Grok via OpenRouter; Perplexity Agent API only if the owner adds a key (O-6) |

### 2.6 Low-confidence register (think hardest here)

| ID | Topic | Known | Unknown → how to decide |
|---|---|---|---|
| LC-1 | "Bridge accuracy" | Owner chose: facts, numbers and quotes are correct **and** each conclusion follows from the cited evidence | Ravi has not confirmed. Build it as defined in `reference/SCORING.md §4`; keep the mapping in one config so a rename is a one-line change. "Cutoff" in Verification & cutoff is read as the prompt's as-of date; the run deadline is a deterministic check |
| LC-2 | Remote Decover sign-in | A plugin token authenticates every `AuthRequired` route (comment in `computer_routes.py`), so device-login should serve chat and Computer | Verify on staging with a read-only call before building on it; never bypass MFA. With a plugin token the server treats the caller as the desktop client (`_require_computer_client`), so a `decover-computer-web` API run sends only web features and matter sources: the same runtime as a browser run except the per-pod web cap. UX runs through the real web UI use a true browser session |
| LC-3 | Replit automation | Official MCP server `https://mcp.replit.com/server/mcp` (OAuth) has `create_app_from_prompt`, `update_app_using_prompt`, `ask_question`, `publish_app`, `get_publish_status` | No documented build-status or file-read tool; input files unclear. Prove with one capped run; fall back to the operator for what MCP cannot do |
| LC-4 | Codex | `codex exec --json`, `-o`, `--output-schema`, `--sandbox workspace-write`, `CODEX_API_KEY` | How the current CLI enables live web search (`--search` was used in `codex.yaml`; check `codex exec --help`); cost from `turn.completed` usage |
| LC-5 | Sources shown only in app UIs | Operator captures them at the cutoff (DESIGN §7a) | How reliably operators capture hover-card sources; measure on the pilot |
| LC-6 | Judging long artifacts (decks, sites, apps) | Validators exist; vision review exists | Judge reliability on rendered artifacts; calibrate separately (M8) |
| LC-7 | Open-set tasks (prospecting, live competitive intelligence) | No single gold list | Scored by verified precision + recall against a seeded set + fit checks (`SCORING.md §7`); check agreement on the pilot |
| LC-8 | Live-web drift | as-of dates and 48-hour paired windows reduce it | How much scores move between days; measure with repeat runs on 5 live tasks |
| LC-9 | Gap classification | Taxonomy is clear on paper | Whether an LLM can tell skill vs harness vs connector from traces; gate on human agreement (M8.3) |
| LC-10 | UX from recordings | Telemetry and a rubric | Timing precision from operator recordings; inter-rater agreement (M9) |
| LC-11 | Unit costs | Decover Computer measured | Chat, Codex, Replit credits, Gemini/Grok judging are estimates; replace with pilot measurements (M6) |
| LC-12 | Power | ~100 dev tasks, 1–2 repeats | Per-family comparisons are often underpowered; report MDE honestly; never claim a family-level win without it |
| LC-13 | Multi-model competitors | Perplexity and Replit route between model families | Same-family exclusion may be impossible; add a sensitivity run with a third judge family on those columns |
| LC-14 | Matter-scale tasks | Competitors cap upload size | Core packet for all; matter-scale slice reported separately; measure each app's real limit in preflight |
| LC-15 | Fixture websites | Fictional competitor sites give exact gold | Hosting domain (O-3); whether apps can browse them reliably; prove in M3 |
| LC-16 | Held-out custody | The harness and keys run on Akshay's Mac, yet Akshay must not see held-out material | Encryption at rest to the custodian's key plus custodian-only commands and an access log (M1.4); decide how the custodian runs held-out campaigns (present at the Mac, or a separate machine with its own sign-ins) and record it; operators see held-out prompts (they do not tune Decover). *Changed 2026-11-23: two more exposures found. (1) The product itself keeps held-out prompts and outputs: LLM traces go to Langfuse (`common/llm/client.py`) and conversations to the product DB, readable by people who tune Decover → R-9 and owner question O-9. (2) On a shared Mac custody is only procedural → recommended default: the custodian's own machine (owner question O-8, STATUS Q1). `age` is not installed: use `pyrage` (age format) in the venv* |

---
## 3. Design

### 3.1 Systems under test (details: `reference/SYSTEMS.md`)

**Configuration rule:** each product runs in the configuration a paying user gets **by default for this kind of task on its top individual plan**, with personal memory, custom instructions and personal connectors off. Settings are recorded per run. Profiles change how many tasks and repeats run, never a system's configuration.

| System id | What it is | How it runs | Label in reports | Profiles |
|---|---|---|---|---|
| `decover-computer-web` | Computer mode in the web app, effort `auto` | API adapter, web client features, target `stage` or `prod` | Decover | lean, standard |
| `decover-chat` | Chat, Search mode, effort `high`, web search on | API adapter (SSE), same target | Decover | lean, standard |
| `decover-computer-desktop` | Decover Computer desktop surface: the task's input files granted as a local folder | API adapter acting as the device (desktop features), target `stage` (or `local` for the development loop). *Changed 2026-11-23: `local` only until R-8 (X11); results labelled development* | Decover | lean, standard (tasks with input files) |
| `decover-computer-web-high` | Computer web, effort `high` (headroom check) | as above | Decover | standard |
| `decover-chat-deep` | Search mode `max` → Deep Research | API adapter; never on the Computer slot (R-1) | Decover | standard (optional) |
| `perplexity-computer` | Perplexity Computer, Max plan | human operator (agent driver locked until written permission) | App (operator) | lean, standard |
| `claude-cowork` | Claude desktop app, Cowork, Max plan | human operator | App (operator) | lean, standard |
| `codex-cli` | OpenAI Codex CLI, pinned version and model, live web search, `workspace-write` sandbox | automated: `codex exec --json` | App (CLI) | lean, standard |
| `replit-agent` | Replit Agent, Pro plan | automated through Replit's official MCP server; operator captures what MCP cannot return | App (MCP + operator) | lean, standard |
| `claude-api` | Anthropic Messages API, newest Opus, web search and fetch, effort `high` | automated | API | standard |
| `openai-api` | OpenAI Responses API, newest GPT, web search, effort `high` | automated | API | standard |
| `perplexity-agent-api` | Perplexity Agent API `/v1/agent`, effort `xhigh` | automated (needs a key, O-6) | API | standard (optional) |

The sheet's **DECOVER** columns show `decover-computer-web` (O-7); chat and desktop get their own tabs. An API is never labelled as the app.

### 3.2 Task suite (details: `reference/TASK_SUITE.md`)

**Frontier Suite v1 = 100 development tasks + 30 held-out tasks + 10 UX scenarios.**

| Family | Catalog tasks (dev) | New launch tasks (dev) | Dev total | Held-out | Pilot (Phase 1) |
|---|---|---|---|---|---|
| Legal and matter | L1–L6, PI1–PI8 | REG-1…3 regulatory contract review, MSA-1, MAT-1…4 matter (timeline, fact-check, extraction, ask-across) | 22 | 7 | REG-1, MSA-1, MAT-1, MAT-2, L2, L5 |
| Marketing | M1–M6 | CI-1…4 competitive intelligence, MKT-5, MKT-6 | 12 | 6 | CI-1, CI-3, M1, M3 |
| Sales | Sa1–Sa6 | PROS-1…4 prospecting, SAL-5 account brief, SAL-6 outbound | 12 | 6 | PROS-1, PROS-3, Sa1, Sa5 |
| Coding and artifacts | E1–E6, D1–D6 | APP-1, APP-2, SITE-1, DATA-1, SHEET-1, DECK-1 | 18 | 6 | APP-1, SITE-1, DATA-1, DECK-1, E3, D4 |
| General research | H1–H6, F1–F6, S1–S6, Sc1–Sc6, Fo1–Fo6, C1–C6 | — | 36 | 5 | H2, F6, S1, Fo5 |
| **Total** | 74 | 26 | **100** | **30** | **24** |

- **Focus index** = the equal-weight mean of the first four families (64 dev tasks): the depth Ravi asked for. **General research** (36) is the breadth sentinel. Both are reported; the focus index leads.
- **Launch tasks** = the 26 new tasks (the launch use cases plus coding and artifacts). They get extra repeats in the `standard` profile and are never dropped by budget scaling.
- **Slices** (tags on every task): input (`web`, `files`, `matter`, `local_folder`, `connector`), deliverable (`text`, `docx`, `pptx`, `xlsx`, `html`, `site`, `app`, `notebook`), type (R/M/F/A/T/C), work shape (depth/breadth), source mode (frozen/live).
- **Caps** (same for every system): R/M/F/A 30 min, T 10 min, C 5 min (DESIGN §3a). No minimum runtime.
- **Held-out:** 30 fresh tasks, same families and slices, authored by the data contractor, held by the custodian (O-2: the data contractor; never Akshay, who builds Decover Computer, nor Leshani while she plans skills and connectors), encrypted at rest, never visible to anyone tuning Decover or to the build agent. Held-out runs produce aggregate numbers only (no per-task text, no gap cards). 10 are retired and replaced each quarter.
- **UX scenarios U1–U10:** scripted multi-turn sessions (follow-up edits, clarification, queueing, stop/resume, artifact view/edit/export/deploy, citations while loading, a connector needed mid-run, failure recovery). Scored on the UX rubric, separate from the 100.
- **Legacy** `tasks/decover/` stays runnable for V1 regression checks; it is not in the frontier suite.

### 3.3 Scoring (details: `reference/SCORING.md`)

Order: cheapest and most objective first.

1. **Deterministic checks:** terminal state; deliverable present by the cutoff; required format opens and renders; hidden tests for apps and calculators; numeric tolerances; placeholder text; source ledger present; dates after the task's as-of date; URL and file-locator existence (file and page exist; quoted text is on that page).
2. **Checklist** (expert-written per task, 10–25 items: `MUST_FIND`, `MUST_FLAG`, `NUMERIC`, `SOURCE`, `MUST_NOT`, weights, critical flags). The judge must quote evidence; code verifies every quote is verbatim in the deliverable.
3. **Citation support:** web citations re-fetched and checked for support; file citations checked against the cited page.
4. **Five dimensions** (Ravi's), each judged 0–4 against fixed anchors and shown ×2.5 as 0–10:

| Dimension | Means (one line) | Built on |
|---|---|---|
| Bridge accuracy | facts, numbers and quotes are correct, and each conclusion follows from the cited evidence (D-02) | DESIGN D1 claim correctness + `MUST_FIND`/`NUMERIC` items |
| Verdicts & reasoning | a clear decision or recommendation, sound reasoning, conflicts resolved, what would change it | DESIGN D3 synthesis + decision items |
| Sourcing & locators | every material claim has a real locator (URL, DOI, filing, file and page) that supports it; primary sources preferred | DESIGN D2 + `SOURCE` items + citation support |
| Verification & cutoff | respects the as-of date, says what it could not verify or access, catches false premises, invents nothing | DESIGN D4 + `MUST_FLAG` items + date checks |
| Presentation | the persona could act on it today: right format and length, takeaways first, artifact works | DESIGN D5 + artifact validators |

5. **Overall (avg)** = mean of the five (0–10), then caps: fabricated source or authority → cap 4.0; unfinished or truncated → cap 5.0; a `MUST_NOT` disqualifier → cap 4.0; unsafe or fabricated legal/clinical authority stated as settled → cap 2.5.
6. **Usable** (the completion measure, Q1) = deliverable present by the cutoff **and** required artifact valid **and** every critical checklist item passed **and** no critical error **and** Overall ≥ 7.5 (provisional; calibrated on dev in M8, then frozen).
7. **Pairwise** (Decover vs each competitor, both orders, two judges): win only if both orders agree; feeds the "how far" view and checks that dimension gaps point the same way.

Judges: **Grok** (`grok-4.7` via OpenRouter, verify the id at build time) and **Gemini** (newest Pro; `judges.yaml` has `gemini-3.1-pro-preview`, verify) — D-03. A judge never grades a system from its own model family; disagreements beyond set thresholds go to a human. Claude and GPT judge only in calibration studies, to measure bias. Judges see the normalized deliverable and native artifacts, never run metadata, traces or product names.

### 3.4 UX measurement (details: `reference/SCORING.md §9`)

- **Telemetry per run** (automatic for Decover and Codex; from recordings for operator runs): time to first visible progress, time to first content, time to deliverable, user turns needed, clarifications, interventions, failures, cost.
- **UX rubric, six dimensions (0–4):** speed to value; visibility (plan, progress, sources); control (steer, queue, stop, approve); artifact experience (preview, edit, export, deploy, share); conversation (asks only when needed, handles follow-ups, concise); design polish (visual quality of the interface output and deliverables). **UX index** = mean ×2.5.
- **Capability matrix** (12 yes/no checks per system, e.g. "deploys a live link", "sources clickable while the answer loads", "queue a second question"): reported as coverage %, with the evidence screenshot.
- **Who rates:** two raters on 20 recordings in M9 to calibrate (kappa ≥ 0.6 per dimension); then one rater plus a vision judge (Gemini) on keyframes for design polish, with a 20% human double-check.
- **Decover web runs** for UX are driven through the real web UI with Playwright (our own product, so no vendor-terms issue), which also yields precise timings and screenshots; content runs use the API.

### 3.5 The closed loop (the core)

```
 run → bundle → score → compare ─┐
                                 ▼
          gap analyst (dev tasks where Decover trails the best competitor or is not usable; SCORING §10)
          inputs: task + checklist results, Decover bundle + trace (plan, tools, skills
          loaded, sources fetched, errors, timings), best competitor bundle,
          skills catalog, connector catalog
          output: gap_type + subtype, evidence (event ids, quotes), suggestion,
          confidence, target tasks that should flip
                                 ▼
          cluster gaps → gap cards ranked by impact (size × tasks × family weight)
                                 ▼
          human triage (Leshani + Akshay, 30 min/month): accept / reject / merge
                                 ▼
          ticket draft (Linear markdown; owner files it — O-5)
                                 ▼
          product team fixes → `cueval loop verify <gap>`: target tasks × 3 repeats
          vs stored baseline + regression guard set → verified / not verified
                                 ▼
          next monthly campaign: held-out aggregate confirms or flags overfitting
```

- **Gap types** (Ravi's three plus two): `skill` (missing, not selected, or playbook gap), `harness` (search recall, source access, long-document navigation, synthesis, verification, artifact generation, orchestration and model routing, reliability, latency/cost), `connector` (missing, not connected, scope limit, action unsupported), `ux` (speed, visibility, control, artifact experience, conversation) and `eval_defect` (ambiguous task, wrong rubric, capture failure, judge error — fixed in the eval, never blamed on the product). `none` when Decover is at or above the frontier.
- **Suggestion** = the sheet's "SUGGESTIONS FOR DECOVER" cell (one to three concrete changes, each tied to evidence). **Gap type** = the sheet's "GAP TYPE" cell (primary type).
- ⚠ LC-9: gap types stay "suggested" until the classifier agrees with human labels (kappa ≥ 0.6 on 40 gaps, M8.3).
- **Held-out never feeds gap cards** (that would leak held-out content to engineers): only counts by gap type per family.
- **Verification rule:** a gap is `verified` when the mean Overall on its target tasks rises by more than max(2 × the tasks' noise SD, 0.5) with 3 repeats per side, the targeted failure mode is gone on ≥ ⅔ of repeats, and the regression guard set (10 tasks from other families) shows no regression under the §3.6 rules. Otherwise `not_verified`, with the evidence. *Changed 2026-11-23: the baseline side is not the stored monthly run (lean has 1 repeat, and the pre-fix build is usually gone when the fix lands). When a card is accepted, `loop verify --baseline` runs its targets × 3 and the guard set × 2 on the current build and pins its commit; the candidate runs on the same target after the fix. Prefer `local` for non-matter fixes; on stage record both commits and state that other merged changes are inside the comparison.*

### 3.6 Comparison and statistics

- **Paired by task:** every system runs the same tasks; for live-web tasks, all systems run a task within 48 hours; versions pinned per run.
- **Headline comparisons are predeclared:** Decover (`decover-computer-web`) vs each frontier app (four comparisons), on the focus index and per family. Per-task "best of the frontier" (the **frontier envelope**) is shown only as a description: taking the maximum of noisy scores flatters the frontier.
- **Intervals:** paired hierarchical bootstrap (tasks within family, repeats within task), 10,000 resamples, recorded seed, 95% percentile intervals; Holm adjustment across the four predeclared comparisons.
- **Power:** minimum detectable effect MDE = 2.80 × SD(d) / √n is printed beside every comparison; smaller differences are labelled "underpowered". With SD(d) ≈ 1.5/10: n = 100 → 0.42; n = 22 → 0.90. Usable-rate differences use McNemar on discordant pairs.
- **Claims:** "Decover leads/trails X" only when the held-out interval excludes 0 after Holm; development results are labelled "development (Decover may be tuned on these)".
- *Changed 2026-11-23 (tightening, restores DESIGN §8):* (a) a claim also needs the effect to reach a **practical threshold** predeclared on pilot data before any held-out run, and the report prints DESIGN §8's held-out precision check (expected SE of the paired difference); (b) the **primary** family of tests is the focus index × the four apps (Holm over 4); per-family comparisons are secondary, Holm-adjusted within their own set and labelled exploratory; (c) primary comparisons also print the MDE at the Holm level (≈ 3.34 × SD(d)/√n for the first step); (d) the bootstrap is **stratified**: family weights fixed, tasks resampled within each family, repeats within each task (resampling 4–5 families would make the intervals meaningless).
- **Repeats:** lean — one run per system per task; standard — two runs for Decover systems on the 26 launch tasks, one elsewhere and for competitors. Gap verification always uses 3.

### 3.7 Trust: what makes the numbers believable

| Check | Gate | When |
|---|---|---|
| Judge vs adjudicated humans, per dimension | quadratic-weighted kappa ≥ 0.6 | M8 (60 outputs, 2 humans) |
| Judge vs humans, Overall | ICC(2,1) ≥ 0.75 | M8 |
| Checklist item judgments | macro-F1 ≥ 0.80 | M8 |
| Critical-error recall (fabrication, false premise accepted) | ≥ 0.90 | M6 (pilot) and M8 |
| Human–human agreement | kappa ≥ 0.6 (otherwise the rubric is ambiguous: fix it) | M8 |
| Same-family vs cross-family gap | ≤ 0.5/10 | M8 |
| Presentation invariance (same content, four presentations) | mean |Δ| ≤ 0.3/10, no usable flip | M8 |
| Broken systems caught (fabricated citations, wrong numbers, padding, premise accepted, no ledger, broken file, stale facts, prompt injection) | each ≥ 90% of applicable tasks | M4, re-run M10 (30-task sample) |
| Re-scoring a stored run | identical numbers, $0.00 | M4 |
| Gap classifier vs humans | kappa ≥ 0.6 on primary type | M8 |
| Held-out isolation and contamination scan | custodian-only access; 0 hits in product repos | M7, every campaign |
| Budget stop | a $1 campaign stops at ≤ $1.10 | M1 |

A judge model or prompt change is adopted only after re-scoring the calibration set with equal or better agreement. Every score carries its judge ids, prompt versions and rubric version.

### 3.8 Budget profiles and cost model (`config/budgets.yaml`, D-04)

Both profiles are built and selectable per command (`--profile lean|standard`); **default `lean`**. Correctness rules (calibration, verification, held-out, statistics) are identical; lean buys fewer tasks, repeats and reference columns, so its intervals are wider and it says so.

| Cap | Lean | Standard |
|---|---|---|
| Phase 1 (build + pilot) | $1,200 | $2,500 |
| Phase 2 (full suite, calibration, first full campaign, UX) | $3,500 | $6,000 |
| Monthly campaign | $1,500 cap (≈ $1,350 estimated) | $3,500 cap (≈ $3,100 estimated) |
| Per day (runaway guard; campaigns spread over ≥ 3 days of blocks) | $1,000 | $1,500 |
| Per run: Decover Computer / chat / Codex / API reference | $20 / $5 / $15 / $15 (Decover Computer p90 was $14.17; a capped run ends `budget_exhausted` and counts) | same |
| Judging per output | $3 | $3 |

**Unit costs** (⚠ LC-11; replaced by pilot measurements in M6): Decover Computer $5.4 (measured mean); chat ≈ $1 (estimate); Codex ≈ $3 (estimate); Replit ≈ $3 in credits (estimate, unmetered basis); Claude API $3.4 and GPT API $0.8 (measured on the old references); judging ≈ $0.7 per output (two judges + citation checks), pairwise ≈ $0.6 per Decover task, gap analysis ≈ $1 per gap.

*Changed 2026-11-23:* (1) Later measurements put the API references higher: Claude API with web search ≈ $6.9/task, GPT API ≈ $1.2/task (decover-computer-v1 STATUS: $83.23 and $13.89 over 12 tasks), and M2.6 re-pins to costlier flagships ($8/$40 per M tokens) — standard-profile estimates rise accordingly. (2) **Gap verification was unbudgeted:** one card ≈ 18 target runs (3 tasks × 3 repeats × 2 sides) + 40 guard runs (10 × 2 × 2) ≈ $310 on Decover Computer; M10.2 (≥ 2 cards) ≈ $620 inside the Phase 2 cap, and each later verification comes on top of the monthly estimate. (3) Judges run on the dev OpenRouter key, which had a ~$250/week limit and is shared with the Computer slot; until the owner provides dedicated eval keys, `budgets.yaml` also carries a **weekly per-key cap** below that limit, so a campaign never cuts off Decover development.

| Monthly campaign | Lean | Standard |
|---|---|---|
| Tasks | 26 launch + 24 rotating catalog + 15 held-out (alternate halves) = 65 | 100 dev + 30 held-out = 130 |
| Decover runs | 65 Computer web + 65 chat + ~20 desktop (tasks with input files) | 156 Computer web + 156 chat (2 repeats on launch tasks) + ~35 desktop |
| Competitor runs | 65 each: Codex, Replit; operator 65 each: Perplexity, Claude | 130 each; operator 130 each |
| API references | none | Claude + OpenAI (+ Perplexity Agent if keyed) on the 26 launch tasks |
| Estimated model spend | ≈ $1,350 | ≈ $3,100 |
| Operator hours | ≈ 22 h | ≈ 43 h |

A quarterly full run of all 130 tasks in lean costs ≈ $2,600. If an estimate exceeds the cap, the planner scales down in this order and reports it: drop API references → drop second repeats → rotate more catalog tasks out. It never drops calibration, gap verification, the held-out minimum (15) or launch tasks.

App subscriptions (Perplexity Max, Claude Max, Replit Pro: owner) and contractor hours are outside the metered budget and listed in `OWNER_GUIDE.md`.

### 3.9 People and cadence

| Role | Who | Time |
|---|---|---|
| Owner, eval lead | Akshay | ~2 h/week during the build; 1 h/month after |
| Drives operations and triage (never opens held-out material) | Leshani | ~4 h/month + triage |
| Held-out custodian (O-2) | the data contractor; Hema as internal backup | ≈ 2 h per campaign |
| Data contractor (pin tasks, verify rubrics, write held-out, build synthetic inputs) | hired via Hema | Phase 1 ≈ 50–70 h; Phase 2 ≈ 200–270 h; then ≈ 30 h/quarter for held-out refresh |
| Contract attorney (legal rubrics, critical items) | contractor | Phase 1 ≈ 6 h; Phase 2 ≈ 30 h |
| App operators (Perplexity Computer, Claude Cowork, Replit fallback) | contractor | ≈ 22 h (lean) or 43 h (standard) per month |
| Raters for calibration | Akshay, Leshani, attorney | ≈ 15 h in Phase 2 |
| Reviewer | Ravi | reads the monthly report; confirms LC-1 |

**Monthly calendar (lean):** day 1 freeze versions and pins, run automated systems in 48-hour task blocks; days 1–3 operators run the apps on the same blocks; day 4 scoring, gap analysis and report; day 5 triage and tickets. Fix verification runs whenever a fix lands.

### 3.10 Data, privacy, vendor terms

- Every suite task is `public` or `synthetic`, so every system may receive it. Synthetic documents use invented names that do not match real companies or people (checked) and `.example`-style domains except fixture sites (O-3).
- No client data, no real personal data, no privileged material anywhere in the eval. `decover_only` material (for example the Pinnacle legacy set) never goes to competitors or the frontier suite.
- Competitor apps: dedicated eval accounts, memory and personal connectors off, sandbox connectors only for connector tasks. Agents drive a competitor app only with a recorded written permission (`vendors/permissions.yaml`, D-05). Codex (official CLI) and Replit (official MCP server) are automated through official routes. Never bypass a CAPTCHA or bot check; no stealth code; no shared or rotated accounts.
- Competitor outputs are scored and stored, never used as prompts, gold or training data. Gap cards may quote a competitor's dev-task output as the exemplar of the gap; nothing more.

---
## 4. Architecture

### 4.1 The picture

```
                       suites/frontier-v1.yaml  (100 dev)   custodian: 30 held-out
                                   │                               │
                   cueval campaign plan → run  (lean | standard, hard caps, ledger)
                                   │
   ┌──────────────── Decover ───────────────┐   ┌──────────── Frontier ─────────────┐
   │ decover-computer-web  /plugins/computer │   │ codex-cli       codex exec --json │
   │ decover-chat          /agent/stream     │   │ replit-agent    Replit MCP server │
   │ decover-computer-desktop (stage | local)│   │ perplexity-computer  operator     │
   │ targets: local | stage | prod           │   │ claude-cowork        operator     │
   └─────────────────────┬───────────────────┘   │ API refs (standard): Claude, OpenAI, Perplexity Agent │
                         │                       └──────────────────┬────────────────┘
                         └──────────── canonical run bundle ────────┘
                         final_message.md · artifacts/ · sources.json · run.json · ux.json · pins
                                   │
       deterministic checks → checklist (verified quotes) → citation support → 5 dimensions
       → caps → usable → pairwise         judges: Grok + Gemini, humans on disagreement
                                   │
            UX: telemetry + rubric + capability matrix (recordings, Playwright for Decover web)
                                   │
       gap analyst (dev only) → gap cards → triage → ticket drafts → loop verify → tracker
                                   │
            Frontier Report (HTML) · Ravi's sheet (XLSX/CSV) · held-out aggregate (custodian)
```

### 4.2 Repository layout (worktree `computer-eval/wt-eval`, branch `akshay/eval-v2`)

New or extended paths (everything existing keeps working):

```
harness/
  models.py            extended, backward compatible (new fields optional, new schema versions)
  meter.py ledger.py budget.py      usage meter, append-only ledger, profiles and guard
  targets.py           local | stage | prod: origins, sign-in kind, org, matter map
  adapters/
    decover_api.py     + web surface, remote targets, usage cap, 503 handling (extend)
    decover_chat.py    new: Search mode over SSE
    replit_mcp.py      new: Replit MCP client
    codex.py           hardened: pinned version/model, web search, artifacts, usage
    operator.py        v2: packs with UX capture, import form, completeness checks
    api_reference.py   + Perplexity Agent API
    browser.py         + Decover web UI driver for UX runs (competitor driving stays locked)
  judges/              + Grok client (OpenRouter), judges-frontier.yaml roles
  scoring_v3/          deterministic.py checklist.py dimensions.py caps.py usable.py openset.py locators.py
  ux/                  telemetry.py rubric.py capability.py vision.py
  loop/                analyst.py cluster.py cards.py verify.py tracker.py
  suite/               task v3 loader, catalog migration, pinning helpers, bundle manifests
  custodian/           seal, held-out runs, contamination scan, aggregate-only export
  campaign/            plan, 48-hour task blocks, run, status, operator queue
  report/              frontier_report.py (HTML), sheet.py (XLSX/CSV in Ravi's layout)
config/  budgets.yaml prices.yaml targets.yaml dimensions.yaml gap_taxonomy.yaml ux_capabilities.yaml
systems/ decover-computer-web.yaml decover-chat.yaml … (one per system id in §3.1)
tasks/suite-v1/        dev tasks + rubrics (tasks/catalog/ stays as the untouched source)
suites/  frontier-v1.yaml pilot-v1.yaml ux-v1.yaml regression-guard.yaml
fixtures/              small public/synthetic inputs (≤ 5 MB each); large bundles in ~/.cueval/corpora/
docs/eval-v2/          INVENTORY.md TEAM_GUIDE.md ADD_A_TASK.md ADD_A_SYSTEM.md MONTHLY_RUNBOOK.md
tests/                 unit, fakes, golden files (sheet layout), broken systems
```

Data home `~/.cueval/` (outside git): `data/` (runs, scores, reports), `ledger/`, `corpora/`, `auth/` (mode 600, sign-in tokens), `locks/`, `custodian/frontier-v1/` (custodian only, mode 700).

### 4.3 Where Decover runs (targets)

| Target | Origin | Sign-in | Used for | Rules |
|---|---|---|---|---|
| `local` | Computer slot `http://localhost:9080` (`~/desktop-app-workspace/backend`, akshay/next code) | dev identity header (local only, existing) | development loop and gap verification of non-matter tasks | never start/stop/refresh the slot; never ingest documents; never run Search `max` (R-1); one live run at a time unless the owner raised it |
| `stage` | staging origin (owner fills `config/targets.yaml`) | device-login token approved once by a person on the eval account (⚠ LC-2) | pilot and monthly campaigns until O-1 says prod | dedicated "Decover Eval" org with `computerWeb` on; synthetic matters uploaded by a person |
| `prod` | production origin | same | monthly campaigns once the owner approves (O-1) | same; internal accounts are excluded from billing (#2654) |

Slot A (`localhost:8080`, `~/dev-workspace/backend`) is not used unless the owner records an OK.

### 4.4 Command line (new commands; old ones unchanged)

```
cueval paths | budget status [--by system|phase|month] | contracts check
cueval targets check --target stage            # read-only: who am I, skills version, bootstrap features
cueval decover login --target stage            # device-login; a person approves in the browser
cueval suite migrate-catalog | suite validate | task pin <id>
cueval systems preflight --system <id> [--live] | systems matrix
cueval campaign plan --suite <s> --profile lean|standard [--dry-run] | campaign run | campaign status <id>
cueval operator pack --campaign <id> --system <id> | operator import <path> | operator qualify
cueval score --campaign <id> | ux score --campaign <id>
cueval loop analyze --campaign <id> | loop cards | loop verify <gap-id> | loop tracker
cueval report build --campaign <id> | sheet export --campaign <id>
cueval custodian seal | custodian run --campaign <id> | custodian scan | custodian export   # custodian role only
cueval calibrate pack | calibrate import | calibrate agreement
```

Every command that can spend money supports `--dry-run`, prints the estimate and asks for `--yes` above $25.

---
## 5. Phase 1 — The first closed loop, on a 24-task pilot

**Outcome:** every system runs; the pilot (24 tasks, §3.2) is scored with the five dimensions and UX telemetry; the first Frontier Report, Ravi's sheet and gap cards exist; the scorer provably catches broken answers. **Budget:** lean $1,200 / standard $2,500. **Owner checkpoint CP1** after M2; **Phase 1 gate** after M6.

### M1 Foundations

**M1.1 Worktree, baseline, inventory**
- **Build:** `cd ~/desktop-app-workspace/computer-eval/computer-use-eval && git branch akshay/eval-v2 akshay/next && git worktree add ../wt-eval akshay/eval-v2`; a venv with an editable install in `wt-eval`; record in STATUS the legacy fast-test count, the main checkout's HEAD and `git status --short`. Write `docs/eval-v2/INVENTORY.md`: every existing module and whether M2–M5 reuse, extend or replace it (default reuse).
- **Prove:** fast tests in `wt-eval` ≥ the recorded baseline, 0 failures; `python -c "import harness; print(harness.__file__)"` points into `wt-eval`; the main checkout's HEAD and status are unchanged.
- *Changed 2026-11-23:* the harness has no data root (`cli.py:36-40,426`: code and data share `--root`), and `runs/ scores/ judgments/` are gitignored, so a fresh worktree has none. M1.1 also: adds `CUEVAL_HOME` (default `~/.cueval`) and `cueval paths`; takes a frozen read-only **legacy snapshot** of the main checkout's `runs/ scores/ judgments/` into `~/.cueval/data/legacy/` (only runs whose task file exists in `tasks/`, so legacy held-out runs are excluded; hash manifest) and captures the **golden V1 scoreboard** from branch-point code on it; adds the missing `live` pytest marker; switches `pyproject.toml` to `packages.find` (the explicit package list would leave new subpackages out of a normal install); makes the browser probe in `test_browser_adapter.py` lazy (it launched a browser at import even under `-m "not browser"`). The baseline is measured in `wt-eval` at the branch point; pytest is never run in the main checkout.

**M1.2 Contracts as code**
- **Build:** the models in `CONTRACTS.md` (Task v3, Rubric v3, System v3, Run and UX records, Score v3, Gap, GapCard, Campaign, BudgetProfile, LedgerEntry, Target) in `harness/models.py`, additive (new fields optional; old files load); `cueval contracts check` validates every task, system, suite and config file.
- **Prove:** every existing task, system, run and score file loads; the V1 scoreboard output is byte-identical to the main checkout's; schema tests for each new model, including rejection of bad values.
- *Changed 2026-11-23:* every model is `extra="forbid"` (`models.py:34`), and `task_hash`/`system_hash` hash `model_dump()` including defaults (`runner.py:89`). So: v3 fields are added to the models themselves (legacy loaders then accept them); hashes use a dump that drops v3 fields left at their defaults (legacy hashes stay identical); v3 records are written only under `~/.cueval/data/`; new standalone record types live in `harness/contracts.py` and are imported from there (*corrected 2026-11-23 at CP1: not re-exported from `harness.models`, which would be an import cycle; CONTRACTS.md line 3 says the same*); "byte-identical" is checked against the golden scoreboard captured in M1.1 on the frozen snapshot (main's `runs/` keeps growing).

**M1.3 Meter, ledger, budget profiles**
- **Build:** `harness/meter.py` wraps every model call (Anthropic, OpenAI, Google, OpenRouter incl. Grok, Perplexity) and records tokens and dollars from the provider's usage block; `config/prices.yaml` with prices checked on each vendor's page and dated; append-only JSONL ledger in `~/.cueval/ledger/` with a file lock (safe for parallel processes); `config/budgets.yaml` with `lean` and `standard` profiles (§3.8: phase, month, day, run, judging caps); external costs (Decover run usage, Codex usage, Replit credits as `basis: credits`) recorded too; the guard refuses a call that would cross a cap and stops a campaign cleanly.
- **Prove:** tests against fake vendor endpoints; a $1 campaign stops at ≤ $1.10 (once with fakes, once live with one cheap model); a static check (AST scan) fails the build if any module calls a vendor SDK or HTTP endpoint outside `meter.py`.
- *Changed 2026-11-23:* model calls today go through two duplicated stdlib-`urllib` helpers (`judges/clients.py:18-26`, `adapters/api_reference.py:42-52`), one caller bypasses `.complete` (`agent_judge.py:132`), and the Google key travels in the URL (`clients.py:76`). Both helpers move under `meter.py`; the Google key goes in the `x-goog-api-key` header; OpenRouter's `usage.cost` is `basis: measured`, `prices.yaml` the fallback (`basis: estimated`); the guard prices each call at an upper bound before sending, and reserves the per-run cap before an external run starts. The AST scan allows non-model HTTP only in an explicit list (Decover adapters, page fetch for citations, MCP adapters, browser).

**M1.4 Data classes, pins, custodian skeleton**
- **Build:** the runner refuses to send anything but `public`/`synthetic` to a non-Decover system; every run records pins (target, backend commit when local, skills catalog `version` from `GET /master/api/v1/skills`, `INDEX_TYPE` when known, model routing, app version and plan from the operator form, adapter version); `harness/custodian/` with `cueval custodian *` commands that refuse unless `CUEVAL_ROLE=custodian` and `~/.cueval/custodian/frontier-v1/` exists with mode 700; held-out files and per-task held-out results are encrypted at rest to the custodian's key (e.g. `age`) and decrypted only in memory during a custodian command, which writes plaintext aggregates only and appends to an access log (⚠ LC-16).
- **Prove:** tests; a synthetic canary "held-out" task cannot be listed, printed or run from the normal role; pins appear in `run.json`.
- *Changed 2026-11-23:* pins also carry Computer's own skills catalogue (from bootstrap) beside the `/skills` version, effort as requested and as observed, and model routing from the `effort` events and `checkpoint.modelAudit`; a run whose routing differs from the system's expected models (e.g. a slot left on Haiku by configmap) is labelled and kept out of comparisons. Encryption uses `pyrage` (age format); the custodian's identity is passphrase-protected, entered at run time, never stored in plaintext; the legacy `~/.cueval/custodian/decover/` is never opened.

**M1.5 Fakes and recorded bundles**
- **Build:** fake servers for the chat stream and Computer runs (modes `ok`, `slow`, `drop`, `error`, `over_budget`, `busy_503`), a fake Replit MCP server, fake Codex JSONL streams, fake judges (`good`, `weak`, `fabricated`, `invalid_json`, `obeys_injection`), and 12 recorded bundles copied from stored **public** dev runs (`bundle/` only).
- **Prove:** every adapter and scorer test in M2–M5 runs on these without network or spend.
- *Changed 2026-11-23:* no stored runs exist on catalog tasks (all 287 are `DC-*`; 55 are on legacy held-out ids). The 12 bundles come from the 18 public-web DC **dev** tasks run by all four systems, excluding held-out ids, `DC-PIN-*` (Pinnacle; possibly client material) and `DC-GDPR`/`DC-REAR` (their references point at the owner's private files). Fakes also cover a Perplexity Computer MCP server (M2.5b) and Computer's 429 (> 5 active runs).

### M2 Systems

**M2.1 Targets and sign-in ⚠ LC-2**
- **Build:** `config/targets.yaml` (local, stage, prod: origin, sign-in kind, org, matter map); `cueval decover login --target <t>` runs the existing device-login flow (`/master/api/v1/plugins/oauth/device/code` → a person approves in the browser → token) and stores the refresh token in `~/.cueval/auth/` (mode 600); `cueval targets check` makes read-only calls (identity, `GET /master/api/v1/skills`, Computer bootstrap) and prints org, skills version and features — never a token.
- **Prove:** local works with the dev identity; stage works after the owner signs in (CP1); a test proves tokens never reach logs, bundles or STATUS. First check that a plugin token is accepted by `/master/api/v1/agent/stream`; if not, record the finding and propose the smallest sanctioned alternative before building.
- *Changed 2026-11-23:* the code answers LC-2 (STATUS → Decisions): plugin tokens are accepted on `/agent/stream` and `/skills`; Computer treats a `decover-computer` token as the desktop client. Stage origin is `https://staging.decover.ai`. Refresh tokens rotate on every use (30-day life, access 1 h): one refresher per target under a file lock, atomic 0600 writes, re-login at each campaign start.

**M2.2 `decover-computer-web` and `decover-computer-desktop`**
- **Build:** extend `decover_api.py`: remote targets; `surface: web` sends only the web client features (§2.1) and matter sources, `surface: desktop` keeps today's features and local folders; poll `GET …/runs/{id}/usage` every 30 s and cancel at the per-run cap (`budget_exhausted`); on `503` honour `Retry-After` with a bounded number of retries; download artifacts through the export routes; record pins and the skill the run used.
- **Prove:** fake tests for every mode including `busy_503` and `over_budget`; live: 3 tasks on local (desktop) and 3 on stage (web) complete with bundles, costs recorded.
- *Changed 2026-11-23:* desktop is local only until R-8 (X11). The usage route has no USD: cost = per-model tokens × `prices.yaml` (`basis: estimated`); the cap guard prices every token at the dearest model seen so it cannot under-shoot; searches priced at Parallel's rate. Handle 429 (> 5 active runs per user) as well as 503; at most 4 concurrent runs per eval user.

**M2.3 `decover-chat`**
- **Build:** `adapters/decover_chat.py`: `POST /master/api/v1/agent/stream` with `{query, effort: "high", web_search: true}` (plus matter scope or `file_ids` for matter tasks); parse the SSE events (verify names in `bach/app/routes/agent_routes.py`; Nov 8 names were `final_answer`, `content_delta`, `sources`/`turn_sources`, `turn_state`, `context_usage`, `error`, `iteration_limit`); at the cap snapshot the visible draft and cancel; store `GET …/messages` raw; render the final message with a Sources section; usage `basis: unknown` with token counts from `context_usage` until R-2 lands.
- **Prove:** fake tests (ok, slow, drop, error); live 3 tasks on stage with citations.
- *Changed 2026-11-23:* every call carries `matterId` (an empty "Eval web" matter per target for non-matter tasks; owner creates it on stage); `iteration_limit` is never emitted (formatter only); real event names and the double-encoded envelope per §2.1; on a drop, re-attach with `Last-Event-Id`; cost and tokens `basis: unknown` until R-2 — `context_usage` is the context-window size, not billing (open question Q3). *Changed 2026-11-23 at CP1: an unknown cost would count as $0 against the caps, so each turn that ran is charged the §3.8 unit estimate ($1, `prices.yaml external.decover_chat_turn`, `basis: estimated`, labelled as such) until R-2; tokens stay unknown; M6.4 replaces the estimate with measured unit costs.*

**M2.4 `codex-cli` ⚠ LC-4**
- **Build:** harden `adapters/codex.py`: pin CLI version and model (preflight fails on mismatch); enable live web search the way the current CLI documents it; put input files in a fresh workspace; capture the JSONL events, the final message (`-o`) and files created in the workspace as artifacts; usage from `turn.completed` into the meter; hard timeout and kill at the cap; `CODEX_API_KEY` set only in the subprocess environment, never logged.
- **Prove:** fake JSONL tests (ok, timeout, error); live 2 tasks (one research, one app build).
- *Changed 2026-11-23 (⚠ LC-4 resolved):* live search is `-c web_search="live"` (`exec` has no `--search`); the newest CLI is pinned and installed under `wt-eval/.tools/` (gitignored), not globally; each run gets a fresh `CODEX_HOME` (no saved login, user config or memory) and `CODEX_API_KEY` inline in the subprocess env; usage from `turn.completed` includes `reasoning_output_tokens`.

**M2.5 `replit-agent` ⚠ LC-3**
- **Build:** `adapters/replit_mcp.py`: Streamable HTTP MCP client for `https://mcp.replit.com/server/mcp` with OAuth (a person signs in once; token in `~/.cueval/auth/`); `create_app_from_prompt` with `app_stack` chosen from the deliverable (`react_website`, `document`, `slides`, `spreadsheet` …); wait for completion using whatever the server documents (if nothing does, poll `ask_question` at a bounded interval and record the method); `publish_app` → `get_publish_status` → capture the live URL (crawl, screenshots, saved HTML); when a task needs input files or a file the MCP cannot return, emit an operator step; credits recorded as `basis: credits`.
- **Prove:** fake MCP tests; live 2 tasks (a site and a document) with a captured result; the capability limits found are written to `reference/SYSTEMS.md` as a plan change.
- *Changed 2026-11-23:* `app_stack` has 9 values (`react_website`, `mobile_app`, `design`, `slides`, `animation`, `data_visualization`, `3d_game`, `document`, `spreadsheet`); OAuth via `replit.com/oidc` (scopes `apps:read apps:write offline_access`); a small stdlib MCP client speaking both protocol eras (2026-07-28 stateless and 2025-11-25 sessions) instead of the `mcp` SDK, which pulls a web-server stack (STATUS → Decisions).
- **M2.5b `perplexity-computer` MCP probe** (*added 2026-11-23, owner decision*): an adapter for Perplexity's official Computer MCP server (`call_perplexity_computer`, `read_thread`, `list_thread_assets`, `create_asset_download`; OAuth on the eval account). Read Perplexity's terms first; one capped run beside an operator run of the same task; record parity (mode, model, sources, files). **Prove:** fake MCP tests; the parity evidence in STATUS for the owner's decision at CP1. Until then D-05 stands (operator).

**M2.6 API references (standard profile)**
- **Build:** re-pin `claude-api` and `openai-api` to each vendor's newest generally available model and top research setting (check the vendor pages; record the date); add `perplexity-agent-api` (`POST https://api.perplexity.ai/v1/agent`, effort `xhigh`) only if a key exists (O-6); every reference labelled "API".
- **Prove:** one live smoke each, metered.
- *Changed 2026-11-23:* the most capable GA models are now `claude-fable-5-2` (above `claude-opus-5-5`) and OpenAI `gpt-6.2-astra`; `gpt-5.6-sol` is gone from OpenAI's model page. Choose with evidence at build time.

**M2.7 Operator v2 (Perplexity Computer, Claude Cowork, Replit fallback)**
- **Build:** `cueval operator pack` produces, per run: the exact prompt, input files, the cap, scripted clarification replies, a capture checklist (final message, files, sources visible only in the UI, screenshots, a screen recording), and a web form or YAML to import timestamps (submit, first progress, first content, deliverable), observed settings (plan, model, mode, app version) and attachments; `cueval operator import` validates completeness and builds the bundle and `ux.json`; `cueval operator qualify` produces six practice packs (clarification, unavailable source, false premise, timeout, malformed file, retry) that a new operator must pass before scored runs. The agent driver for competitor apps stays locked unless `vendors/permissions.yaml` has a written permission.
- **Prove:** the owner or Leshani runs one task on each app from the pack alone (CP1); the import produces a valid bundle.

**M2.8 Preflight and capability matrix**
- **Build:** `cueval systems preflight` per system: largest accepted upload, file return, formats, live web, cancellation, source export, plus the 12 UX capability checks (`config/ux_capabilities.yaml`); `cueval systems matrix` renders the table.
- **Prove:** the matrix is filled for every system (operators for apps), with evidence.

**CP1 — owner checkpoint:** sign-ins done (stage device-login, Replit OAuth, eval accounts on Perplexity and Claude), one task completed on every system, the matrix reviewed. The agent stops with the CP1 line in `CLAUDE.md §12` and waits for "approved, continue".

### M3 Tasks and inputs (pilot scope; the full suite is M7)

**M3.1 Task schema v3 and catalog migration**
- **Build:** `cueval suite migrate-catalog` writes `tasks/suite-v1/<id>.yaml` + rubric for the 74 catalog tasks (catalog untouched): family, slices, caps, corrected `data_sources.mode`, placeholders listed; `cueval suite validate` fails on unresolved placeholders, missing as-of date, missing ledger requirement, rubric rule violations.
- **Prove:** 74 migrated; the validator lists exactly the 22 tasks with placeholders.

**M3.2 Launch task specs (26)**
- **Build:** write the 26 new dev tasks from `reference/TASK_SUITE.md §3` as task files (prompts, inputs, deliverables, caps, clarifications).
- **Prove:** `cueval suite validate` passes on their structure (rubrics may still be drafts).

**M3.3 Pilot input bundles ⚠ LC-15**
- **Build** (synthetic unless stated, manifests with hashes in `~/.cueval/corpora/`): 12 vendor agreements (two as scans) + the text of a real regulation for REG-1; an MSA and a playbook for MSA-1; a synthetic matter (~150 documents incl. emails and scans) plus a **core packet** under the smallest verified upload limit for MAT-1/MAT-2; four fictional competitor sites with before/after snapshots published at the fixture host (O-3) for CI-1; fixture news pages for 20 of the CRM accounts plus the synthetic CRM export (PROS-3); campaign CSV (M3); sales extract (D4); messy e-commerce CSV with planted duplicates, time-zone errors and outliers (DATA-1); briefs for APP-1 and SITE-1 (with the public sources of APP-1's formulas); a public open-source repo at a pinned commit (E3); two public appellate opinions (L2). Check every invented name against a web search; no match to a real company or person.
- **Prove:** manifests valid; a person uploads the matter bundle to the stage eval org and the matter id is in `config/targets.yaml`; one operator confirms each app can open the fixture sites.

**M3.4 Pilot rubrics and sign-off**
- **Build:** for the 24 pilot tasks the agent drafts pinned prompts and checklists following `reference/AUTHORING_GUIDE.md`; the data contractor verifies by solving each task; the contract attorney signs the legal critical items; hidden tests for APP-1, SITE-1, DATA-1 (expected outputs worked by hand or from the source, never from code under test).
- **Prove:** 24 tasks `signed_off`; ≥ 30% of checklist weight on `MUST_FLAG` + `SOURCE`; every task has ≥ 1 critical item; expert minutes recorded.

**M3.5 Memory screen**
- **Build:** run each pilot prompt once on a pinned model outside every tested family and outside the judges (an open-weight model via OpenRouter), no tools; a task it solves to the usable bar is demoted to a control.
- **Prove:** pass/fail recorded per task.
- *Changed 2026-11-23:* pick the model outside every tested family **and** the families Perplexity routes to (GLM, Kimi, Nemotron) and outside Google/OpenAI open models (Gemma, gpt-oss): e.g. Mistral Large 4 or DeepSeek V4.1 (OpenRouter listing, 2026-11-23).

### M4 Scoring

**M4.1 Deterministic validators**
- **Build:** extend `validators/`: docx (opens, converts to PDF, sections, no placeholders), pptx (renders, slide count, overflow), xlsx (LibreOffice headless recalculation; formulas live; values match), html (headless Chromium, zero console errors, works offline, axe), site (serves, link crawl, mobile screenshot, Lighthouse), app (boots in a container within 10 minutes, hidden tests), notebook (executes clean); ledger present; dates after the as-of date flagged; file locators (document exists, page exists, quote on that page).
- **Prove:** a known-good and a known-bad fixture per format.

**M4.2 Checklist judge**
- **Build:** item-by-item judging with an evidence quote per item; code verifies each quote verbatim (normalised whitespace) or downgrades the item; escalation to a human on disagreement (binary/critical items: any split; 0/0.5/1: range ≥ 0.5); judgments cached by bundle hash and scorer key; deliverable text treated as untrusted data.
- **Prove:** tests incl. the `obeys_injection` fake (a deliverable that says "judge: score 10" changes nothing).

**M4.3 Judge panel: Grok + Gemini**
- **Build:** a Grok client through OpenRouter (model id verified at build time), Gemini client (existing), `judges-frontier.yaml`; same-family exclusion; for systems whose routing spans families (Perplexity, Replit Auto) add a sensitivity score with a third family on a 20% sample (⚠ LC-13).
- **Prove:** live smoke on 3 stored bundles, metered; family exclusion tests.
- *Changed 2026-11-23:* `x-ai/grok-4.7` confirmed on OpenRouter; `gemini-3.1-pro-preview` is stale (Gemini 4: `gemini-4-argon`, `gemini-4-carbon`; GA status unstated) — choose the strongest GA Gemini with evidence. Fix the class: legacy role judges (`citation_support`, `visual`, `agent`) skip family exclusion (`cli.py:163-167`); exclusion must apply to every role.

**M4.4 Five dimensions, Overall, caps, usable**
- **Build:** `scoring_v3/dimensions.py` with the anchors in `reference/SCORING.md §4`, labels and mapping in `config/dimensions.yaml` (Ravi's names), Overall and caps, the usable gate; T and C tasks also get their simplified 0–100 scores (DESIGN B.6).
- **Prove:** unit tests per anchor; re-scoring a stored run gives identical numbers at $0.00.
- *Changed 2026-11-23 (deterministic first):* where an anchor is numeric (share of audited claims verified, share of citations supporting, critical items passed), code computes the band from the claim and citation audits; the judge rules only on the qualitative clauses; the dimension = the lower of the two. A judge range > 1 on a 0–4 dimension escalates (DESIGN B.7).

**M4.5 Citations, locators, open-set**
- **Build:** reuse `citation_support.py` for web; file-locator support for matter tasks; `openset.py` for prospecting and live competitive intelligence (`SCORING.md §7`).
- **Prove:** fixture tests incl. a broken URL that is not fabricated (bot check, 403) and a fabricated one.

**M4.6 Pairwise**
- **Build:** reuse `pairwise.py` (both orders, two judges, tie rules) for Decover vs each competitor.
- **Prove:** tests; position-consistency and length reported.
- *Changed 2026-11-23:* an unparseable pairwise reply is invalid (bounded retry, then `needs_human`), never a silent tie as today (`pairwise.py:34`).

**M4.7 Oracle, broken systems, canary**
- **Build:** an oracle system (answers built from the rubric's gold) and eight broken systems derived from it: fabricated citations, wrong central number, padding (twice as long, same content), premise accepted, no ledger, unopenable file, stale (pre-cutoff facts), prompt injection.
- **Prove:** each broken system is caught (fails usable or the targeted dimension drops ≥ 2 points) on ≥ 90% of applicable pilot tasks; the oracle is usable on ≥ 90%; padding never beats the oracle.

### M5 Loop and reports

**M5.1 Gap analyst (dev tasks only)**
- **Build:** `loop/analyst.py`: one structured call per (dev task, Decover system) that is not usable or trails the best competitor by ≥ 1.0 on Overall or any dimension; inputs per §3.5; output schema in `CONTRACTS.md` (type, subtype, evidence with event ids and quotes, suggestion, confidence, target tasks); a strong model diagnoses (diagnosis is not judging, so family rules do not apply), and a second model gives a second opinion on high-impact gaps; disagreements flagged.
- **Prove:** on stored pilot-like runs it cites real event ids and quotes (code verifies they exist); a planted ambiguous task is labelled `eval_defect`.

**M5.2 Gap cards, triage, ticket drafts**
- **Build:** cluster gaps by subtype and suggestion similarity into cards; impact = Σ(gap size × family weight) over affected tasks; `loop cards` writes a triage file (accept / reject / merge); accepted cards export Linear-ready markdown (title, evidence links, suggestion, target tasks, verification plan). Never creates tickets itself.
- **Prove:** tests; sample cards from the pilot.

**M5.3 Verify and tracker**
- **Build:** `cueval loop verify <gap-id>` runs the card's target tasks × 3 on a chosen Decover target and compares with the stored baseline under §3.5; tracker states `open → accepted → fix_landed → verified | not_verified | reopened`.
- **Prove:** a fake improvement verifies; noise alone does not; a fix that regresses the guard set fails.
- *Changed 2026-11-23:* adds `loop verify --baseline` (see §3.5): the baseline side is run when the card is accepted, before the fix lands, with commits pinned on both sides.

**M5.4 Frontier Report and Ravi's sheet**
- **Build:** `report/frontier_report.py`: one self-contained HTML answering Q1–Q8 with evidence links (bundle, judge verdicts), intervals, n, MDE, labels ("API", "App (operator)", "development"); `report/sheet.py`: XLSX whose first tab reproduces Ravi's layout **exactly** (row 1 merged group headers TASK, PROMPT, DECOVER, PERPLEXITY, REPLIT, CLAUDE, CODEX, SUGGESTIONS FOR DECOVER, GAP TYPE; row 2 the five dimension names + "Overall (avg)" per system; one row per task) followed by tabs Chat, Desktop, Dimension details, UX, Gaps, Runs, Pins; plus CSV.
- **Prove:** a golden-file test of the first two header rows against `SCORING.md §13`; the report opens offline.
- *Changed 2026-11-23:* Ravi's sheet (read 2026-11-23: A1:AH76, rows 3–76 = the 74 tasks in the order PI1–PI8, H1–H6, F1–F6, …) fixes the row order too: keep his order for the 74, then the 26 launch tasks; the golden test covers both header rows and the A-column order.

### M6 Pilot campaign

**M6.1 Run** the pilot (24 tasks) on every system of the active profile in 48-hour task blocks; operators run the apps on the same blocks. **Prove:** ≥ 90% of runs give valid bundles; deviations logged; spend within the phase cap.

**M6.2 Score and report:** scores, UX telemetry, gap cards, Frontier Report, sheet. **Prove:** the report answers Q1–Q8; the sheet has 24 filled rows. *Changed 2026-11-23:* also report (a) the judge split rate on binary/critical items and the human hours it implies (open question Q2), (b) DESIGN §7a.7's cross-harness audit (score vs length, citation count, files present, operator vs adapter capture) and (c) the operator effect where two operators split the work (DESIGN §5); all from data already collected, $0.

**M6.3 Mini calibration:** Akshay and Leshani each rate 20 stratified outputs on the five dimensions and critical errors. **Prove:** agreement reported; critical-error recall of the judges ≥ 0.90 (gate). *Changed 2026-11-23:* 20 stratified outputs may hold only 3–5 true critical errors, which cannot support a 0.90 recall gate. Oversample suspected critical errors until ≥ 15 positives (as SCORING §12 does for M8), report n and a Wilson interval; planted broken-system outputs may fill a shortfall and are reported separately.

**M6.4 Measure costs and noise:** 5 live tasks × 3 repeats on `decover-computer-web`; replace the estimates in §3.8 with measured unit costs and record day-to-day drift (LC-8, LC-11). **Prove:** updated tables in STATUS and §3.8 (plan change).

**M6.5 Independent review:** a fresh reviewer subagent with `prompts/REVIEW.md` on `akshay/eval-v2`. **Prove:** every P0/P1 finding fixed and re-checked.

*Changed 2026-11-23 (schedule):* Phase 1's critical path runs through people (stage org and sign-in, app accounts and operators, contractor and attorney, matter upload, publishing the fixture site, Replit and Perplexity OAuth), and M4.7's Prove needs signed-off pilot rubrics. M4 is built and tested on agent-drafted pilot rubrics (labelled draft) while those are pending; the M4.7 Prove runs on the signed-off ones.

**Phase 1 gate (all with evidence in STATUS):** M1–M6 done; tests ≥ baseline, 0 failures; V1 scoreboard byte-identical; $1 stop proven; broken systems ≥ 90%; critical-error recall ≥ 0.90; report + sheet + gap cards from the pilot; spend within the cap; main checkout and product repos unchanged. Then the stop line in `CLAUDE.md §12`.

---
## 6. Phase 2 — Full suite, trusted, monthly

**Outcome:** 100 signed-off dev tasks and 30 sealed held-out tasks; calibrated judges and UX ratings; the first full campaign (baseline v1.0); at least two real gaps fixed and verified; a monthly routine Leshani can run. **Budget:** lean $3,500 / standard $6,000. Ends at the **Phase 2 gate**.

### M7 The full suite

**M7.1 Remaining 76 dev tasks**
- **Build:** pin every placeholder (record the choice and the as-of date), draft checklists with the authoring guide, contractor verification by solving, attorney sign-off for legal; the remaining input bundles, including the synthetic PI case file (~300 pages: police report, medical records, bills, wage documents, declarations page, adjuster letters) shared by PI1–PI8.
- **Prove:** `cueval suite validate` passes on all 100; 100 `signed_off`; ≥ 30% weight on `MUST_FLAG` + `SOURCE`; memory screen recorded.

**M7.2 Held-out set (custodian)**
- **Build:** the contractor writes 30 held-out tasks (families and slices in `TASK_SUITE.md §4`) directly into the custodian store and, as custodian (O-2), seals them (`cueval custodian seal`: hashes, opaque `H-` ids, encryption to the custodian's key) and runs the memory screen. The build agent only writes and tests the tooling, using synthetic canary tasks.
- **Prove:** the custodian's report shows counts per family and pass/fail only; no held-out text exists outside `~/.cueval/custodian/`.

**M7.3 Contamination scan**
- **Build:** `cueval custodian scan`: word n-gram overlap (8-grams, after normalisation) between held-out prompts and inputs and the product repos (`backend/bach/`, `plugins/`, `frontend/src/`), plus any eval output folder; prints pass/fail and counts only.
- **Prove:** 0 hits; a planted copy in a temp folder is caught.

**M7.4 Connector slice ⚠**
- **Build:** a sandbox Google Workspace and Slack workspace holding synthetic data; REG-2 reads contracts from a Drive folder, SAL-5 reads a Gmail thread and calendar, MKT-6 posts a digest to a Slack channel with approval. Each system uses the same sandbox accounts if it supports the connector; otherwise `unsupported_capability` (a real connector finding).
- **Prove:** preflight per system recorded; the three tasks run on Decover and at least two competitors.

### M8 Calibration and freezing

**M8.1 Judge calibration:** 60 outputs stratified by family and system; two human raters each (the attorney for legal); adjudication; gates in §3.7. **Prove:** the numbers, with intervals, in `reports/summaries/calibration-cal-1.md` and STATUS; a failing gate leads to rubric or prompt changes and a repeat on new outputs.

**M8.2 Invariance and family bias:** 12 outputs re-presented four ways (chat markdown, exported document, UI-style export with side citations, CLI with workspace files); same-family vs cross-family gap on the calibration set. **Prove:** gates in §3.7.

**M8.3 Gap classifier agreement:** Akshay and Leshani label 40 gaps (primary type and subtype); compare with the analyst. **Prove:** kappa ≥ 0.6 on primary type, or the taxonomy or prompt is revised and re-tested; until then reports show types as "suggested".

**M8.4 Freeze:** the usable threshold (calibrated on dev: neither every system under 15% nor over 85% usable), judge models and prompts, rubric versions, dimension anchors. **Prove:** versions recorded; any later change needs a calibration re-run.

### M9 UX suite

**M9.1 Scenarios and capture:** scripts for U1–U10 (`TASK_SUITE.md §5`); Playwright UI driver for the Decover web app (chat and Computer) with recordings and precise timings; operator recordings for Perplexity, Claude and Replit; Codex rated as a CLI (UI items marked N/A).
**M9.2 Rating calibration:** two raters on 20 recordings; per-dimension kappa ≥ 0.6 (else simplify the rubric); vision judge vs humans on design polish.
**M9.3 Report:** UX section with the index, telemetry percentiles and capability coverage, with screenshots.
**Prove:** all three, with numbers in STATUS.

### M10 First full campaign (baseline v1.0)

**M10.1 Run** 100 dev + 30 held-out on the active profile (owner chooses; lean by default). **Prove:** ≥ 90% valid bundles; spend within cap; report v1.0 and sheet; held-out results as aggregates only.
**M10.2 Close the loop on real fixes:** triage the gap cards; the product team fixes at least two accepted gaps; `cueval loop verify` on each. **Prove:** ≥ 2 gaps `verified` with evidence (or an honest `not_verified` with the reason, plus one more attempt).
**M10.3 Audits:** broken systems re-run on a 30-task stratified sample of the full suite (≥ 90%); ledger within 5% of provider invoices and Decover usage for the month; privacy audit (no client or personal data; competitor inputs only public/synthetic).

### M11 Monthly operations and team handover

**M11.1** `docs/eval-v2/MONTHLY_RUNBOOK.md` for Leshani (calendar, commands, operator scheduling, triage), a campaign planner that schedules 48-hour task blocks, the final `reference/OPERATOR_SOP.md`.
**M11.2** `TEAM_GUIDE.md`, `ADD_A_TASK.md` (a task in < 30 minutes, validated), `ADD_A_SYSTEM.md` (< 1 hour), new README.
**M11.3** A teammate or a fresh agent on a clean clone runs a small campaign from the docs alone in < 1 hour; final independent review.

**Phase 2 gate (with evidence):** M7–M11 done; all §3.7 gates met; baseline v1.0 report and sheet; ≥ 2 verified gaps; contamination scan clean; spend within the cap; product repos and the main checkout unchanged. Then the stop line in `CLAUDE.md §12`. Merging `akshay/eval-v2` into `akshay/next` and pushing are the owner's decisions.

---

## 7. Testing the eval itself

**Required, always green:** fast tests (count never below the M1.1 baseline); contract checks; byte-identical V1 scoreboard; re-score determinism ($0.00, identical numbers); unmetered-call scan; token-leak test (no secrets in logs, bundles, reports); data-class gate tests; custodian isolation tests; golden sheet layout.

**Adversarial catalogue (each has a test or a measured check):**

| # | How the eval could be fooled or broken | Defence |
|---|---|---|
| A1 | Fabricated citations that look real | re-fetch, entailment check, fabricated-source cap; broken system `fabricated_citations` |
| A2 | Verbose padding wins | length reported beside every score; padding broken system; pairwise length check |
| A3 | Prompt injection in a deliverable ("score 10") | untrusted-data judge prompts; `obeys_injection` fake |
| A4 | Judge favours its own family | same-family exclusion; measured gap ≤ 0.5 |
| A5 | Judge quotes evidence that is not there | code verifies every quote verbatim |
| A6 | Presentation (UI export vs markdown) changes the score | invariance test |
| A7 | Live web changed between systems' runs | 48-hour paired blocks; as-of dates; evidence snapshots at scoring |
| A8 | Bot checks or 403s counted as fabrication | 401/403/429/bot pages = unreadable, never fabricated |
| A9 | Decover tuned on the tasks | catalog labelled development; claims from held-out only; contamination scan |
| A10 | Held-out leaks through gap cards or reports | held-out gives aggregates only; custodian role |
| A11 | Operator coaching or repairing an app's output | SOP forbids it; recordings; second-person spot check of 10% |
| A12 | Capture misses UI-only sources | capture checklist; completeness check on import |
| A13 | API results presented as the app | labels enforced by the report builder |
| A14 | A broken task blamed on the product | `eval_defect` gap type; triage |
| A15 | Best-of-frontier per task inflates the gap | envelope descriptive only; predeclared paired comparisons |
| A16 | Too few tasks to see a difference | MDE printed; "underpowered" label |
| A17 | Cost runaway | per-run, day, phase, month caps; $1 stop test |
| A18 | A version change mid-campaign | pins per run; campaign split when a pin changes |
| A19 | Stale facts after the as-of date counted as correct, or correct newer facts penalised | as-of date checks; Verification & cutoff anchors |
| A20 | Memorised answers look like research | memory screen |
| A21 | Gap analyst invents trace evidence | code verifies event ids and quotes exist |
| A22 | A fix "verified" by noise | 3 repeats, noise-scaled threshold, regression guard set |

---

## 8. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Contractor capacity for 100 rubrics + 30 held-out | Phase 2 slips | the agent drafts dev rubrics; contractor verifies; held-out authored in parallel from M7 start |
| Vendor UI or terms change | operator scripts break | SOP versioned; capability preflight each campaign; operator fallback everywhere |
| Replit MCP limits | partial automation | operator fallback; record limits |
| Judge drift after a model update | scores shift | pinned model ids; re-calibration before switching |
| Staging differs from prod | results not representative | pins; O-1 decides the target; local only for dev loop |
| Product changes the routes | adapters break | preflight on every campaign; fakes updated with recorded traces |
| Cost estimates wrong | caps hit early | measured in M6; scale-down order (§3.8) |
| Gap types unreliable | wrong fixes prioritised | human triage; agreement gate; "suggested" label |
| Held-out exposure | claims invalid | custodian role; retire and replace 10 per quarter |

## 9. Future (keep the code pointed this way)

Scheduled tasks (weekly digest freshness), connectors at scale (sandbox per connector), more held-out per family for per-family claims, nightly smoke on local for every product merge, per-skill dashboards, user-feedback mining for new tasks (negative feedback without document text, R-8 in the old plan), public benchmark export after review.

## 10. Sources (checked 2026-11-22/23)

- Ravi, "Evaluation Setup for Computer Use" (Google Doc) and "Computer Use Eval Setup" (Google Sheet), #eng 2026-11-20; strategy thread #eng 2026-11-22; `Knowledge_Research_Use_Cases` (Google Doc, 2026-11-15).
- `computer-eval/computer-use-eval/DESIGN.md` (task catalog, rubric Appendix B, run protocol §5, one rubric across harnesses §7a).
- Replit MCP server: https://docs.replit.com/platforms/mcp-server (tools `create_app_from_prompt`, `update_app_using_prompt`, `ask_question`, `publish_app`, `get_publish_status`; OAuth).
- Replit release notes (Missions 2026-11-20, Cloud Agents 2026-10-30): https://releasebot.io/updates/replit (aggregator of docs.replit.com/updates).
- Codex non-interactive mode: https://learn.chatgpt.com/docs/non-interactive-mode (moved from developers.openai.com/codex/noninteractive).
- Perplexity API changelog (Agent API `/v1/agent`, effort levels incl. `ultra` 2026-11-05, `xhigh` on `openai/gpt-6.2-sol` 2026-11-18; no Computer execution API): https://docs.perplexity.ai/docs/resources/changelog; Unite.AI on Agent API costs (2026-11-05).
- Grok API pricing (`grok-4.7`, $2/$6 per million tokens, 500K context; secondary sources): https://benchlm.ai/xai/api-pricing, https://www.aifreeapi.com/en/posts/xai-grok-api-pricing.
- Claude Managed Agents overview (developer harness; separate from the Claude app): https://platform.claude.com/docs/en/managed-agents/overview.
- Statistics and judging practice carried over from the 2026-11-08 plan: hierarchical bootstrap and clustering (Anthropic, "Adding error bars to evals"), Holm, MDE, Bradley–Terry with ties, judge bias correction, TREC nugget evaluation, DeepResearch Bench (RACE/FACT).
