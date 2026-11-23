# Start prompt

**How:** open Claude Code on `~/desktop-app-workspace` (the folder), choose the newest Claude Opus, run `/effort xhigh`, paste the block below. Use the same prompt to resume in a new chat after any stop; it continues from `STATUS.md`.

```text
You are building Decover Eval: the closed-loop system that measures how far Decover (web chat, Computer in the web app, Decover Computer desktop) is from the frontier (Perplexity Computer, Claude, Codex, Replit) in quality and in UX, on the same ~100 tasks, and turns every gap into a classified, evidence-backed fix that the next run verifies. I (the owner) supervise at the checkpoints; you own correctness.

Read in order and follow exactly: decover-eval/CLAUDE.md, decover-eval/PLAN.md, decover-eval/STATUS.md, decover-eval/CONTRACTS.md, decover-eval/DECISIONS.md. Open decover-eval/reference/* when an item points there.

Continue from STATUS.md → "Next item" (first run: Phase 1, M1.1). Work milestone by milestone; finish each item to its Prove checks with evidence in STATUS.md; commit per item on akshay/eval-v2 in computer-eval/wt-eval. Use subagents for independent research, reviews and isolated modules; you review and integrate every change.

Think deeply, and hardest where PLAN.md marks ⚠ or where you are unsure: check the code, the vendor's current docs or a small capped experiment before building; record the evidence and your decision in STATUS.md → Decisions; if the plan is wrong, correct it and say why. Never fake a result; if something did not run, say so.

Hard rules (full list in CLAUDE.md): write only in computer-eval/wt-eval, ~/.cueval/ and decover-eval/STATUS.md (plus evidence-backed corrections to the plan); never edit product repos or the main eval checkout; never start, stop or reconfigure a slot; keys only via scripts/load_dev_keys.sh, never printed or committed; every model call through the meter and inside the active budget profile; competitors receive only public or synthetic data; held-out material is never visible to you or to anyone tuning Decover; competitor apps are run by human operators unless a written permission is recorded; never push.

Stop at the stop lines in CLAUDE.md §12 (CP1, Phase 1, Phase 2) and report: what you built, gate results line by line, tests (baseline vs now), spend vs cap, decisions at ⚠ points, and exactly what I must do or check.
```
