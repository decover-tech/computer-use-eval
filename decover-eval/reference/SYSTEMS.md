# Systems under test

**Rule:** each product runs in the configuration a paying user gets by default for this kind of task on its top individual plan; personal memory, custom instructions and personal connectors off; settings recorded on every run (`settings_observed`). Profiles change how many tasks run, never the configuration. An API is never labelled as the app.

**Model family** (for judge exclusion) = the families of the models that write the deliverable, read from the run's routing where available. Auxiliary models (suggestions, triage) do not count. Unknown or mixed routing → both judges score, and a 20% sample gets a third-family sensitivity score (⚠ LC-13).

## 1. Decover

| Id | Surface | Target | Route | Settings | Family |
|---|---|---|---|---|---|
| `decover-computer-web` | Computer mode in the web app | `stage` (or `prod`, O-1) | `POST /master/api/v1/plugins/computer/runs` + events, answer, artifacts export, `GET …/runs/{id}/usage` | effort `auto`, skill Auto, `web: auto`, web client features only (`render.blocks@1`, `evidence.web@1`, `render.question@1`, `render.suggestions@1`), matter sources for matter tasks | anthropic (verify per run from the `effort` events / `checkpoint.modelAudit`, never the `X-MODEL` header. *Changed 2026-11-23 (staging configmap): writer, workers and QA `anthropic/claude-opus-5.5`; triage `claude-haiku-5.5`; fact-check `anthropic/claude-opus-4.6`; suggestions and OCR `openai/gpt-4.1-mini` (auxiliary)*) |
| `decover-chat` | Chat, Search mode | same target | `POST /master/api/v1/agent/stream` (SSE), cancel, messages | effort `high`, `web_search: true`; matter scope or `file_ids` for matter tasks | anthropic (verify) |
| `decover-computer-desktop` | Decover Computer desktop surface | `stage` (the adapter acts as the device; device-login token is a desktop client) or `local` for the development loop. *Changed 2026-11-23: `local` only until R-8 — desktop runs use `plugins/computer/scripts/eval-run.ts`, which signs in with the local dev identity only* | same Computer routes, plugin client `decover-computer`, desktop features incl. local folders | effort `auto`; tasks with input files, the files granted as a local folder instead of uploaded | as web |
| `decover-computer-web-high` | Computer web | as web | as web | effort `high` (headroom view, standard profile) | as web |
| `decover-chat-deep` | Search `max` → Deep Research | stage/prod only (R-1) | `/master/api/v2/discovery/…` | — | as chat |

**Sign-in.** `local`: the existing dev identity header (only ever against localhost). `stage`/`prod`: device-login (`/master/api/v1/plugins/oauth/device/code`, a person approves once, refresh token in `~/.cueval/auth/`, mode 600). ⚠ LC-2: confirm a plugin token is accepted by the chat stream before relying on it. With a plugin token the server classifies the caller as the desktop client, so `decover-computer-web` API runs send only the web client features and matter sources to reproduce a web run (the only remaining difference is the per-pod web cap); UX runs drive the real web UI with a browser session.

**Matters.** A person uploads each synthetic matter bundle to the eval org on the target through the web app; the matter id goes in `config/targets.yaml`. Never ingest through the Computer slot.

**Pins per run.** Target and origin; backend commit (local: `git rev-parse` of `~/desktop-app-workspace/backend`; remote: from a version endpoint if R-3 lands, else "unknown" + deploy date the owner records); skills catalog `version`; `INDEX_TYPE` (local: opensearch; staging: turbopuffer); effort; skill used; client features; model routing from usage.

**Cost basis.** Computer: `GET …/runs/{id}/usage` (tokens, model calls, searches, pages) priced with `config/prices.yaml`; chat: tokens from `context_usage`, dollars `unknown` until R-2. *Changed 2026-11-23: the usage route has no USD and no per-model split; per-model tokens come from `checkpoint.modelAudit` (`basis: estimated`). Chat: `context_usage` is the context-window size, not billing — chat tokens and dollars are both `unknown` until R-2 (or STATUS Q3).*

