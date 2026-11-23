# STATUS — Decover Eval

**Phase:** 1 — in progress · **Next item:** CP1 owner checkpoint: wait for "approved, continue", then M3.1 (task schema v3 and migration) · **Active profile:** lean · **Session:** 2026-11-23 (started 01:16 IST), M1.1–M2.8 and the CP1 review fixes, state: stopped at CP1
**Worktree:** `computer-eval/wt-eval` · **Branch:** `akshay/eval-v2` (from `akshay/next` @ `1476495`, created 2026-11-23; never pushed) · **Venv:** `wt-eval/.venv` (Python 3.14.4, editable install; pydantic 2.14.4, pytest 9.2.0, playwright 1.65.2)

**Baselines recorded at planning (2026-11-23):**

| Repo | Branch | HEAD | State |
|---|---|---|---|
| `computer-eval/computer-use-eval` (main checkout, must never change) | `akshay/next` | `1476495` | clean |
| `backend` | `akshay/next` | `318d935a2` | clean |
| `frontend` | `akshay/next` | `f65bfa06` | clean |
| `plugins` | `akshay/next` | `8041da0` | clean |

*At CP1 (2026-11-23): backend `d01986092`, frontend `53a0aefd` (both moved by other sessions; the eval only reads them), plugins `8041da0`, main eval checkout `1476495` with `status --short` empty.*

Legacy fast-test count: **109 passed, 19 deselected** (`pytest -m "not browser"`, wt-eval at the branch point `1476495`, 2026-11-23, 38 s). Browser suite: 19 passed.

Legacy data: frozen read-only snapshot `~/.cueval/data/legacy/` (238 runs, 2,604 files, manifest sha256 `98c802642650bf16…`; the 55 runs on legacy held-out ids skipped by name, never opened). Golden V1 scoreboards: `~/.cueval/data/legacy-golden/SHA256SUMS` (14; e.g. `decover-computer-local` `b926332488e02ed6…`); 4 systems checked byte-equal to the main checkout's own output.

---

## Milestones

