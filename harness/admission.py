"""Admission gates (DESIGN.md sections 3b, 2, B.8). A task that fails any gate cannot be scored."""
from __future__ import annotations

from pathlib import Path

from .models import RESEARCH_TYPES, Rubric, Task
from .util import sha256_file


def lint_rubric(rubric: Rubric, task: Task) -> list[str]:
    out: list[str] = []
    if rubric.kind == "research":
        scored = [i for i in rubric.checklist if i.type != "MUST_NOT"]
        if not 10 <= len(scored) <= 25:
            out.append(f"rubric: needs 10-25 checklist items, has {len(scored)}")
        total = sum(i.weight for i in scored)
        flag_src = sum(i.weight for i in scored if i.type in ("MUST_FLAG", "SOURCE"))
        if total and flag_src / total < 0.30:
            out.append(f"rubric: only {flag_src / total:.0%} of weight on MUST_FLAG/SOURCE (needs 30%)")
        if any(not 1 <= i.weight <= 5 for i in scored):
            out.append("rubric: positive weights must be 1-5")
        if any(i.type == "NUMERIC" and not i.tolerance for i in scored):
            out.append("rubric: NUMERIC items need a tolerance")
        if not any(i.critical for i in scored):
            out.append("rubric: no critical requirement declared")
        need = 4 if task.work_shape == "depth" else 7
        if len(rubric.hop_graph) < need:
            out.append(f"rubric: hop graph needs >= {need} entries for a {task.work_shape} task")
    if not rubric.signoff:
        out.append("rubric: no expert sign-off")
    if not rubric.second_reviewer:
        out.append("rubric: no second review of critical items")
    return out


def blockers(task: Task, rubric: Rubric, tasks_dir: Path, tier: str = "long") -> list[str]:
    out: list[str] = []
    if task.placeholders:
        out.append(f"unpinned placeholders: {', '.join(task.placeholders)}")
    if task.prompt_status != "expert_reviewed":
        out.append("prompt not expert-reviewed")
    if not task.expert_signoff:
        out.append("no expert sign-off on the task")
    if task.data_sources.solvable_with_open_web != "verified":
        out.append("solvability with open sources not verified")
    if task.split == "unassigned":
        out.append("split not assigned")
    if task.data_sources.mode in ("files", "web+files"):
        if not task.data_sources.files:
            out.append("task needs supplied files but none are listed")
        for f in task.data_sources.files:
            p = tasks_dir / "inputs" / task.id / f.name
            if not p.exists():
                out.append(f"input file missing: {p}")
            elif f.sha256 and sha256_file(p) != f.sha256:
                out.append(f"input hash mismatch: {f.name}")
            elif not f.sha256:
                out.append(f"input hash not recorded: {f.name}")
    if task.type in RESEARCH_TYPES and tier == "long":
        if task.memory_screen != "pass":
            out.append(f"memory screen: {task.memory_screen}")
        if task.expert_time_min is None or not 45 <= task.expert_time_min <= 180:
            out.append("expert solve time must be recorded and within 45-180 min")
    out += lint_rubric(rubric, task)
    return out


def is_admitted(task: Task, rubric: Rubric, tasks_dir: Path, tier: str = "long") -> bool:
    return not blockers(task, rubric, tasks_dir, tier)
