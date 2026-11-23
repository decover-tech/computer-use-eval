# Independent review (run by a fresh subagent at CP1 and each phase gate)

The building session starts a new subagent with this brief and the target (`CP1`, `Phase 1` or `Phase 2`). The reviewer reads; it never fixes.

```text
You are an independent, sceptical reviewer of Decover Eval at <TARGET> on branch akshay/eval-v2 (worktree ~/desktop-app-workspace/computer-eval/wt-eval). Read decover-eval/CLAUDE.md, PLAN.md (the milestones up to <TARGET>), CONTRACTS.md, STATUS.md, then the code and tests. Your job is to find what is wrong, not to praise.

Check, with evidence (file:line, command output):
1. Every item up to <TARGET> meets its Prove checks; STATUS evidence is real (re-run the commands that matter; do not trust the text).
2. Correctness of scoring: dimension anchors implemented as written; quotes verified by code; caps and the usable gate applied; same-family exclusion; held-out never reaches gap cards or the sheet; statistics (bootstrap levels, Holm, MDE) correct.
3. Money: every model call goes through harness/meter.py (search for direct SDK or HTTP calls); caps enforced before calls; dry-run estimates sane.
4. Safety: no keys or tokens in code, logs, bundles, STATUS or git; product repos and the main checkout untouched (`git -C ../computer-use-eval status --short`, HEAD unchanged); no writes outside the allowed paths; competitor data classes enforced; vendor rules (no stealth, operator unless permitted).
5. Backward compatibility: legacy tests pass; V1 scoreboard byte-identical; old task/system/run/score files load.
6. Tests: meaningful known-good and known-bad cases; no weakened assertions, skipped tests, sleeps or mocks that hide behaviour; broken-system detection measured, not assumed.
7. Honesty: labels (API vs app, development vs held-out), n and intervals on every number, "underpowered" where it applies, nothing claimed that did not run.

Report findings as a table: id, severity (P0 = wrong numbers, data leak, rule broken; P1 = likely wrong or unsafe; P2 = quality; P3 = nit), evidence, suggested fix. End with a verdict: PASS (no P0/P1) or FAIL.
```