**Chat needs a matter.** *Added 2026-11-23:* every chat route requires `matterId` (`agent_routes.py:1989-1996`); non-matter tasks use an empty "Eval web" matter per target (`config/targets.yaml`).

## 2. Frontier apps

### `perplexity-computer` — App (operator)

- **Plan:** the plan that includes Computer (Max at the time of writing; verify). Dedicated eval account; memory off; no personal connectors.
- **How:** human operator from an operator pack (`OPERATOR_SOP.md`). No official API runs Computer (the Perplexity API offers the Agent, Search and Sonar APIs and a Computer usage analytics endpoint only — changelog checked 2026-11-22). The Playwright driver in `harness/adapters/browser.py` stays locked unless a written permission is recorded. *Changed 2026-11-23: Perplexity documents an official **Computer MCP server** (`https://www.perplexity.ai/rest/computer/mcp`, OAuth with a Perplexity account, billed to account credits; tools `call_perplexity_computer` (mode light/standard/high/ultra, model, effort), `read_thread`, `list_thread_assets`, `create_asset_download`; docs.perplexity.ai/docs/getting-started/integrations/computer-mcp-server). The owner chose to prove it in M2.5b (terms check + one capped run beside an operator run) and decide at CP1.* *Changed 2026-11-23 (M2.5b terms check): Perplexity's Terms of Service (perplexity.ai/hub/legal/terms-of-service, last updated 2026-01-23) forbid "automation software (bots)" and "any robot, spider, crawlers, scraper, or other automatic device, process, software or queries" (§5.2(d), (i)) unless Perplexity gives written permission, and permit "personal, non-commercial use only" (§5.1); the AUP (…/legal/aup, 2025-07-08) bars using the Services to "create or make available any products or services competitive with" them without express written permission (§3 item 5) and bars prompt-injection or adversarial attacks on them (§3). No page read exempts the official Computer MCP server. So the MCP route is automated use that needs Perplexity's written permission before it is scored, like the UI driver; the adapter stays built and locked. The commercial-use clause also bears on operator runs from a consumer plan: Enterprise terms (separate document, not yet read) may be the right account type (STATUS Q5).*
- **Record:** plan, mode, models shown, app version, files produced, sources visible in the UI at the cutoff, recording.
- **Family:** multi-model routing (unknown per run) → sensitivity rule.

### `claude-cowork` — App (operator)

- **Plan:** Claude Max, Claude desktop app, **Cowork** (the agentic surface with files and web; DESIGN §4 forbids silently substituting Claude Code or claude.ai Research). One surface for all tasks.
- **How:** human operator. Record model, extended thinking setting, app version, files, sources, recording.
- **Family:** anthropic.

### `codex-cli` — App (CLI), automated

- **How:** `codex exec --json` in a fresh git workspace holding the input files; `--sandbox workspace-write`; `--ephemeral`, `--ignore-user-config`; final message with `-o <file>`; live web search enabled as the current CLI documents (⚠ LC-4: `codex.yaml` used `--search`; confirm with `codex exec --help`. *Changed 2026-11-23: `exec` has no `--search`; use `-c web_search="live"` (docs: learn.chatgpt.com/docs/config-file/config-basic). Pin the newest CLI under `wt-eval/.tools/`; fresh `CODEX_HOME` per run*); `CODEX_API_KEY` set only in the subprocess environment from the OpenAI key in dev secrets. Docs: https://learn.chatgpt.com/docs/non-interactive-mode.
- **Pin:** CLI version (`codex --version`) and model (`-m`), reasoning setting; preflight fails on mismatch.
- **Capture:** JSONL events (`thread.started`, `turn.*`, `item.*` incl. `web_search`, `command_execution`, `file_change`), files created in the workspace as artifacts, usage from `turn.completed`.
- **Family:** openai.

### `replit-agent` — App (MCP + operator), automated where possible