| Item | State | Evidence |
|---|---|---|
| M1.1 Worktree, baseline, inventory | done | `e3bc807`. Baseline 109 passed/19 deselected → now 115 passed (6 new: `tests/test_home.py`), browser 19 passed; `compileall` ok; `harness.__file__` = `wt-eval/harness/__init__.py`; main checkout `1476495`, `status --short` empty; 14/14 golden scoreboards match. Added `CUEVAL_HOME` + `cueval paths`, `live` marker, `packages.find`, lazy browser probe (fast suite 38 s → 25 s), `.gitignore` additions, `docs/eval-v2/INVENTORY.md`. $0 |
| M1.2 Contracts as code | done | `dd1bc4f`. 166 passed (51 new in `tests/test_contracts.py`: legacy hashes of 108 tasks/108 rubrics/12 systems equal the branch point's; schema_version 1–3 accepted, 0/4 rejected; bad values rejected on every new model), 19 browser deselected; `cueval contracts check` passed: 108 tasks, 12 systems, 232 legacy runs + 196 scores load, V1 scoreboard 14/14 byte-identical; `schemas/*.json` additive only (no field removed or newly required). Plan changes logged in CONTRACTS (ScoreV3 separate record; Cost tokens `{input, output, cached, reasoning}`; extra pins; `App (MCP)` label). $0 |
| M1.3 Meter, ledger, budget profiles | done | `4bcfc13`. Tree exported and tested alone: 196 passed; contracts check passed (incl. new unmetered-call scan: 0 findings). Fake $1 campaign stops at ≤ $1.00 (sequential and 4 threads); each cap (day, phase1, month-in-monthly, key_week, campaign, run) refuses with its name; key redaction tested with an echoing fake. **Live:** `cueval budget selftest --cap 1.0 --model x-ai/grok-4.7` → 20 calls, 4 threads, recorded **$0.9227** ≤ $1.10, all 4 threads stopped by the campaign cap, 0 errors, 0 holds left (campaign `budget-stop-live-20261122T202357Z`). The first live attempt found a bug (model id missing from the request body; 4× HTTP 400, $0) → fixed: the meter writes the model into the body and refuses a body naming a different model than the one priced. Measured: Grok billed 1,272 prompt tokens for a ~250-byte request and up to 8,925 output tokens against max_tokens 8,000 → the bound now adds 4,000 provider-side prompt tokens and keeps 2× output for OpenRouter/Google. Legacy `cueval budget` output byte-identical. Spend $0.92. *Note (CP1 review): the `4bcfc13` commit message was written before the live selftest; the live result above came after it.* |
| M1.4 Data classes, pins, custodian skeleton | done | `902b238`. Tree exported and tested alone: 214 passed, 19 browser deselected; contracts check passed. Data-class gate in `runner.run_live` (v2 pairs only; never waived): 6 cases tested incl. `decover_only`→competitor refused, missing class refused, refused before any run dir exists. Pins in `run.json` + `bundle/pins.json` for v2 runs (legacy run.json unchanged, tested); `routing_as_expected` verdict; local backend commit via read-only git. Custodian: pyrage 1.4.0 (age format), role gate before any prompt, store 700, ciphertext only, passphrase-protected identity, seal hashes, hash-chained access log; synthetic canary sealed/opened by the custodian, normal role cannot list/print/run it (8 tests). $0 |
| M1.5 Fakes and recorded bundles | done | `03cf263`. Tree exported and tested alone: 286 passed. `tests/fakes/decover.py` (chat stream + Computer runs, shapes cited to backend file:line; modes ok/slow/drop/error/usage_gate/over_budget/busy_503/too_many_runs/question; 18 tests), `tests/fakes/mcp.py` (Replit + Perplexity Computer MCP, both MCP protocol eras, OAuth 401 metadata; modes ok/slow/error/drop/unauthorized), `tests/fakes/codex_cli.py` (documented JSONL + usage; ok/app/slow/error/no_usage) (40 tests), 12 recorded public bundles (557 KB, hashed, scanned clean), fake judges fabricated/invalid_json/obeys_injection. Fakes built by 2 subagents to a written brief, reviewed here. **Slip:** the staged-file check crashed on an artifact name with spaces and I had piped it into `head`, so the commit went ahead without it; fixed in M2.1 (NUL-separated names, tested) and the whole committed tree re-scanned: 364 files, 0 findings. $0 |
| M2.1 Targets and sign-in ⚠ | blocked (B-1: built and tested; the stage live check is still open) | `26fae91`. 295 passed (tree alone). `config/targets.yaml`, `cueval decover login` (device code → a person approves → tokens in `~/.cueval/auth/`, 600/700), rotating refresh once under a lock (8 parallel callers → 1 refresh, tested), spent token → clear re-login message, `cueval targets check` read-only; token-leak tests. **Live local:** `cueval targets check --target local` → skills `24201aa3ac7bba0a`, 79 skills offered, Computer capabilities listed. **Stage:** blocked on owner sign-in (Blockers B-1). $0 |
| M2.2 decover-computer-web / desktop | blocked (B-1: built; 3 local desktop runs done; the 3 stage web runs are still open) | `9249d4c`. 308 passed (tree alone). Web surface sends exactly the 4 web features + matter only (tested); desktop local-only until R-8; 503/429 bounded retries; per-run cap via usage polling (tested: over_budget → cancelled, budget_exhausted); cost = billed `usageTotals.costUsd` when complete (measured) else estimate; pins. **Live local (backend `d01986092`):** DC-LOC-AGREEMENTS completed $0.133 (estimate $0.138), DC-LOC-INVOICES $0.197 ($0.187), DC-FOMC $0.730 ($0.713) — all measured, 0 uncosted calls, routing Opus 5.5 / Haiku 5.5 / GPT-4.1-mini as expected; runs in `~/.cueval/data/runs-m2/`. Limitation: desktop folder runs (eval-run.ts) are capped by time, not mid-run by cost (the run id arrives only at the end). *CP1 review: these runs used the code at `9249d4c` and DC tasks whose `data_class` the scratch driver set in memory (DC-LOC-* synthetic fixtures, DC-FOMC public web); `scripts/live_smoke.py` (`fea7aa9`) now reproduces them, dry run by default. Parallel searches are not in the billed figure (F5): DC-FOMC made 2 searches, so its ledger entry was corrected $0.7302 → $0.7402 (estimated).* Spend $1.07 |
| M2.3 decover-chat | blocked (B-1: built; the 3 live stage turns are still open) | `6781f73`. 319 passed (tree alone). Chat adapter: matterId (task matter, else targets `matters.web`; none → evaluator_invalid), real envelopes, superseded narration dropped, final_answer authoritative, drop → re-attach with Last-Event-Id, cap → draft + cancel, 402/429 → budget stop, pins (11 tests on the fake). *CP1 review (F7): a turn that ran is charged the PLAN §3.8 unit estimate ($1, `prices.yaml external.decover_chat_turn`, basis estimated) so the caps count it, until R-2 gives a real figure.* $0 |
| M2.4 codex-cli ⚠ | done | `76703a2`. 326 passed (tree alone). CLI 0.171.0 pinned in `wt-eval/.tools`; model `gpt-6.2-sol` = catalog priority 1 for API-key users (`codex debug models`, $0); `-c web_search="live"`; fresh CODEX_HOME; child env holds only CODEX_API_KEY (tested on a fake executable that records key presence, never values). **Live:** DC-FOMC research completed 0.8 min, federalreserve.gov, $0.12; app build wrote `calculator.html`, $0.12 (estimated). *CP1 review (F1, P1): the Codex cost counted cached and cache-write tokens twice and left out web searches; fixed in `f547568` and both ledger entries corrected with `Meter.correct`: DC-FOMC $0.1208 → $0.2344 (16 searches at $0.01), M24-APP $0.1226 → $0.0873.* Spend $0.32 |
| M2.5 replit-agent ⚠ (+ M2.5b Perplexity MCP probe) | blocked (B-2: built and tested on fakes; the 2 live Replit runs and the Perplexity parity run are still open) | `efa9b12`. 401 passed (tree alone). Stdlib MCP client (both protocol eras, bounded, token never in messages), OAuth sign-in (`cueval mcp login`: RFC 9728/8414/7591, PKCE S256, loopback), Replit adapter (app_stack mapping, bounded polling with method recorded, publish + page capture, inputs → stop before spending, file deliverables → operator step), Perplexity Computer MCP probe (`message` + mode, timeout → read_thread polling, assets), credits basis in the ledger; 54 tests. Not yet confirmed live: vendors' reply fields, dynamic client registration. Replit has no cancel tool (credits continue after the cap) — recorded in SYSTEMS §2 as a plan change. **Perplexity terms read (M2.5b):** the ToS (2026-01-23) forbid bots and automated queries without written permission and allow personal, non-commercial use only; the AUP bars competitive use without written permission; nothing exempts the official MCP server (Decisions, Vendor-permission log). No live Perplexity call was made. $0 |
| M2.6 API references | done | `1ebed0a`. 328 passed (tree alone). `claude-api` = claude-opus-5-5 (effort high, web tools 20260209; Fable 5.2 not chosen: 2× price vs the $15 cap, plan says newest Opus; no refusal fallbacks so the column measures one model), `openai-api` = gpt-6.2-astra; v2 runs report the metered cost. **Live smoke:** claude-api 61 s, 6 searches, $0.53; openai-api 12 s, 2 searches, $0.17. perplexity-agent-api not built (no key, O-6). Spend $0.70 |
| M2.7 Operator v2 | blocked (owner: built; the operator dry runs on Perplexity Computer and Claude Cowork are still open) | `9c07279`. 360 passed incl. browser (tree alone). `cueval operator pack|import|qualify`: exact-prompt packs with hashed inputs and scripted replies; strict import listing every missing piece (recording, final message, sources, screenshot, times in order, uploaded = inputs); bundle + `ux.json` (±2 s) + settings_observed + pins; slow replies/off-script actions → deviations; six practice packs. `vendors/permissions.yaml` (empty) + browser adapter refuses competitor apps without a recorded permission (Decover's own UI allowed). `claude-cowork`/`perplexity-computer` converted to v2 operator manifests (no stored runs). 13 new tests. $0 |
| M2.8 Preflight and capability matrix | blocked (B-1, B-2, operator dry runs: built; rows fill in as those land) | `ab2f57a`. 347 passed (tree alone). `config/ux_capabilities.yaml` (7 facts + 12 UX checks), rows in `~/.cueval/data/matrix/` (every item answered with evidence or unknown with a reason, validated), `cueval systems preflight|matrix`. Rows from evidence: codex-cli (live web, workspace files, cancel at cap; UI items n/a as a CLI), claude-api/openai-api (n/a UI, text only), decover-computer-desktop (live web, folder input, exports; UI items → M9 UI driver); others unknown with reasons (B-1, B-2, CP1 dry runs). 6 new tests. *CP1 review (F14): cells shown only on fakes are marked `evidence_kind: fake`, render as "(fake only)" and do not count as coverage (codex-cli cancellation and stop, decover-computer-desktop cancellation).* $0 |
| **CP1 owner checkpoint** | working (waiting for the owner) | Fresh reviewer (`prompts/REVIEW.md`, target CP1): 0 P0, 2 P1, 13 P2/P3. P1 F1 (Codex cost double-counted cached tokens, missed searches) and F2 (routing passed with no writer model) fixed in `f547568` (406 passed, tree alone). P2/P3 F3–F15 fixed in `fea7aa9` (438 passed, tree alone; contracts check passed; V1 scoreboard 14/14 byte-identical) plus doc and STATUS corrections. Ledger $3.0150 of $1,200 |
| M3.1 Task schema v3 and migration | todo | |
| M3.2 Launch task specs (26) | todo | |
| M3.3 Pilot input bundles ⚠ | todo | |
| M3.4 Pilot rubrics and sign-off | todo | |
| M3.5 Memory screen | todo | |
| M4.1 Deterministic validators | todo | |
| M4.2 Checklist judge | todo | |
| M4.3 Judge panel: Grok + Gemini | todo | |
| M4.4 Five dimensions, Overall, caps, usable | todo | |
| M4.5 Citations, locators, open-set | todo | |
| M4.6 Pairwise | todo | |
| M4.7 Oracle, broken systems, canary | todo | |
| M5.1 Gap analyst | todo | |
| M5.2 Gap cards, triage, ticket drafts | todo | |
| M5.3 Verify and tracker | todo | |
| M5.4 Frontier Report and Ravi's sheet | todo | |
| M6.1–M6.5 Pilot campaign, calibration, costs, review | todo | |
| **Phase 1 gate** | todo | |
| M7.1–M7.4 Full suite, held-out, scan, connectors | todo | |
| M8.1–M8.4 Calibration and freeze | todo | |
| M9.1–M9.3 UX suite | todo | |
| M10.1–M10.3 First full campaign, real fixes, audits | todo | |
| M11.1–M11.3 Monthly operations and handover | todo | |
| **Phase 2 gate** | todo | |

States: `todo`, `working`, `blocked`, `done`. Evidence: commands, test counts, costs, file paths.

---

## Decisions (agent decisions at ⚠ points and elsewhere; owner decisions are in DECISIONS.md)

| Date | Item | Question | Evidence checked | Decision | Why |
|---|---|---|---|---|---|
| 2026-11-23 | all | Which spend limit governs the eval build: the 2026-11-02 "~$10 more" rule (Decover Computer memory) or D-04's caps? | Owner asked in session (AskUserQuestion) | **Owner: the plan's caps apply** (lean Phase 1 $1,200, per-run/day guards, dry-run first, `--yes` above $25). The ~$10 rule stays scoped to Decover Computer product work | owner decision |
| 2026-11-23 | M2.5 | Perplexity has an official Computer MCP server (`https://www.perplexity.ai/rest/computer/mcp`, OAuth, `call_perplexity_computer`, `read_thread`, `list_thread_assets`, `create_asset_download`; docs.perplexity.ai/docs/getting-started/integrations/computer-mcp-server, read 2026-11-23). D-05 says operators. | Vendor docs | **Owner: prove it in M2 (M2.5b)**: build the MCP adapter, read Perplexity's terms, one capped MCP run beside an operator run of the same task; the owner decides at CP1 whether MCP becomes the scored route. D-05 unchanged until then | owner decision |
| 2026-11-23 | LC-2 | Does a device-login (plugin) token serve chat and Computer? | `common/utils/fastapi/auth.py:807-866` (`authenticate_plugin`: signature, issuer, expiry; no `aud`/scope check); `/agent/stream` and `GET /skills` are plain `AuthRequired` (`agent_routes.py:1800-1806`, `skills_routes.py`); `computer_routes.py:127-132,159-192`: a `decover-computer` token → DESKTOP (no feature stripping, no per-pod web cap; WEB requires a Cognito session + `computerWeb`) | Plugin token is used for every remote run. `decover-computer-web` API runs send exactly the four web features (`frontend/src/data/api/computer.ts:18-23`) + the matter source: same runtime as a browser run, minus the per-pod cap. Prove live with read-only calls in M2.1 | code evidence; live check still due |
| 2026-11-23 | M2.1 | Token handling | `device_auth_routes.py:117-125,307,434`; `settings.py:442-447,466-473`: access 3600 s, refresh 30 days **rotating on every use**; device code 600 s, poll 5 s; staff MFA at approval | One refresher per target under a file lock, atomic 0600 writes; re-login at each campaign start. The headless `/desktop/password` route exists but is not used (it would store a password; device login keeps a person in the loop) | correctness, safety |
| 2026-11-23 | M2.4 ⚠ LC-4 | How does the current Codex CLI enable live web search? | Local `codex exec --help` (0.142.4): no `--search` on `exec`; docs learn.chatgpt.com/docs/non-interactive-mode and …/config-file/config-basic (read 2026-11-23): `web_search = "live"`; npm newest 0.171.0 (2026-11-20) | `-c web_search="live"`; pin the newest CLI installed under `wt-eval/.tools/` (gitignored), not globally; fresh `CODEX_HOME` per run; `CODEX_API_KEY` inline in the subprocess env only | vendor docs |
| 2026-11-23 | M2.5 ⚠ LC-3 | Replit MCP surface | docs.replit.com/platforms/mcp-server (read 2026-11-23) + unauthenticated probe (401, `WWW-Authenticate` → `replit.com/oidc`, scopes `apps:read apps:write offline_access`) | 8 tools confirmed; `app_stack` has 9 values; no build-status, file-read, upload or export tool. Use the official `mcp` Python SDK with OAuth/PKCE; completion method to be proven with one capped run | vendor docs |
| 2026-11-23 | M1.4 ⚠ LC-16 | Encryption at rest without `age` installed | `age` absent; `brew install` is outside the write scope; pyrage 1.4.0 (2026-08-23, pypi.org/project/pyrage) supports age X25519 recipients and passphrases | `pyrage` in the wt-eval venv; files stay age-format (the custodian can use `age` on their own machine); identity passphrase-protected, entered at run time | write scope + format compatibility |
| 2026-11-23 | M2.5/M2.5b | MCP protocol and Perplexity Computer MCP details | modelcontextprotocol.io spec 2026-07-28 (stateless: no initialize/session; version in `params._meta` + headers; `server/discover`) vs 2025-11-25 (initialize + `Mcp-Session-Id`); docs.perplexity.ai computer-mcp-server (read 2026-11-23): prompt param is `message`; `mode` and `model` exclusive; `effort` needs `model`; 12 tools; a call returns `event: timeout` after ~2 min without the Tasks extension; completion in `web_state.task_status`; Codex `turn.completed.usage` also has `cache_write_input_tokens` | MCP client must support both protocol eras (fake does); Perplexity adapter polls `read_thread` after a timeout event | vendor docs (subagent research, reviewed) |
| 2026-11-23 | M2.2 | Where Decover Computer's cost is | `bach/computer/runtime/gateway.py` _usage_of/add_usage: GET run → `checkpoint.usageTotals.costUsd` (OpenRouter billed, summed) + `uncostedCalls`; usage route has tokens only (`computer_usage_controller.py` TokenSplit: inputTokens uncached; outputTokens includes reasoning) | cost = billed `costUsd` when every call is costed (`basis: measured`); else tokens × writer-model price (`estimated`); the per-run cap guard prices tokens at the dearest model seen or expected (can only stop early); both figures kept for M6.4 | measured beats estimated |
| 2026-11-23 | all | Backend moved during the session | `git -C backend` HEAD `318d935a2` → `d01986092` (connectors/plugins commits by other sessions); status clean | not the eval's doing (the eval only reads backend); every run pins the backend commit; baseline row kept as recorded at planning | evidence |
| 2026-11-23 | M2.5 | MCP client: official `mcp` SDK (PLAN wording) or stdlib? | `mcp` 2.3.0 wheel metadata: requires anyio, httpx2, starlette, sse-starlette, opentelemetry-api, pyjwt[crypto], pywin32, python-multipart, jsonschema; MCP spec 2026-07-28 changed the transport (stateless) vs 2025-11-25 | stdlib client (~470 lines) supporting both eras, tested on the fake in both; OAuth per RFC 9728/8414/7591/7636/8707/8252 | far smaller dependency surface, same small-module style as the Decover adapters, both protocol eras covered; PLAN M2.5 changed accordingly |
| 2026-11-23 | M4.3 / M8 | Claude as a judge (calibration only, D-03) | Claude API reference (claude-api skill, cached 2026-11-03): Opus 5.5 rejects `temperature`/`top_p`/`top_k` with a 400; `judges.yaml` anthropic-judge sends `temperature: 0` | when Claude judges in calibration, send no sampling parameters (effort only); fix in M4.3 with the panel config | would fail every call otherwise |
| 2026-11-23 | M4.3 | Judge model ids | openrouter.ai/api/v1/models (2026-11-23): `x-ai/grok-4.7` ($2/$6, 500K) exists; `google/gemini-3.1-pro-preview` exists but Gemini 4 (`gemini-4-argon`, `gemini-4-carbon`) is newer, GA status not stated | Grok as planned; choose the strongest GA Gemini at M4.3 with evidence | vendor listing |
| 2026-11-23 | M2.6 | API reference models | platform.claude.com models overview; developers.openai.com/api/docs/models (2026-11-23): `claude-fable-5-2` ($8/$40) above `claude-opus-5-5`; OpenAI flagship `gpt-6.2-astra` ($8/$40); `gpt-5.6-sol` gone from OpenAI's page | Re-pin at M2.6 to the most capable GA model with web search; unit costs rise (standard profile only) | vendor docs |
| 2026-11-23 | M2.5b ⚠ | May the Perplexity Computer MCP server be the scored route? | ToS perplexity.ai/hub/legal/terms-of-service (last updated 2026-01-23): §5.2(d) no "automation software (bots)", §5.2(i) no "robot, spider, crawlers, scraper, or other automatic device, process, software or queries", both "unless … you have our written permission"; §5.1 "personal, non-commercial use only"; §5.2(e) no commercial exploitation. AUP …/legal/aup (2025-07-08) §3: no use to "create or make available any products or services competitive with" the Services without "express prior written permission"; no prompt injection or adversarial attacks on the Services. Help-center MCP article covers Perplexity calling out to MCP servers, not its own server; no page exempts the official MCP server. API and Enterprise terms named but not read (read 2026-11-23, subagent, quotes checked against the text) | **Recommendation for the owner at CP1: keep D-05.** Treat MCP like the UI driver: automated, so it needs Perplexity's written permission before it is scored. The adapter stays built and tested on fakes, and is not run live. Operator runs remain the route. Raise the commercial-use clause (it bears on operator runs from a consumer plan too) as Q5 | vendor terms; no live call was made |
| 2026-11-23 | CP1 F3 | How hard is the per-run cap for metered runs? | Reviewer: a run could overshoot by one call's cost; calls with provider-side tools had no bound | Inside a run, a call is refused unless its worst case fits what is left. For provider-side tools that worst case is an estimate: the request bound + `max_uses` (default 20) searches at the search price and 5k result tokens each + 25k tokens per fetch. An unanswered call is charged that estimate. Constants in `meter.py` | the caps must never see less than was spent; the estimate only decides whether the next call is affordable |
| 2026-11-23 | CP1 F6/F7 | Spend that is never reported | Reviewer: a raising adapter recorded nothing; chat recorded $0 | A paid run that raises is charged its unspent reservation (estimated, high); Codex is killed and the Decover run cancelled on any interruption; each chat turn that ran is charged the PLAN §3.8 unit estimate ($1) until R-2 | over-count rather than under-count; every figure is labelled with its basis |
| 2026-11-23 | handover | Akshay is leaving the project and asked to push the plan and the build in a PR for the next owner | Owner's message in session (2026-11-23) | **Owner: push and open a PR.** The plan folder is copied into the eval repo at `decover-eval/`, without `archive/` (superseded briefs). `HANDOVER.md` added. `akshay/eval-v2` pushed, PR opened against `akshay/next` (the branch point, so the PR shows only this work). Agents still never push: this was the owner's explicit request | owner decision; overrides "never push" for this PR only |
| 2026-11-23 | CP1 F8 | What makes a system "Decover" for the data-class gate and UI driving? | Reviewer: both trusted the manifest's own label | Decided by adapter (`decover_api`, `decover_chat`) and host (loopback or `*.decover.ai`); an unknown origin is not Decover; `cueval contracts check` fails a "Decover" label that disagrees | a mislabelled manifest can only receive less data, never more |

## Open questions for the owner

| # | Question | Needed by | Answer |
|---|---|---|---|
| Q1 (O-8) | Where does the held-out custodian run held-out campaigns? Custody on Akshay's Mac is only procedural (whoever controls the machine can read files and memory during a custodian command). **Default/recommendation:** the custodian's own machine (own clone, own eval sign-ins, own judge keys); M1.4 tooling assumes no particular machine | M7.2 | default applies until answered |
| Q2 | Human escalation volume: every split on a binary/critical checklist item goes to a human. At a 5% split rate that is ~300 decisions/month vs ~4 h/month budgeted. **Default:** rule unchanged; the pilot (M6) measures the split rate and hours. Option: a third-family model breaks ties on non-critical items only | M6 | default applies until answered |
| Q3 | Chat cost: not in the stream; per-turn cost is only at `GET /master/api/v1/admin-portal/usage/queries/{turn_id}` (`InternalAdminRequired`, `usage_v2_routes.py:180-193`). **Default:** `basis: unknown` until R-2. Option: an internal `@decoverhq.com` eval identity on stage reads that route (it carries admin-portal rights; not recommended on prod) | M2.3 | default applies until answered |
| Q4 (O-9) | Held-out leak through product observability (see R-9): accept R-9 and the deletion of held-out conversations after capture? | M7.2 | open |
| Q5 | Perplexity at CP1. (a) MCP route: the terms require written permission for automated access, and nothing exempts the official MCP server. **Recommendation:** keep D-05 (operators); ask Perplexity for written permission if MCP is wanted; the adapter stays locked. (b) The consumer terms allow "personal, non-commercial use only" (§5.1), which also bears on operator runs for a company eval; the Enterprise terms (not yet read) may be the right account type. Your call, possibly with counsel | CP1 (before any Perplexity run) | open |

## Blockers

| # | Blocker | What the owner must do | Since |
|---|---|---|---|
| B-1 | Stage runs (M2.1 live check, M2.2 web runs, M2.3 chat runs) need a signed-in eval account on staging | 1) Create the "Decover Eval" org on staging with an eval account (MFA as usual). 2) Create an empty matter "Eval web" in it and send me its id. 3) Run `cd ~/desktop-app-workspace/computer-eval/wt-eval && .venv/bin/cueval decover login --target stage` and approve the code it shows in the browser while signed in as the eval account. | 2026-11-23 |
| B-2 | Replit (M2.5) and Perplexity Computer MCP probe (M2.5b) need the eval accounts and a one-time OAuth sign-in | Buy/assign Replit Pro and Perplexity (plan with Computer) eval accounts; I will run the sign-in command and you approve in the browser. The Perplexity MCP sign-in only if Q5 grants it (Perplexity's terms require written permission for automated access) | 2026-11-23 |

## Owner tasks

| Task | Needed by | State |
|---|---|---|
| Paste `START_PROMPT.md` into a new Claude Code chat | now | done 2026-11-23 |
| Stage: create an empty "Eval web" matter in the Decover Eval org and give its id (chat requires `matterId` on every stream, `agent_routes.py:1989-1996`) | M2.3 / CP1 | todo |
| Dedicated eval API keys (OpenRouter at least; ideally OpenAI and Google too) with their own spend limit. Today judges would use the dev OpenRouter key (~$250/week limit, shared with the Computer slot) | M4.3 (before any campaign) | todo |
| Perplexity: sign in to the Computer MCP server (OAuth) on the eval account, for the M2.5b probe | only if Q5 grants it (written permission) | on hold (Q5) |
| Workspace `CLAUDE.md`: point Decover Eval sessions at `decover-eval/CLAUDE.md`, `PLAN.md`, `STATUS.md` (it still names the archived `01_PROMPT_FOR_NEW_CHAT.md` / `06_RULES.md`; outside the eval's write scope) | any | todo |
| Legacy: 55 runs on legacy DC held-out ids sit in the main checkout's gitignored `runs/` (readable where product agents work); decide whether to move them to the custodian | any | todo |
| Confirm "Bridge accuracy" meaning with Ravi (D-02, LC-1) | M4.4 | todo |
| Answer open decisions O-1…O-7 or accept defaults (`DECISIONS.md`) | M2 | todo |
| Eval accounts: Perplexity (plan with Computer; account type per Q5), Claude Max, Replit Pro | CP1 | todo |
| Operator dry runs: `cueval operator qualify` (six practice packs), then one pack each on Perplexity Computer and Claude Cowork (`cueval operator pack` → run → `cueval operator import`) | CP1 (M2.7, M2.8 Prove) | todo |
| Stage: create the "Decover Eval" org with `computerWeb` on, sign in with `cueval decover login --target stage` | CP1 | todo |
| Replit MCP sign-in (OAuth) | CP1 | todo |
| Hire the data contractor and an operator (Hema; Leshani drives) | M3 | todo |
| Contract attorney for legal rubrics | M3.4 | todo |
| Confirm the held-out custodian (O-2: the data contractor, Hema as backup); they create their encryption key | M7.2 | todo |
| Upload pilot matter bundle to the stage eval org | M3.3 | todo |
| Fixture host for synthetic competitor sites (O-3) | M3.3 | todo |
| Vendor permission e-mails (Perplexity, Anthropic) for agent-driven app runs — optional | any | todo |

## Requests to product (eval never edits product code)

| # | Request | Why | State |
|---|---|---|---|
| R-1 | Isolate the Discovery Deep Redis queue per slot (`discovery:deep:*` keys shared; dev configmap has the worker on) | Search `max` cannot run on the Computer slot safely | open |
| R-2 | Per-turn usage (tokens, cost) in the chat stream, or let the eval identity read `GET /master/api/v1/admin-portal/usage/queries/{turn_id}` | cost caps and reporting for `decover-chat` | open |
| R-3 | A version endpoint (backend git sha) on `/health` or Computer bootstrap | pins on stage/prod | open |
| R-4 | `plugins/computer/scripts/fixtures/make_fixtures.py`: Linux font fallback | fixtures build only on macOS | open |
| R-5 | Move the `held_out` rows of `backend/eval/discovery/queries/attorney_queries.jsonl` (12) out of the product repo | held-out material where product agents work (legacy set) | open |
| R-6 | Perplexity API key (and optionally an xAI key) in dev secrets | `perplexity-agent-api` (standard profile); direct Grok | open (O-6) |
| R-7 | Turn on `computerWeb` for the eval org on stage (and prod when O-1 says so) | needed only for UI-driven web runs (M9); API runs use a plugin token, which the server treats as the desktop client (`computer_routes.py:159-182`) | open |
| R-8 | `plugins/computer/scripts/eval-run.ts`: accept a pre-issued sign-in (e.g. `--session-file` written by `cueval decover login`) instead of self-approving with `X-DECOVER-ID` (`eval-run.ts:61,138`) | `decover-computer-desktop` can then run on stage; until then desktop runs are local only, labelled "development" | open |
| R-9 | No LLM tracing for the eval org (or a restricted trace project), and support for deleting eval conversations' traces | held-out prompts and outputs otherwise reach Langfuse (`common/llm/client.py`) and the product DB, where people who tune Decover can read them | open (O-9) |

## Budget log

| Date | Phase | Profile | Spent (ledger) | Cap | Note |
|---|---|---|---|---|---|
| 2026-11-23 | phase1 | lean | $3.0150 total | $1,200 | **CP1 corrections** (append-only, `Meter.correct`): Codex DC-FOMC $0.1208 → $0.2344 and M24-APP $0.1226 → $0.0873 (F1); Decover desktop DC-FOMC $0.7302 → $0.7402 (+2 Parallel searches, F5). `cueval budget status`: phase1 $3.02 of $1,200, day $3.02 of $1,000, OpenRouter key week $1.98 of $150; 0 holds. No live spend during the review fixes |
| 2026-11-23 | phase1 | lean | $0.2434 | $1,200 | M2.4 live Codex ×2 (OpenAI key, estimated; corrected to $0.3217 at CP1) |
| 2026-11-23 | phase1 | lean | $0.7008 | $1,200 | M2.6 live API reference smokes (Claude $0.5337, OpenAI $0.1671; estimated) |
| 2026-11-23 | phase1 | lean | $1.0598 | $1,200 | M2.2 live local desktop runs ×3 (Decover billed cost, measured; dev OpenRouter key via the slot) |
| 2026-11-23 | phase1 | lean | $0.9227 | $1,200 | M1.3 live $1 budget-stop selftest (x-ai/grok-4.7, 20 calls, measured basis); dev OpenRouter key week-to-date $0.92 of the $150 eval cap |

## Vendor-permission log

| Vendor | Requested | Reply | Scope | Recorded in `vendors/permissions.yaml` |
|---|---|---|---|---|
| Perplexity | not yet (terms read 2026-11-23: automated access, including the official Computer MCP server, needs written permission; competitive use needs express written permission) | — | MCP route or UI driver for `perplexity-computer`, if the owner wants either (Q5) | no |
| Anthropic (Claude app) | — | — | — | no |

## Plan changes

| Date | Item | Change | Why |
|---|---|---|---|
| 2026-11-23 | §2.1 chat | chat routes need `matterId`; real events; no usage in stream | `agent_routes.py:1989-1996, 382-527`; `turn_loop.py:1142-1150` |
| 2026-11-23 | §2.1 Computer, skills | usage route has no USD; 429 at > 5 active runs; 93 skill folders; Computer's own skills catalogue pinned via bootstrap | `computer_usage_controller.py:123-149`; `computer_routes.py:611-670`; `registry.py:381-390`; `bach/computer/skills/catalogue.py` |
| 2026-11-23 | §2.3 | catalog rubrics are stubs of 1–6 items, not "only the ledger item" | `tasks/catalog/*.rubric.yaml` |
| 2026-11-23 | §2.5 X5, X11, X12 | Perplexity Computer MCP exists; desktop local-only until R-8; Codex `--search` gone | vendor docs; `eval-run.ts:61,138`; `codex exec --help` |
| 2026-11-23 | LC-16 | product observability exposure (R-9/O-9); custody on a shared Mac (O-8); `pyrage` instead of `age` | `common/llm/client.py`; `age` absent |
| 2026-11-23 | §3.1, SYSTEMS §1 | `decover-computer-desktop`: local only until R-8 | X11 |
| 2026-11-23 | §3.5, M5.3, SCORING §10 | verification baseline run at card acceptance (`loop verify --baseline`) | lean baselines have 1 repeat; pre-fix build usually gone |
| 2026-11-23 | §3.6, SCORING §11 | stratified bootstrap; primary = focus index × 4 apps; practical threshold restored; Holm-level MDE | SCORING's "families → tasks" resampling contradicts §3.6/DESIGN §8; DESIGN §8 required a practical threshold (tightening) |
| 2026-11-23 | §3.8 | API-reference unit costs raised; gap verification (~$310/card) budgeted; weekly per-key cap | decover-computer-v1 STATUS spend; dev OpenRouter key limit |
| 2026-11-23 | M1.1 | `CUEVAL_HOME` + `cueval paths`; legacy snapshot + golden scoreboard; `live` marker; `packages.find`; lazy browser probe | `cli.py:36-40,426`; `pyproject.toml:20-25`; `test_browser_adapter.py:35-48` |
| 2026-11-23 | M1.2, CONTRACTS §1 | additive fields on the models; legacy-stable hashes; v3 records only under `CUEVAL_HOME`; new records in `harness/contracts.py` | `models.py:34`; `runner.py:89` |
| 2026-11-23 | M1.3 | one transport under `meter.py`; Google key in header; OpenRouter `usage.cost` measured | `judges/clients.py:18-26,76`; `api_reference.py:42-52`; `agent_judge.py:132` |
| 2026-11-23 | M1.4 | pins: Computer catalogue, observed effort, model routing (+ exclusion when routing differs) | A14; slot may be on Haiku (decover-computer-v1 STATUS) |
| 2026-11-23 | M1.5 | bundles from public DC dev runs (no catalog runs exist); exclusions | `runs/` contents |
| 2026-11-23 | M2.1, CONTRACTS §11 | stage origin; rotating refresh tokens | `device_auth_routes.py`, `settings.py:466-473` |
| 2026-11-23 | M2.2, M2.3, SYSTEMS §1 | cost basis; 429; matter for chat; event handling | as §2.1 |
| 2026-11-23 | M2.4, SYSTEMS §2 | `-c web_search="live"`; CLI pinned in `.tools/`; fresh `CODEX_HOME` | vendor docs, local help |
| 2026-11-23 | M2.5, M2.5b, SYSTEMS §2 | Replit stacks and OAuth; new Perplexity MCP probe | vendor docs; owner decision |
| 2026-11-23 | M2.6, M3.5, M4.3, SYSTEMS §3 | model re-pins (Fable 5.2, GPT-6.2-astra, Gemini 4); memory-screen family rule | vendor listings |
| 2026-11-23 | M4.3, M4.4, M4.6, SCORING §3 | role judges get family exclusion; numeric anchor bands by code; dimension-range escalation; unparseable ≠ tie | `cli.py:163-167`; `pairwise.py:34`; DESIGN B.7 |
| 2026-11-23 | M5.4, SCORING §13 | Ravi's row order kept | his sheet, read 2026-11-23 |
| 2026-11-23 | M6.2, M6.3, SCORING §12 | split-rate/hours, cross-harness audit, operator effect; recall gate on ≥ 15 positives with Wilson interval | DESIGN §5, §7a.7; 20 outputs cannot support a 0.90 recall gate |
| 2026-11-23 | Phase 1 schedule | M4 built on draft rubrics while sign-offs are pending | human-dependent critical path |
| 2026-11-23 | CONTRACTS §2, TASK_SUITE §1 | live tasks' `as_of` = block start; legacy tasks without data class | fixed "As of 2026-10-27" on live tasks |
| 2026-11-23 | M2.5 | stdlib MCP client + OAuth instead of the `mcp` SDK | SDK pulls a web-server stack; MCP 2026-07-28 is stateless and the client must also speak 2025-11-25 |
| 2026-11-23 | M2.5, SYSTEMS §2 (Replit) | Replit limits found: no build-status, file-read, upload, export or cancel tool; credits keep running after the cap; no credits reported through MCP; reply fields unconfirmed until a live run; page captured only on HTTP 200 | M2.5 Prove; CP1 review F10/F12 |
| 2026-11-23 | M2.5b, SYSTEMS §1 (Perplexity) | Perplexity's terms read: the MCP route is automated use and needs written permission; consumer terms are personal, non-commercial only (Q5) | ToS 2026-01-23 §5.1, §5.2(d)(e)(i); AUP 2025-07-08 §3 |
| 2026-11-23 | M2.3, §3.8 | chat turns are charged the §3.8 unit estimate ($1, basis estimated) until R-2, instead of an unknown $0 | caps must count chat spend (CP1 F7) |
| 2026-11-23 | M1.2 note, CONTRACTS §5.1 and the `hidden_tests` row | PLAN M1.2 note corrected (standalone records are not re-exported from `harness.models`); `hidden_tests` is a list; on `local`, `backend_commit` is the backend checkout's HEAD (`-dirty` when changed) | match the code (CP1 F15) |
| 2026-11-23 | M1.2, CONTRACTS §0/§5/§6/§4/§2 | ScoreV3 is its own record; standalone records in `harness/contracts.py` (no re-export, avoids an import cycle); Cost tokens `{input, output, cached, reasoning}` + `credits`; pins add `computer_skills_catalogue`, `effort_observed`, `routing_as_expected`; label `App (MCP)`; `data_class` type allows `decover_only` (suite check rejects it) | legacy ScoreRecord requires 0–100 fields; `in` is a Python keyword; reasoning tokens reported by Codex and Computer |

## Gap tracker (from M5)

| Card | Type | Impact | Status | Verification |
|---|---|---|---|---|

---

## Handoff log (newest first)

<!-- handoff:insert-below -->

- 2026-11-23 · handover · At Akshay's request, the plan moved into the eval repo (`decover-eval/` on `akshay/eval-v2`, without `archive/`) and the branch was pushed with a PR against `akshay/next` for the next owner. Start with `decover-eval/HANDOVER.md`. Nothing else changed: still at CP1, waiting for "approved, continue"; ledger $3.0150 of $1,200; tests 438 passed. Not in git: `~/.cueval/data/legacy*` (ask Akshay to copy them), the ledger, `runs-m2`, `matrix`; never `auth/` or `custodian/`.

- 2026-11-23 · CP1 reached · A fresh reviewer ran `prompts/REVIEW.md` (target CP1): 0 P0, 2 P1, 13 P2/P3. All fixed. `f547568` (P1: Codex cost and routing writer, 406 passed) and `fea7aa9` (P2/P3: hard per-run cap with server-tool estimates, Anthropic iterations, Parallel searches in Decover cost, spend recorded when a run raises, Codex kill and Decover cancel on interruption, chat unit estimate, Decover decided by adapter and host, run cost/profile/run_id on records and ledger, v3 runs in the data home, `scripts/live_smoke.py`, custodian log head, HTTPS-only MCP, wider unmetered scan, fake-only matrix evidence marked; 438 passed). Each tree was exported and tested alone; contracts check passed; V1 scoreboard 14/14 byte-identical; main checkout `1476495` clean. Ledger corrected (append-only) to $3.0150 of $1,200. Perplexity terms read: the MCP route needs written permission (Q5); no live Perplexity call was made. M2.1/2.2/2.3/2.5/2.7/2.8 are marked blocked on owner actions (B-1, B-2, operator dry runs). **Next:** wait for the owner's "approved, continue", then M3.1. The owner's list is in the CP1 summary: B-1, B-2, Q5, operator dry runs, eval API keys, Q1–Q4, R-8/R-9, and the workspace CLAUDE.md line.

- 2026-11-23 · M1.1–M2.8 built · Plan reviewed against the code and vendors (32 corrections logged in Plan changes; owner chose plan caps and the Perplexity MCP probe). Commits on `akshay/eval-v2`: e3bc807 M1.1, dd1bc4f M1.2, 4bcfc13 M1.3, 902b238 M1.4, 03cf263 M1.5, 26fae91 M2.1, 9249d4c M2.2, 6781f73 M2.3, 76703a2 M2.4, efa9b12 M2.5, 1ebed0a M2.6, 9c07279 M2.7, ab2f57a M2.8 (each tree exported and tested alone). Tests 109 → 401 fast (+19 browser), 0 failures; V1 scoreboard 14/14 byte-identical; main checkout untouched at 1476495. Live spend $2.93 of the $1,200 lean Phase 1 cap (`cueval budget status`): $1 stop selftest $0.92, local desktop runs ×3 $1.06, Codex ×2 $0.24, API reference smokes $0.70. Next: CP1 independent review (running), fix P0/P1, then the CP1 stop line. Owner actions: B-1 (stage org, Eval web matter, `cueval decover login --target stage`), B-2 (Replit + Perplexity eval accounts and `cueval mcp login`), operator dry runs (`cueval operator qualify` / `pack`), dedicated eval API keys, open questions Q1–Q4.

- 2026-11-23 · planning · Plan v3 written from Ravi's eval doc and sheet, the 2026-11-22 strategy thread, the launch use cases and the code at the baselines above. Start with M1.1. Watch the ⚠ items (PLAN §2.6).
