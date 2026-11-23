# Decisions

## Decided

| # | Decision | Source, date |
|---|---|---|
| D-01 | Decover Eval measures Decover as a **knowledge-research harness** against **Perplexity Computer, Claude, Codex and Replit**, in quality and UX, on ~100 tasks (legal, marketing, sales, coding + general research), and closes the loop with classified gaps. | Ravi's doc and sheet (2026-11-20), #eng strategy (2026-11-22) |
| D-02 | **Bridge accuracy** = facts, numbers and quotes are correct, and each conclusion follows from the cited evidence. Confirm with Ravi (LC-1); the name lives in one config file. | Owner, 2026-11-23 |
| D-03 | **Judges: Grok + Gemini**, both outside the model families of most tested products; a human settles disagreements; Claude and GPT judge only in calibration studies to measure bias. | Owner, 2026-11-23 |
| D-04 | **Budget is configurable:** `lean` and `standard` profiles, selectable per command; default `lean`. Correctness rules are identical in both; lean is narrower and says its intervals are wider. Caps in PLAN §3.8. | Owner, 2026-11-23 |
| D-05 | **Real apps by human operators** (contractors may be hired). Agents drive a competitor app only with a recorded written permission. Codex (official CLI) and Replit (official MCP server) are automated. | Owner, 2026-11-08 and 2026-11-23 |
| D-06 | A **contract attorney** reviews legal rubrics and critical items (≈ 6 h in Phase 1, ≈ 30 h in Phase 2). | Owner, 2026-11-08 |
| D-07 | **Two phases only:** Phase 1 = first closed loop on a 24-task pilot; Phase 2 = full suite, calibration, first full campaign, monthly routine. One owner checkpoint (CP1) inside Phase 1. | Owner, 2026-11-23 |
| D-08 | **Built by one Claude Opus session at `/effort xhigh`** using subagents for research, reviews and isolated modules; the owner supervises. One worktree `computer-eval/wt-eval`, branch `akshay/eval-v2`. | Owner, 2026-11-23 |
| D-09 | The 74-task catalog is **development data** (public; skills were built from it). Comparative claims come only from 30 fresh **held-out** tasks. | Plan, from code evidence (PLAN §2.4) |
| D-10 | Sheet output reproduces **Ravi's layout exactly** (first tab, columns A–AH) plus detail tabs; HTML report alongside. | Ravi's sheet |

## Open (defaults apply unless the owner says otherwise)

| # | Question | Default | Needed by |
|---|---|---|---|
| O-1 | Where do monthly Decover runs happen? | `stage` eval org for the pilot and first campaigns; `prod` eval org after the owner approves; the local Computer slot only for the development loop and gap verification | M2.1 |
| O-2 | Who is the held-out **custodian**? (Must not be anyone who tunes Decover: Akshay builds Decover Computer; Leshani plans skills and connectors.) | **The data contractor**, with Hema as internal backup | M7.2 (tooling M1.4) |
| O-3 | Where are the synthetic **fixture competitor sites** hosted? (Must be public so every app can open them.) | A GitHub Pages site under the `decover-tech` org, or a subdomain the owner provides; dev fixtures stay up, held-out fixtures are published only during their campaign block | M3.3 |
| O-4 | How does the sheet reach Ravi's Google Sheet? | The eval writes XLSX/CSV; Leshani pastes or uploads it. A Google Drive write is a later option, only with the owner's OK | M5.4 |
| O-5 | Do gap cards become Linear tickets automatically? | No: the eval writes Linear-ready markdown; the owner files tickets (or tells the agent to, explicitly, each time) | M5.2 |
| O-6 | Add a Perplexity API key (and optionally a direct xAI key) to dev secrets? | No key yet: Grok through OpenRouter; `perplexity-agent-api` skipped until a key exists | M2.6 |
| O-7 | Which Decover system fills the sheet's DECOVER columns? | `decover-computer-web` (Computer in the web app); chat and desktop get their own tabs | M5.4 |
