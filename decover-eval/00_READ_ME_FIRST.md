# Decover Eval — read me first

> **Handover 2026-11-23:** the project is changing owners. Start with `HANDOVER.md`: where it stands (CP1), setting up on a new machine, and what is not in git.

This folder is everything the build agent and the team need to build and run **Decover Eval**: every month it measures how far Decover (web chat, Computer in the web app, Decover Computer desktop) is from **Perplexity Computer, Claude, Codex and Replit** on the same ~100 tasks, in quality and UX, fills Ravi's sheet, and turns every gap into a fix the next run verifies.

**To start building:** paste `START_PROMPT.md` into Claude Code (newest Opus, `/effort xhigh`), opened on `~/desktop-app-workspace`.

## Files

| File | For | What |
|---|---|---|
| `HANDOVER.md` | the next owner | state at handover, setup on a new machine, what is not in git, first steps |
| `START_PROMPT.md` | the owner | the one prompt to start or resume the build |
| `CLAUDE.md` | agent | how to work: rules, protocol, quality gates, stop lines |
| `PLAN.md` | agent | goal, evidence from the code, design, the two phases with Build/Prove items, tests, risks |
| `CONTRACTS.md` | agent | schemas and interfaces |
| `STATUS.md` | agent + Akshay | live state: next item, evidence, decisions, blockers, budget, handoffs |
| `DECISIONS.md` | Akshay | decided and open decisions (defaults apply) |
| `OWNER_GUIDE.md` | Akshay, Leshani | roles, this week's tasks, monthly routine, how to read the outputs, reply to Ravi |
| `PHASE_CHECKS.md` | Akshay | what to check at CP1, Phase 1 and Phase 2 |
| `reference/TASK_SUITE.md` | agent, contractor | the 100 dev tasks, 30 held-out, 10 UX scenarios, input bundles |
| `reference/SCORING.md` | agent | dimensions and anchors, usable gate, UX rubric, gap taxonomy, statistics, calibration, sheet layout |
| `reference/SYSTEMS.md` | agent | every system: route, settings, sign-in, capture, vendor terms |
| `reference/AUTHORING_GUIDE.md` | contractor, attorney | how to write a task, answer key and checklist |
| `reference/OPERATOR_SOP.md` | operators | how to run a task on Perplexity, Claude and Replit |
| `prompts/CONTINUE.md`, `prompts/REVIEW.md` | agent | resume after a crash; independent reviewer |
| `archive/briefs-2026-11-07/` | — | the earlier planning briefs (00–08); superseded; kept on Akshay's machine, not in the repo |

## In one minute

- **Systems:** Decover `decover-computer-web`, `decover-chat`, `decover-computer-desktop` vs `perplexity-computer` and `claude-cowork` (human operators), `codex-cli` (automated) and `replit-agent` (automated through Replit's MCP server). API references only in the `standard` profile.
- **Tasks:** 74 from Ravi's sheet + 26 for the launch use cases and coding = 100 development tasks; 30 secret held-out tasks for honest claims; 10 UX scenarios.
- **Scores:** Ravi's five (Bridge accuracy, Verdicts & reasoning, Sourcing & locators, Verification & cutoff, Presentation) + Overall, a usable/completion gate, UX index; judges Grok + Gemini calibrated against humans.
- **Loop:** gap analyst → gap cards (skill / harness / connector / UX / eval defect) → triage → fix → `loop verify`.
- **Phases:** Phase 1 = a 24-task pilot with the first filled sheet and gap cards (owner checkpoint CP1 inside); Phase 2 = the full suite, calibration, first full campaign, monthly routine.
- **Budget:** configurable `lean` (default) or `standard`: Phase 1 $1,200 / $2,500, Phase 2 $3,500 / $6,000, monthly ≈ $1,350 / $3,100 (estimates until the pilot measures them).

Note for the workspace `CLAUDE.md`: it still mentions `decover-eval/01_PROMPT_FOR_NEW_CHAT.md`; that brief is now in `archive/briefs-2026-11-07/`. The plan exists; implementation follows `CLAUDE.md`, `PLAN.md` and `STATUS.md` here.
