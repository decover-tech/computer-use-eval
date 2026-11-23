# Continue after an interruption

Paste this when a session stopped mid-item (crash, context limit, closed laptop). For a normal resume, `START_PROMPT.md` is enough.

```text
Resume Decover Eval. Read decover-eval/CLAUDE.md, then decover-eval/STATUS.md (Next item, the latest handoff, blockers). In computer-eval/wt-eval run `git status` and `git log --oneline -10` and read any uncommitted diff line by line before touching it: decide whether it is finished, salvageable or to be discarded (never discard without recording why in STATUS). Check that ~/.cueval/ledger has no half-recorded campaign (`cueval budget status`, `cueval campaign status` for any campaign marked running) and that no live Decover run is still going (cancel it if it is yours). Re-run the quality gates. Then continue the item to its Prove checks, update STATUS and the handoff log, and follow CLAUDE.md as usual.
```
