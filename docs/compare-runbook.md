# Block 1 runbook: comparing final reports across products

Status on 2026-11-28: the grader, runner, Decover adapter and browser driver pass their offline tests.
Nothing here has been run against a live product or on a VM yet. Expect the first live run of each product to need selector fixes.

## What runs where

| Product | System id | How it is run | Needs |
|---|---|---|---|
| Decover Computer | `decover-computer` | its run API on staging | `DECOVER_BASE_URL`, `DECOVER_TOKEN` |
| ChatGPT | `chatgpt` | Chrome on the eval VM | a signed-in session on the VM |
| Claude (web) | `claude` | Chrome on the eval VM | a signed-in session on the VM |
| Perplexity | `perplexity-computer` | Chrome on the eval VM | a signed-in session on the VM |

ChatGPT and Claude answer a headless browser with HTTP 403 (checked 2026-11-28), so the VM runs the regular Chrome on a virtual screen.

## One-time setup on the VM

1. `sudo bash deploy/vm-setup.sh`, then `cueval-screen` and `export DISPLAY=:99`.
2. Open the screen from your laptop through a tunnel to the VM's `localhost:5900` (it is not exposed publicly).
3. For each browser product, in `systems/<id>.yaml`: set `model_routing` to the mode you are testing, and add the clicks that select it to `pre_steps`.
4. `cueval browser-login --system <id>`: sign in by hand in the window with the dedicated eval account. Only the session is saved, in `~/.cueval/auth/`, outside the repo. Sign in on the VM itself, so the session belongs to that machine's address.
5. Fill the `SET_ME` selectors from the live page (`final_message`, `busy`, `stop`), then `cueval preflight --system <id> --live`.
6. Export `OPENROUTER_API_KEY` (judge), `DECOVER_BASE_URL` and `DECOVER_TOKEN`. Keep them in the shell or a secret store, never in the repo.

## Each comparison

```
cueval compare all --task ca-rear-end-01 --system decover-computer,chatgpt,claude,perplexity-computer
```

This runs every product `runs_per_product` times in a shuffled order each round, grades each report, prints the scorecard
and writes it to `runs/compare/<task>/scorecard.md`. Steps can be run alone: `compare run`, `compare grade`, `compare scorecard`.
A report made by hand goes in `runs/compare/<task>/<product>/<run>/report.md` and is graded the same way.

## What to check after the first live run of a product

- `raw/cutoff.png` and `raw/final_message.html` in the run folder: is the captured block the whole report and nothing else?
- `report.md`: are the citations links? A product that shows citation chips has them converted to links by the driver.
- `run.json`: `state`, `seconds`, and any `deviations` (a prompt that did not read back exactly, a scripted reply that was sent).
- A run marked `evaluator_invalid` (expired login, stale selector) is our failure and is left out of the scorecard.

## Known limits

- Consumer terms of these products restrict automated use. Use dedicated accounts and accept that one may be suspended.
- A research mode that puts its report in a side panel or a downloadable file needs `final_message` (or `download_links`) pointed at it.
- Subscription products report no cost per run; the scorecard shows time only for them.
- One judge model (`openai/gpt-6-luna`) grades everything for now.
