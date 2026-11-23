# Owner guide (Akshay, with Leshani)

## 1. What you get

Once a month, one command plus a short operator session produces:

- **Ravi's sheet**, filled for every task: five scores and Overall for Decover, Perplexity, Replit, Claude and Codex, plus suggestions and gap type;
- **the Frontier Report**: completion, quality, UX, cost, intervals, and what changed since last month;
- **gap cards**: what to fix in skills, harness, connectors or UX, with evidence and the tasks that prove the fix.

When a fix lands, one command checks it worked.

## 2. Roles

| Who | Does |
|---|---|
| Akshay (until 2026-11-23), then the next owner (`HANDOVER.md`) | owner: starts the build, answers decisions, checks CP1 and the two phase gates, signs in where a person must, accepts gap cards with Leshani |
| Leshani | drives operations: contractor and operator schedule, monthly campaign, triage (never opens held-out material, since she also plans skills and connectors) |
| Hema | hires the data contractor and the operator(s) |
| Data contractor | pins and verifies tasks and answer keys, writes the held-out tasks and is their **custodian** (O-2; Hema as internal backup) (`reference/AUTHORING_GUIDE.md`) |
| Contract attorney | reviews legal answer keys and critical items |
| Operator(s) | run Perplexity Computer, Claude Cowork and the Replit fallback (`reference/OPERATOR_SOP.md`) |
| Ravi | reviews the monthly report; confirms the meaning of "Bridge accuracy" |
| The agent | builds and runs everything else (`START_PROMPT.md`) |

## 3. Start

Open Claude Code on `~/desktop-app-workspace`, choose the newest Opus, `/effort xhigh`, paste the block in `START_PROMPT.md`. It works through Phase 1 and stops at **CP1** (after the systems are connected) and at the **Phase 1 gate**. Each time, run the matching section of `PHASE_CHECKS.md`, then reply "approved, continue".

## 4. This week (≈ 3 hours of your time)

| # | Task | Time | Notes |
|---|---|---|---|
| 1 | Paste the start prompt | 5 min | §3 |
| 2 | Accept or change the open decisions O-1…O-7 | 15 min | `DECISIONS.md` (defaults are reasonable) |
| 3 | Reply to Ravi in the thread | 5 min | draft in §9 |
| 4 | Ask Ravi to confirm "Bridge accuracy" | 2 min | in the same reply |
| 5 | Buy eval accounts: Perplexity (plan with Computer, Max at the time of writing), Claude Max, Replit Pro | 30 min | dedicated eval e-mail per vendor; memory and personal connectors off; note plans in `STATUS.md → Owner tasks` |
| 6 | Ask Hema for a data contractor (≈ 50–70 h in Phase 1) and one operator (≈ 20 h/month) | 15 min | send them `reference/AUTHORING_GUIDE.md` and `reference/OPERATOR_SOP.md` |
| 7 | Line up the contract attorney (≈ 6 h in Phase 1) | 15 min | |
| 8 | Stage: create a "Decover Eval" org with the `computerWeb` flag on (R-7) | 15 min | the agent asks you to sign in with `cueval decover login --target stage` at CP1 |
| 9 | Optional: e-mail Perplexity and Anthropic for written permission to automate their apps for internal benchmarking | 20 min | template in §8; until then operators run them |

## 5. During the build

**Phase 1 (≈ 2–3 weeks):** decisions; at CP1: sign-ins (stage, Replit), one operator dry run per app, review the capability matrix; upload the pilot matter bundle to the stage eval org when the agent asks; give the fixture-site host (O-3); 20 minutes rating 20 outputs with Leshani (M6.3); the Phase 1 checks.

