# Handover: Decover Eval (2026-11-23)

Akshay built Phases M1–M2 with Claude Code and is handing the project to the next owner. This folder is the plan. The code is in the same branch (`akshay/eval-v2`): `harness/`, `tests/`, `config/`, `systems/`, `scripts/`.

## Where it stands

- **Phase 1, at checkpoint CP1.** M1.1–M2.8 are built, and an independent review found 2 P1 and 13 P2/P3 issues, all fixed.
- **Next step:** check `PHASE_CHECKS.md` (CP1). Then tell the agent "approved, continue" and it starts M3.1 (task schema v3).
- **Tests:** 109 at the branch point, 438 now (plus 19 browser tests), 0 failures. The old (V1) scoreboard output is unchanged byte for byte.
- **Spend:** $3.02 of the $1,200 Phase 1 cap (lean profile).
- **Waiting on people, not code** (details in `STATUS.md` → Blockers, Owner tasks, Open questions):
  - B-1: stage org, eval account, an empty "Eval web" matter, and `cueval decover login --target stage`.
  - B-2: Replit Pro eval account and its sign-in.
  - Q5: Perplexity's terms require written permission for automated access, including their MCP server. The recommendation is to keep human operators for Perplexity.
  - Operator dry runs on Perplexity Computer and Claude Cowork.
  - Dedicated eval API keys.
  - Q1–Q4, and product requests R-8 and R-9.

## Where things are

| What | Where |
|---|---|
| The plan (edit it here and commit it with the code) | `decover-eval/` in this repo. It used to be a folder outside git (`~/desktop-app-workspace/decover-eval/`); this copy is now the source of truth |
| Live state: next item, evidence, decisions, blockers, budget, handoffs | `decover-eval/STATUS.md` |
| Which old modules were reused, extended or replaced | `docs/eval-v2/INVENTORY.md` |
| Live smoke runs behind the M2 checks | `scripts/live_smoke.py` (a dry run unless you pass `--yes`) |
| Data, ledger, sign-ins | `~/.cueval/` on the machine that runs the eval (never in git) |

## Set up on your machine

1. **Workspace.** The plan assumes `~/desktop-app-workspace/` with `backend/`, `frontend/` and `plugins/` (read for reference, never edited by the eval). The eval repo goes under `computer-eval/`: its main checkout in `computer-use-eval/`, and the branch as a worktree in `wt-eval/`. Keep this layout, or update the paths in `CLAUDE.md` §3 and `START_PROMPT.md`.
2. **Branch.** From the eval checkout run `git worktree add ../wt-eval akshay/eval-v2`, or just check out the branch.
3. **Plan path.** Link the plan to where the docs and the workspace `CLAUDE.md` expect it: `ln -s computer-eval/wt-eval/decover-eval ~/desktop-app-workspace/decover-eval`. Then every `decover-eval/…` path in the plan and in `START_PROMPT.md` works unchanged, and edits land in the repo.
4. **Python.** Use Python 3.14 (what the build used):
   ```
   python3.14 -m venv .venv
   .venv/bin/pip install -e '.[dev,office,browser]'
   ```
   Then confirm `python -c "import harness; print(harness.__file__)"` points into your checkout.
5. **Codex CLI.** Pin it inside the worktree: `npm install --prefix .tools @openai/codex@0.171.0`. `.tools/` is gitignored, and preflight fails on any other version.
6. **Keys.** Run `. scripts/load_dev_keys.sh`. It reads `backend/deployments/k8s/dev/secrets/` for that shell only. Never print a key.
7. **Gates** (all must pass before every commit):
   ```
   .venv/bin/pytest -m "not browser and not live" -q
   cueval contracts check
   .venv/bin/python -m compileall -q harness
   ```

## Only on Akshay's Mac (not in git)

- **Legacy snapshot:** `~/.cueval/data/legacy/`, `legacy-root/` and `legacy-golden/` hold the frozen V1 data and the golden scoreboards. Without them, `cueval contracts check` skips the legacy check. Ask Akshay to copy these three folders to you. They contain no held-out runs: the 55 legacy held-out runs were left out. Or re-take them as `docs/eval-v2/INVENTORY.md` describes.
- **History, optional to copy:**
  - `~/.cueval/ledger/` (the $3.02 spent so far);
  - `~/.cueval/data/runs-m2/` (the CP1 live runs);
  - `~/.cueval/data/matrix/` (capability rows).

  If you start without the ledger, add the $3.02 by hand to the budget you track.
- **Never copy `~/.cueval/auth/`** (sign-in tokens) **or `~/.cueval/custodian/`** (held-out material).
- **`decover-eval/archive/`** (the superseded 2026-11-07 briefs) is not in this repo.

## Rules that carry over

- `CLAUDE.md` governs every agent session. Agents commit per item and never push or open PRs; the owner pushes. This PR was pushed at Akshay's explicit request, for the handover.
- **Changing the plan:** edit the item with `Changed <date>: … — …` and log it in `STATUS.md` → Plan changes. Never lower a gate or loosen a rule without the owner, which is now you.
- **Owner decisions** live in `DECISIONS.md` (defaults apply until answered). You check CP1 and the two phase gates (`PHASE_CHECKS.md`).

## Your first steps

1. Read `00_READ_ME_FIRST.md`, then `CLAUDE.md`, `PLAN.md` and `STATUS.md`. In STATUS, read the newest handoff entry, the Blockers and Open questions Q1–Q5.
2. Check CP1 against `PHASE_CHECKS.md`, and decide Q5 (Perplexity).
3. Do the owner tasks: B-1, B-2, the operator dry runs and the eval keys.
4. Open Claude Code on the workspace and paste `START_PROMPT.md`. When it reports CP1, reply "approved, continue" to start M3.1.
