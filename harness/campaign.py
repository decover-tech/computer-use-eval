"""Campaign driver: auth check, fan-out across systems, collection (DESIGN.md section 5).

It never signs in and never sees a credential. Before any run it checks that every automated system
can open its product, so an expired session is caught off the clock and not halfway through a block.
A system that comes back `evaluator_invalid` is halted for the rest of the campaign instead of burning
every remaining block. Operator-run systems get a pack and are left for `cueval import`.

The plan is the file `cueval plan` writes. Systems run in each block's `system_order`, or all at once
with parallel=True. Parallel is recorded in the results file, not in the run records.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from .adapters.operator import operator_sheet
from .models import RunRecord, SystemManifest, Task
from .runner import find_rubric, run_live
from .util import iso, slug, utcnow


@dataclass
class Auth:
    system_id: str
    state: str  # ready | needs_login | not_configured | operator
    problems: list[str] = field(default_factory=list)


def check_auth(system: SystemManifest, adapter) -> Auth:
    """Can this system open its product right now? Opens a real browser or runs `codex login status`."""
    if system.mode != "adapter":
        return Auth(system.id, "operator")
    if system.adapter == "browser":
        problems = adapter.preflight(system)
        config = [p for p in problems if "browser-login" not in p and "model/mode" not in p]
        if config:
            return Auth(system.id, "not_configured", config)
        if not adapter.session_valid(system):
            return Auth(system.id, "needs_login", [f"saved session missing or expired: run `cueval browser-login --system {system.id}` on this machine"])
    elif system.adapter == "codex":
        exe = system.adapter_args.get("executable", "codex")
        try:
            r = subprocess.run([exe, "login", "status"], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as e:
            return Auth(system.id, "not_configured", [f"cannot run `{exe} login status`: {e}"])
        if r.returncode != 0:
            return Auth(system.id, "needs_login", ["codex is not logged in: `printenv OPENAI_API_KEY | codex login --with-api-key`"])
    return Auth(system.id, "ready")


def write_operator_pack(task: Task, system: SystemManifest, tier: str, repeat: int, tasks_dir: Path, out: Path) -> Path:
    sheet, template = operator_sheet(task, system, tier, repeat, tasks_dir)
    d = out / f"{slug(task.id)}__{slug(system.id)}__{tier}__r{repeat}"
    (d / "artifacts").mkdir(parents=True, exist_ok=True)
    (d / "OPERATOR_SHEET.md").write_text(sheet)
    (d / "capture.yaml").write_text(template)
    return d


def run_campaign(plan: dict, tasks: dict[str, Task], dirs: list[Path], systems: dict[str, SystemManifest], adapters: dict,
                 root: Path, out: Path, allow_draft: bool = False, allow_unverified: bool = False, parallel: bool = False) -> dict:
    """Run every block of the plan. Returns the results document (also written to out/campaign_results.json)."""
    out.mkdir(parents=True, exist_ok=True)
    halted: dict[str, str] = {}
    results = {"started_utc": iso(utcnow()), "parallel": parallel, "allow_draft": allow_draft, "allow_unverified": allow_unverified,
               "seed": plan.get("seed"), "runs": [], "operator_packs": []}

    def one(task: Task, sid: str, tier: str, repeat: int) -> dict:
        row = {"task": task.id, "system": sid, "tier": tier, "repeat": repeat}
        if sid in halted:
            return {**row, "status": "not_run", "reason": f"system halted earlier: {halted[sid]}"}
        s = systems[sid]
        try:
            rubric = find_rubric(task, [d for d in reversed(dirs)])
            rec: RunRecord = run_live(task, rubric, s, adapters[s.adapter], tier, repeat, root / "runs", root / "tasks",
                                      allow_draft=allow_draft, allow_unverified=allow_unverified)
        except Exception as e:  # not ready, input staging, or an adapter crash: record it, keep going
            return {**row, "status": "not_run", "reason": str(e)}
        if rec.terminal_state == "evaluator_invalid":
            halted[sid] = rec.terminal_reason
        return {**row, "status": "ran", "run_id": rec.run_id, "terminal_state": rec.terminal_state,
                "final_message": rec.final_message_available, "artifacts": [a.path for a in rec.artifacts if a.graded]}

    for block in plan["blocks"]:
        task, tier, rep = tasks[block["task"]], block["tier"], block["repeat"]
        auto = [sid for sid in block["system_order"] if systems[sid].mode == "adapter"]
        for sid in block["system_order"]:
            if systems[sid].mode != "adapter":
                results["operator_packs"].append({"task": task.id, "system": sid, "tier": tier, "repeat": rep,
                                                  "dir": str(write_operator_pack(task, systems[sid], tier, rep, root / "tasks", out / "operator"))})
        if parallel and len(auto) > 1:
            with ThreadPoolExecutor(max_workers=len(auto)) as ex:
                rows = list(ex.map(lambda sid: one(task, sid, tier, rep), auto))
        else:
            rows = [one(task, sid, tier, rep) for sid in auto]
        results["runs"] += rows
        (out / "campaign_results.json").write_text(json.dumps(results, indent=1))  # survives a crash between blocks

    results["finished_utc"] = iso(utcnow())
    results["halted"] = halted
    (out / "campaign_results.json").write_text(json.dumps(results, indent=1))
    return results


def collect(runs_dir: Path, run_ids: list[str], dest: Path) -> list[Path]:
    """Copy each run's bundle (final message, artifacts, sources, run.json) and late files into dest/<run_id>/."""
    out = []
    for rid in run_ids:
        src = runs_dir / rid
        if not (src / "bundle").exists():
            continue
        d = dest / rid
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(src / "bundle", d / "bundle")
        if (src / "late").exists():
            shutil.copytree(src / "late", d / "late")
        out.append(d)
    return out