**Phase 2 (≈ 3–5 weeks, set by the contractor's pace):** the contractor (custodian) sets up the encrypted custodian store and writes the 30 held-out tasks there — you never open them; sandbox Google Workspace and Slack accounts for connector tasks (M7.4); ≈ 6 hours of rating for calibration (M8); pick two accepted gap cards for the product team to fix so the loop can be verified (M10.2); the Phase 2 checks.

## 6. Every month after that (Leshani ≈ 4 h, you ≈ 1 h)

1. Day 1: `cueval campaign plan --suite frontier-v1 --profile lean --dry-run` → check the estimate → `campaign run`; operators get their packs.
2. Days 1–3: operators run the apps on the same 48-hour task blocks.
3. Day 4: `cueval score`, `cueval loop analyze`, `cueval report build`, `cueval sheet export`.
4. Day 5: triage gap cards (30 min, Leshani + you); file accepted ones as tickets; share the report and sheet with Ravi.
5. Whenever a fix lands: `cueval loop verify <card>`.

Use `--profile standard` for a release decision or when Ravi wants every task and the API reference columns; it costs about 2–2.5× as much.

## 7. Reading the outputs

- **Overall (avg)**: the mean of the five scores (0–10) after caps; a fabricated source caps it at 4.0.
- **Usable**: the answer could be used today (deliverable present, files work, critical items right, no fabrication, Overall ≥ 7.5). The completion rate is the share of tasks that are usable.
- **Interval**: the range the true difference probably lies in. If it crosses zero, the difference is not proven. "Underpowered" means too few tasks to see a difference that small.
- **Development vs held-out**: Decover may be tuned on development tasks. Only held-out numbers support "we are ahead/behind" claims.
- **Gap type**: Skill (the method), Harness (research and synthesis capability), Connector (access to data), UX (the experience), Eval defect (our task or judge was wrong — fixed by us, not the product team).

**Outside the metered budget:** app subscriptions (≈ $200/month each for Perplexity and Claude top plans, plus Replit Pro), contractor and attorney hours (§2, §4).

## 8. Vendor permission e-mail (template)

> Subject: Permission request — internal benchmarking of <product> with automated UI control
>
> Hello <vendor> team, we are Decover (decoverhq.com). We run an internal monthly benchmark comparing research and knowledge-work assistants on about 100 public or synthetic tasks. We would like written permission to (a) drive <product> with automated UI control on one dedicated paid account, at a low rate (about 100 tasks a month, one at a time), and (b) share aggregate results internally. We do not bypass security checks, do not use personal data, and do not use outputs to train models. Until we hear from you, a person runs these tasks manually. Thank you, Akshay Kumar, Decover.

Record replies in `STATUS.md → Vendor-permission log`; the agent writes `vendors/permissions.yaml` only from a recorded reply.

## 9. Reply to Ravi (paste in the #eng thread)

> Went through the doc and sheet. Plan: we build the eval on top of computer-use-eval so it fills your sheet exactly (five scores + Overall for Decover, Perplexity, Replit, Claude and Codex, plus suggestions and gap type), on ~100 tasks: the 74 in the sheet plus 26 for the launch use cases (regulatory contract review, matter timeline and fact-check, competitive intelligence, prospecting) and coding/artifacts. Codex and Replit run automatically (official CLI and MCP); Perplexity Computer and Claude Cowork are run by a contractor operator. Judges are Grok + Gemini (outside the model families we compete with), calibrated against human ratings. We'll also measure UX (speed, artifacts, control) and add 30 held-out tasks so tuning on the sheet's tasks doesn't fool us. Each gap becomes a card (skill / harness / connector / UX) and we re-run its tasks when the fix lands. Phase 1 = a 24-task pilot with the first filled sheet; Phase 2 = the full ~100 monthly. One question: by "Bridge accuracy" I've assumed "facts and numbers are correct and each conclusion follows from the cited evidence" — right?

## 10. Glossary

- **Task / suite:** one prompt with inputs and an answer key; the suite is the set of tasks run together.
- **Campaign:** one monthly run of the suite across all systems.
- **Operator:** a person who runs a task in a vendor's app exactly as scripted.
- **Judge:** an AI model that scores an answer against the rubric; calibrated against humans.
- **Held-out:** tasks kept secret from everyone who tunes Decover, so results show real ability.
- **Custodian:** the person who holds the held-out tasks and runs their campaigns (the data contractor; Hema as backup) — never anyone who tunes Decover.
- **Profile:** `lean` (cheaper, narrower) or `standard` (every column, more repeats).
- **Gap card:** a group of similar gaps with evidence, a suggested fix and the tasks that should improve.