- **How:** Replit's official MCP server `https://mcp.replit.com/server/mcp` (Streamable HTTP, OAuth; a person signs in once). Tools: `create_app_from_prompt` (needs `appDescription` and `app_stack`; *Changed 2026-11-23: 9 stacks — `react_website`, `mobile_app`, `design`, `slides`, `animation`, `data_visualization`, `3d_game`, `document`, `spreadsheet`; OAuth via `replit.com/oidc`, scopes `apps:read apps:write offline_access`*), `update_app_using_prompt`, `ask_question`, `list_apps`, `search_apps`, `resolve_app_by_name`, `publish_app`, `get_publish_status` (publish state and public URL). Docs: https://docs.replit.com/platforms/mcp-server.
- ⚠ LC-3: no documented build-status or file-read tool and operations are asynchronous. Decide completion by the method you prove in M2.5; capture the published URL (crawl, screenshots, saved HTML); for input files or files MCP cannot return, the operator uploads or downloads (zip export) and imports.
- *Changed 2026-11-23 (M2.5 limits found): the server has **no build-status, file-read, upload, export or cancel tool**. Completion is read by bounded polling (`ask_question` with a fixed neutral question, or `get_publish_status`), and the method is recorded per run. Because nothing cancels Agent, **credits keep being spent after the eval's cap**: the run is recorded at the cap (`timed_out` / `budget_exhausted`), and the credit overrun is visible only in the Replit account. Replit reports no credits through MCP, so cost is `basis: credits` with the amount unknown until an operator reads it from the account. The status reply fields the adapter reads (`status`, `appStatus`, `published`, `url`) are the fake's names until the first live run confirms them (B-2). A published page is captured only when it answers HTTP 200.*
- **Plan:** Replit Pro; Agent mode as the default for the account (record Free/Power/Max and Auto routing). Credits recorded as `basis: credits`.
- **Family:** routes between families (Auto; Claude Haiku 5.5 is selectable on Core/Pro) → sensitivity rule.

## 3. API references (standard profile)

| Id | Route | Setting | Family | Notes |
|---|---|---|---|---|
| `claude-api` | Anthropic Messages API, server-side `web_search` and `web_fetch` | newest Opus, effort `high` (re-pin at M2.6) | anthropic | existing `claude-opus-api.yaml`: `claude-opus-5-5`, 20 searches, 20 fetches. *Changed 2026-11-23: `claude-fable-5-2` is now the most capable GA Claude; measured ≈ $6.9/task with web search* |
| `openai-api` | OpenAI Responses API with `web_search` | newest GPT, effort `high` | openai | existing `gpt-api.yaml` pins `gpt-5.6-sol` (stale). *Changed 2026-11-23: OpenAI's flagship is `gpt-6.2-astra`* |
| `perplexity-agent-api` | `POST https://api.perplexity.ai/v1/agent` | effort `xhigh` (`ultra` ≈ $21.71 per task — not used) | openai at xhigh since 2026-11-18 | needs a key in dev secrets (O-6) |

API references take the prompt and today's date only (no files unless the API accepts them; then the same files); they write text, not files, unless the API returns files.

## 4. Capability matrix (preflight, every campaign)

Per system: largest upload accepted (files and MB, measured), file inputs (types), file outputs (types), live web, cancellation, source export, connectors available for the sandbox, plus the 12 UX capability checks (`SCORING.md §9`). A system that cannot take a task's core inputs at all is an access limitation for that slice, reported, not scored zero; once admitted, a missing capability is a scored usability failure.

## 5. Vendor terms

- Codex (official CLI) and Replit (official MCP server) are automated through routes the vendors document.
- Perplexity and Claude apps: human operators. Agents may drive them only after a written permission from the vendor is recorded in `vendors/permissions.yaml` (template in `OWNER_GUIDE.md`); the driver refuses otherwise.
- Never bypass a CAPTCHA or bot check, never add stealth or evasion code, never share or rotate accounts, never enable personal memory or personal connectors. Stop and report when blocked or rate-limited.
- Competitor outputs are scored and stored; never used as prompts, gold or training data.
