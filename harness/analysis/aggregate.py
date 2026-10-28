"""Load run and score records into per-run rows and shape them for the bootstrap."""
from __future__ import annotations

import json
from pathlib import Path

from ..models import RunRecord, ScoreRecord, Task


def load_rows(runs_dir: Path, scores_dir: Path, tasks: dict[str, Task]) -> list[dict]:
    rows = []
    for rp in sorted(Path(runs_dir).glob("*/run.json")):
        run = RunRecord.model_validate_json(rp.read_text())
        task = tasks.get(run.task_id)
        if task is None:
            continue
        sp = Path(scores_dir) / f"{run.run_id}.json"
        score = ScoreRecord.model_validate_json(sp.read_text()) if sp.exists() else None
        excluded = run.terminal_state == "evaluator_invalid"
        cost = run.usage.get("cost_usd")
        rows.append({
            "run_id": run.run_id, "system": run.system_id, "task": task.id, "persona": task.persona, "type": task.type,
            "shape": task.work_shape, "split": task.split, "tier": run.tier, "repeat": run.repeat, "track": task.track,
            "state": run.terminal_state, "excluded": excluded, "replaces": run.replaces,
            "scored": score is not None, "quality": score.final_quality if score else None,
            "usable": (1.0 if score.usable else 0.0) if score else None,
            "critical": bool(score.critical_flags) if score else None, "provisional": score.provisional if score else None,
            "artifact_ok": (all(a.get("mandatory_ok", True) for a in score.artifact_checks) if score else None),
            "interventions": len(run.interventions), "cost_usd": cost, "cost_basis": run.usage.get("basis"),
            "minutes": (_minutes(run) if run.terminal_state != "evaluator_invalid" else None),
            "items": score.items if score else {},
            "late_artifacts": sum(1 for a in run.artifacts if a.late),
        })
    return rows


def _minutes(run: RunRecord) -> float:
    from ..util import parse_iso
    return (parse_iso(run.end_utc) - parse_iso(run.submit_utc)).total_seconds() / 60


def select(rows: list[dict], **kw) -> list[dict]:
    out = []
    for r in rows:
        if r["excluded"]:
            continue
        if all((r.get(k) in v) if isinstance(v, (set, list, tuple)) else r.get(k) == v for k, v in kw.items()):
            out.append(r)
    return out


def to_data(rows: list[dict], metric: str) -> dict:
    """data[system][persona][task] = [metric per repeat]. Unscored runs are dropped from the metric
    only when evaluator_invalid; a scored zero stays zero. Unscored non-excluded runs raise."""
    data: dict = {}
    for r in rows:
        if r[metric] is None:
            raise ValueError(f"run {r['run_id']} has no score; judge it before analysis")
        data.setdefault(r["system"], {}).setdefault(r["persona"], {}).setdefault(r["task"], []).append(float(r[metric]))
    return data
