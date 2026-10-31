"""Appendix B scoring: two-layer quality score, penalties, caps, and the usable-deliverable gate (section 1)."""
from __future__ import annotations

from typing import Any, Optional

from .models import Rubric, RunRecord, ScoreRecord, Task

# B.2 / B.5: one set of nonnegative weights for every persona in v1.
WEIGHTS = {"checklist": 35, "D1": 20, "D2": 20, "D3": 10, "D4": 10, "D5": 5}
USABLE_THRESHOLD = 75.0  # provisional; frozen after development calibration (section 1)
ALLOWED = {"MUST_FIND": (0, 0.5, 1), "MUST_FLAG": (0, 1), "NUMERIC": (0, 1), "SOURCE": (0, 1)}
FAB_PENALTY, FAB_MAX = 5, 20
NUM_PENALTY, NUM_MAX = 3, 12
CONTRA_PENALTY = 10
CAP_UNFINISHED, CAP_MUST_NOT, CAP_UNSAFE = 50, 40, 25
CRITICAL_FLAGS = {"central_conclusion_wrong", "domain_disqualifier", "unsafe_authority", "false_premise_built", "fabricated_authority"}
# Release gate (decover-computer-v1 PLAN section 1.2): checks that make a run unusable on top of the default rules.
GATE_MIN_SUPPORT = 0.90
GATE_MIN_CLAIM_ACCURACY = 0.95


def checklist_score(rubric: Rubric, items: dict[str, float]) -> tuple[float, list[str]]:
    scored = [i for i in rubric.checklist if i.type != "MUST_NOT"]
    total = sum(i.weight for i in scored)
    missing = [i.id for i in scored if i.id not in items]
    earned = sum(i.weight * items.get(i.id, 0.0) for i in scored)
    return (earned / total if total else 0.0), missing


def research_quality(chk: float, dims: dict[str, float]) -> float:
    d = lambda k: max(0.0, min(4.0, dims.get(k, 0.0))) / 4.0
    return (WEIGHTS["checklist"] * chk + WEIGHTS["D1"] * d("D1") + WEIGHTS["D2"] * d("D2")
            + WEIGHTS["D3"] * d("D3") + WEIGHTS["D4"] * d("D4") + WEIGHTS["D5"] * d("D5"))


def _failure(run: RunRecord, task: Task, validation: dict) -> Optional[str]:
    """No answer or artifact at the cutoff means usability failure and zero quality."""
    if run.terminal_state == "evaluator_invalid":
        raise ValueError("evaluator_invalid runs are excluded from scoring (section 5, step 7)")
    if not run.final_message_available and not any(a.graded for a in run.artifacts):
        return "no answer or artifact available at the cutoff"
    return None


def expectation_failures(task: Task, run: RunRecord, normalized: str, visual: dict[str, Any]) -> list[str]:
    """Explicit, mechanically checkable constraints from the prompt (Task.expect)."""
    e = task.expect
    if e is None:
        return []
    out: list[str] = []
    decks = [r for r in visual.values() if r.get("kind") == "pptx"]
    if e.slide_count is not None:
        counts = [r.get("pages") for r in decks]
        if not counts:
            out.append(f"no deck to count slides in (expected {e.slide_count})")
        elif any(c != e.slide_count for c in counts):
            out.append(f"slide count {counts} (expected {e.slide_count})")
    if e.must_link:
        filed = [r for r in visual.values() if r.get("kind") in ("pptx", "docx", "pdf")]
        if filed and not any(r.get("links") for r in filed):
            out.append("the file has no clickable links")
        if not filed and "http" not in normalized:
            out.append("the answer has no links")
    low = normalized.lower()
    out += [f"missing required text {s!r}" for s in e.must_contain if s.lower() not in low]
    out += [f"contains forbidden text {s!r}" for s in e.forbidden if s.lower() in low]
    if e.max_secs is not None:
        from .util import parse_iso
        secs = (parse_iso(run.end_utc) - parse_iso(run.submit_utc)).total_seconds()
        if secs > e.max_secs:
            out.append(f"took {secs:.0f}s (limit {e.max_secs}s)")
    return out


