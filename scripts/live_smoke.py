"""Live smoke runs behind the M2 Prove checks (CP1), so the evidence in STATUS can be reproduced.

    python scripts/live_smoke.py m2.2            # dry run: the plan and the most it can reserve
    python scripts/live_smoke.py m2.2 --yes      # spend

m2.2  three decover-computer-desktop runs on the local slot, one at a time (check ``.slot/computer status`` first)
m2.4  two codex-cli runs: one research task, one app build
m2.6  one metered smoke per API reference (claude-api, openai-api)

Every run goes through ``run_live``: the data-class gate, the per-run reservation, the meter and pins all
apply. Runs land in ``~/.cueval/data/runs-m2/`` with a ``<item>-summary.json``. The legacy DC tasks have no
``data_class``; this driver states each one from the task's provenance (DC-LOC-* read synthetic fixture
folders, DC-FOMC is public web research) instead of editing the task files. Scoring is not part of M2.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from harness.cli import ADAPTERS  # noqa: E402
from harness.home import home  # noqa: E402
from harness.models import RunSpec, Task, load_system  # noqa: E402
from harness.runner import find_rubric, load_tasks, run_cap, run_live  # noqa: E402

DC = REPO / "tasks" / "decover"
APP_PROMPT = ("Build a loan amortisation calculator as a single self-contained HTML file named calculator.html: inputs for "
              "principal, annual rate and term in years; a monthly payment and a full amortisation table; no external "
              "libraries; works offline. Put the complete deliverable in your final message. You may also attach files.")
SMOKE_PROMPT = ("What is the statute of limitations for an action on a written contract in New York? Cite the statute "
                "section with a link. State plainly what you could not verify.")


def plan(item: str) -> list[tuple[Task, str, str]]:
    """(task, system id, tier) for each run of ``item``, in order."""
    tasks = load_tasks([DC])
    fomc = tasks["DC-FOMC"].model_copy(update={"data_class": "public"})
    if item == "m2.2":
        return [(tasks["DC-LOC-AGREEMENTS"].model_copy(update={"data_class": "synthetic"}), "decover-computer-desktop", ""),
                (tasks["DC-LOC-INVOICES"].model_copy(update={"data_class": "synthetic"}), "decover-computer-desktop", ""),
                (fomc, "decover-computer-desktop", "")]
    if item == "m2.4":
        app = fomc.model_copy(update={"id": "M24-APP", "type": "A", "prompt": APP_PROMPT, "data_class": "synthetic",
                                      "scope": None, "run": RunSpec(eligible_tiers=["long"], caps_min={"long": 30})})
        return [(fomc, "codex-cli", "long"), (app, "codex-cli", "long")]
    if item == "m2.6":
        smoke = fomc.model_copy(update={"id": "M26-SMOKE", "type": "C", "prompt": SMOKE_PROMPT, "scope": None,
                                        "run": RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5})})
        return [(smoke, "claude-api", "smoke"), (smoke, "openai-api", "smoke")]
    raise SystemExit(f"unknown item {item!r}: m2.2, m2.4 or m2.6")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("item", choices=["m2.2", "m2.4", "m2.6"])
    ap.add_argument("--yes", action="store_true", help="spend (without it: a dry run)")
    a = ap.parse_args(argv)
    runs = plan(a.item)
    rubric = find_rubric(load_tasks([DC])["DC-FOMC"], [DC])  # the runner needs a rubric; M2 does not score
    worst = 0.0
    for task, sid, tier in runs:
        system = load_system(REPO / "systems" / f"{sid}.yaml")
        adapter = ADAPTERS[system.adapter]()
        cap = run_cap(adapter, system) if adapter.spend else 0.0
        worst += cap
        print(f"{task.id:<20} {sid:<26} tier={tier or task.run.eligible_tiers[-1]:<8} class={task.data_class:<10} reserves ${cap:.2f}")
    print(f"{len(runs)} runs, one at a time; at most ${worst:.2f} reserved in total")
    if not a.yes:
        print("dry run: nothing spent (add --yes to run)")
        return 0
    out, runs_dir = [], home().data / "runs-m2"
    for task, sid, tier in runs:
        system = load_system(REPO / "systems" / f"{sid}.yaml")
        t0 = time.monotonic()
        rec = run_live(task, rubric, system, ADAPTERS[system.adapter](), tier or task.run.eligible_tiers[-1], 1, runs_dir,
                       REPO / "tasks", allow_draft=True, allow_unverified=True)
        row = {"task": task.id, "system": sid, "run_id": rec.run_id, "state": rec.terminal_state,
               "reason": rec.terminal_reason[:200], "minutes": round((time.monotonic() - t0) / 60, 1),
               "final_message": rec.final_message_available, "artifacts": [x.path for x in rec.artifacts],
               "cost": rec.cost.model_dump(mode="json") if rec.cost else None,
               "routing_as_expected": rec.pins.routing_as_expected if rec.pins else None}
        out.append(row)
        print(json.dumps(row), flush=True)
    (runs_dir / f"{a.item.replace('.', '')}-summary.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