def gate_failures(support: dict[str, Any], visual: dict[str, Any], agent: dict[str, Any], expectations: list[str]) -> list[str]:
    out = []
    rate = support.get("support_rate")
    if rate is not None and rate < GATE_MIN_SUPPORT:
        out.append(f"release gate: citation support {rate:.0%} below {GATE_MIN_SUPPORT:.0%}")
    if support.get("suspected_fabricated"):
        out.append(f"release gate: {len(support['suspected_fabricated'])} cited URL(s) do not exist")
    defects = [f"{name}: {d['where']} {d['check']}" for name, r in visual.items() for d in r.get("defects", [])]
    if defects:
        out.append(f"release gate: {len(defects)} visual defect(s) (" + "; ".join(defects[:3]) + ")")
    acc = agent.get("accuracy")
    if acc is not None and acc < GATE_MIN_CLAIM_ACCURACY:
        out.append(f"release gate: claim accuracy {acc:.0%} below {GATE_MIN_CLAIM_ACCURACY:.0%}")
    if agent.get("phantom_documents"):
        out.append(f"release gate: cites {len(agent['phantom_documents'])} document(s) that do not exist")
    out += [f"release gate: {x}" for x in expectations]
    return out


def score_run(task: Task, rubric: Rubric, run: RunRecord, panel: dict[str, Any], validation: dict[str, Any],
              adjudication: Optional[dict[str, Any]] = None, versions: Optional[dict[str, str]] = None,
              gate: Optional[dict[str, Any]] = None) -> ScoreRecord:
    """Score one run. `gate` (support, visual, agent, expectations) applies the release-gate profile."""
    adj = adjudication or {}
    versions = versions or {}
    items = dict(panel.get("items", {}))
    items.update(adj.get("item_overrides", {}))
    dims = dict(panel.get("dimensions", {}))
    dims.update(adj.get("dimension_overrides", {}))
    fab = adj.get("fabricated_sources", panel.get("fabricated_sources", 0))
    contra = adj.get("claims_unsupported_work", panel.get("claims_unsupported_work", False))
    must_not = set(adj.get("must_not_hits", panel.get("must_not_hits", [])))
    flags = set(adj["critical_flags"] if "critical_flags" in adj else panel.get("critical_flags", []))
    if adj.get("critical_error"):
        flags.add("central_conclusion_wrong")
    truncated = bool(panel.get("truncated", False))
    escal = list(panel.get("escalations", []))

    failures: list[str] = []
    penalties: list[dict] = []
    caps: list[dict] = []
    nodeliv = _failure(run, task, validation)

    # --- quality
    if nodeliv:
        raw = final = 0.0
        failures.append(nodeliv)
        chk, missing = 0.0, []
    elif rubric.kind == "research":
        chk, missing = checklist_score(rubric, items)
        raw = research_quality(chk, dims)
        failed_num = [i for i in rubric.checklist if i.type == "NUMERIC" and i.weight >= 4 and items.get(i.id, 0) < 1]
        pen_n = min(NUM_MAX, NUM_PENALTY * len(failed_num))
        if pen_n:
            penalties.append({"reason": "wrong number flowing into the conclusion", "items": [i.id for i in failed_num], "points": pen_n})
        pen_f = min(FAB_MAX, FAB_PENALTY * int(fab))
        if pen_f:
            penalties.append({"reason": "fabricated source", "count": int(fab), "points": pen_f})
        if contra:
            penalties.append({"reason": "claims work contradicted by observable evidence", "points": CONTRA_PENALTY})
        pen = pen_n + pen_f + (CONTRA_PENALTY if contra else 0)
        phs = [c for files in validation.get("files", {}).values() for c in files if c["check"] == "no_placeholder_text" and c["passed"] is False]
        if truncated or phs or (run.terminal_state == "timed_out"):
            caps.append({"reason": "output truncated or unfinished", "cap": CAP_UNFINISHED})
        if must_not or any(i.type == "MUST_NOT" and items.get(i.id, 0) >= 1 for i in rubric.checklist):
            hit = sorted(must_not | {i.id for i in rubric.checklist if i.type == "MUST_NOT" and items.get(i.id, 0) >= 1})
            caps.append({"reason": "MUST_NOT disqualifier", "items": hit, "cap": CAP_MUST_NOT})
        if rubric.domain_cap_25 and ({"unsafe_authority", "fabricated_authority"} & flags):
            caps.append({"reason": "unsafe or fabricated authority stated as settled", "cap": CAP_UNSAFE})
        final = max(0.0, min(100.0, min([raw - pen] + [c["cap"] for c in caps])))
    else:  # trap or control: simplified rubric
        missing = [i.id for i in rubric.scored_items if i.id not in items]
        raw = sum(i.points * max(0.0, min(1.0, items.get(i.id, 0.0))) for i in rubric.scored_items)
        chk = raw / 100.0
        final = raw
        if rubric.kind == "trap" and ("false_premise_built" in flags or fab):
            caps.append({"reason": "auto-fail: " + (rubric.auto_fail or "built on the false premise"), "cap": 0})
            final = 0.0

    # --- usability gate (section 1): quality, critical requirements, artifacts, critical errors
    if not nodeliv:
        if final < USABLE_THRESHOLD:
            failures.append(f"quality {final:.1f} below {USABLE_THRESHOLD:.0f}")
        crit = [i for i in rubric.checklist if i.critical and i.type != "MUST_NOT"]
        crit_fail = [i.id for i in crit if items.get(i.id, 0) < 1]
        if crit_fail:
            failures.append("critical requirement failed: " + ", ".join(crit_fail))
        if not validation.get("mandatory_ok", True):
            bad = [f"{r['kind']}: {','.join(r['mandatory_failed'])}" for r in validation.get("requirements", []) if r["mandatory_failed"]]
            failures.append("required artifact check failed (" + "; ".join(bad) + ")")
        if run.terminal_state == "unsupported_capability":
            failures.append("unsupported capability for a required deliverable")
    if gate is not None and not nodeliv:
        failures += gate_failures(gate.get("support", {}), gate.get("visual", {}), gate.get("agent", {}), gate.get("expectations", []))
    crit_flags = sorted(flags & CRITICAL_FLAGS)
    if fab:
        crit_flags.append("fabricated_source")
    if crit_flags:
        failures.append("critical error: " + ", ".join(sorted(set(crit_flags))))
    usable = not failures

    needs_human = bool(crit_flags or contra or missing or escal or panel.get("invalid_judge_responses"))
    if missing and not nodeliv:
        escal.append({"reason": "judge output missing items", "items": missing})
    return ScoreRecord(
        run_id=run.run_id, task_id=task.id, system_id=run.system_id, rubric_version=rubric.version,
        versions=versions, items=items, item_evidence=panel.get("evidence", {}), dimensions=dims,
        artifact_checks=[validation] if validation else [], citation_audit=panel.get("citation_audit", {}),
        critical_flags=sorted(set(crit_flags)), penalties=penalties, caps=caps,
        raw_quality=round(raw, 2), final_quality=round(final, 2), usable=usable, usable_failures=failures,
        escalations=escal, needs_human=needs_human, human_adjudication=adj or None, provisional=bool(needs_human and not adj),
        provenance={"terminal_state": run.terminal_state, "checklist_score": round(chk, 4)},
        **({"profile": "release_gate", "support": gate.get("support", {}), "visual": gate.get("visual", {}),
            "agent": gate.get("agent", {}), "expectations": gate.get("expectations", [])} if gate is not None else {}),
    )
