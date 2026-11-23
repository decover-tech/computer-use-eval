"""Run protocol (DESIGN.md section 5): preflight, clock, deadline snapshot, terminal state, run record."""
from __future__ import annotations

import secrets
import shutil
from contextlib import ExitStack
from datetime import timedelta
from pathlib import Path
from typing import Optional

from . import admission, pins as pinning
from .adapters.base import Adapter, RawResult
from .bundle import build_bundle, raw_capture_hash
from .ledger import Hold
from .meter import get_meter
from .models import Cost, Rubric, RunRecord, SystemManifest, Task, load_rubric, load_task
from .util import iso, sha256_file, sha256_json, slug, utcnow


def load_tasks(dirs: list[Path]) -> dict[str, Task]:
    out: dict[str, Task] = {}
    for d in dirs:
        for p in sorted(Path(d).glob("*.yaml")):
            if p.name.endswith(".rubric.yaml"):
                continue
            t = load_task(p)
            out[t.id] = t
    return out


def find_rubric(task: Task, dirs: list[Path]) -> Rubric:
    for d in dirs:
        p = Path(d) / f"{task.id}.rubric.yaml"
        if p.exists():
            return load_rubric(p)
    raise FileNotFoundError(f"no rubric for {task.id}")


def stage_inputs(task: Task, tasks_dir: Path, workdir: Path) -> list[str]:
    """Byte-identical input manifest into the workdir. Returns problems."""
    problems = []
    for f in task.data_sources.files:
        src = tasks_dir / "inputs" / task.id / f.name
        if not src.exists():
            problems.append(f"missing input {f.name}")
            continue
        if f.sha256 and sha256_file(src) != f.sha256:
            problems.append(f"input hash mismatch {f.name}")
        shutil.copy2(src, workdir / f.name)
    return problems


def check_ready(task: Task, rubric: Rubric, system: SystemManifest, tier: str, tasks_dir: Path, allow_draft: bool, allow_unverified: bool) -> tuple[list[str], list[str]]:
    """Returns (blocking problems, deviations to record)."""
    block, dev = [], []
    if tier not in task.run.eligible_tiers:
        block.append(f"{task.id} is not eligible for tier {tier} (eligible: {task.run.eligible_tiers})")
    if task.split == "held_out" and tier != "long":
        block.append("held-out tasks run only in the confirmatory Long campaign")
    ab = admission.blockers(task, rubric, tasks_dir, tier)
    if ab:
        (dev if allow_draft else block).extend([f"admission: {b}" for b in ab])
    if not system.verified:
        (dev if allow_unverified else block).append(f"system {system.id} configuration is not verified (Phase 0)")
    return block, dev


def finalize(task: Task, system: SystemManifest, tier: str, repeat: int, raw: RawResult, runs_dir: Path,
             run_id: str | None = None, extra_deviations: list[str] | None = None, condition_id: str = "primary",
             cost: Cost | None = None) -> RunRecord:
    cap_min = task.run.caps_min[tier]
    deadline = raw.submit_utc + timedelta(minutes=cap_min)
    run_id = run_id or f"{slug(task.id)}__{slug(system.id)}__{tier}__r{repeat}__{raw.submit_utc.strftime('%Y%m%dT%H%M%SZ')}"
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    if raw.raw_dir and raw.raw_dir != run_dir / "raw":
        if (run_dir / "raw").exists():
            shutil.rmtree(run_dir / "raw")
        shutil.copytree(raw.raw_dir, run_dir / "raw")

    # Grade only content demonstrably available by the cutoff (section 5, step 5). No grace window.
    parts = build_bundle(run_dir, raw.final_message, raw.final_message_utc, raw.artifacts, deadline, raw.extra_sources_text)
    state, reason = raw.state, raw.reason
    graded = [a for a in parts["artifacts"] if a.graded]
    if state == "completed" and raw.end_utc > deadline:
        state, reason = "timed_out", "ended after the cutoff"
    if state == "timed_out" and not parts["final_message_available"] and not graded:
        reason = (reason + "; " if reason else "") + "no answer or artifact available at the cutoff"
    if state == "completed" and not parts["final_message_available"] and not graded:
        state, reason = "product_error", "run ended with no deliverable"

    rec = RunRecord(
        run_id=run_id, blind_id=secrets.token_hex(6), task_id=task.id, system_id=system.id,
        task_hash=sha256_json(task.model_dump(mode="json", exclude=task.v3_defaults())),
        system_hash=sha256_json(system.model_dump(mode="json", exclude=system.v3_defaults())),
        repeat=repeat, tier=tier, condition_id=condition_id, cap_min=cap_min,
        submit_utc=iso(raw.submit_utc), deadline_utc=iso(deadline), end_utc=iso(raw.end_utc),
        setup_seconds=raw.setup_seconds, terminal_state=state, terminal_reason=reason,
        final_message_available=parts["final_message_available"], artifacts=parts["artifacts"],
        bundle_hashes=parts["bundle_hashes"], raw_capture_hash=raw_capture_hash(run_dir / "raw"),
        events=raw.events, interventions=raw.interventions, usage=raw.usage,
        deviations=(raw.deviations or []) + (extra_deviations or []), operator=raw.operator,
    )
    if state == "evaluator_invalid":
        rec.invalidation_reason = reason or "evaluator failure (evidence required)"
    if pinning.is_v2(task, system):
        rec.schema_version, rec.target = 3, system.target
        rec.profile, rec.cost = get_meter().scope(None).profile, cost
        rec.pins = pinning.complete(raw.pins, system)
        rec.settings_observed = dict(raw.settings_observed)
        (run_dir / "bundle" / "pins.json").write_text(rec.pins.model_dump_json(indent=2))
        if raw.ux is not None:
            (run_dir / "bundle" / "ux.json").write_text(raw.ux.model_dump_json(indent=2))
            rec.ux_ref = "bundle/ux.json"
    text = rec.model_dump_json(indent=2, exclude=rec.v3_defaults())
    (run_dir / "run.json").write_text(text)
    (run_dir / "bundle" / "run.json").write_text(text)
    return rec


def run_live(task: Task, rubric: Rubric, system: SystemManifest, adapter: Adapter, tier: str, repeat: int,
             runs_dir: Path, tasks_dir: Path, allow_draft: bool = False, allow_unverified: bool = False) -> RunRecord:
    block, dev = check_ready(task, rubric, system, tier, tasks_dir, allow_draft, allow_unverified)
    block.extend(pinning.data_class_problems(task, system))  # never waived, not even by allow_unverified
    problems = adapter.preflight(system)
    (dev if allow_unverified else block).extend(f"preflight: {p}" for p in problems)
    if block:
        raise RuntimeError("not ready to run:\n  - " + "\n  - ".join(block))
    cap_s = task.run.caps_min[tier] * 60
    stamp = utcnow().strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{slug(task.id)}__{slug(system.id)}__{tier}__r{repeat}__{stamp}"
    with ExitStack() as stack:
        hold = None
        if adapter.spend is not None:
            # The run's whole per-run cap is reserved before anything starts; a refusal leaves no run behind.
            hold = stack.enter_context(get_meter().run(run_cap(adapter, system), system_id=system.id, run_id=run_id,
                                                       key=adapter.spend_key(system), expires_s=cap_s + 1800))
        run_dir = runs_dir / run_id
        workdir = run_dir / "work"
        workdir.mkdir(parents=True)
        probs = stage_inputs(task, tasks_dir, workdir)
        if probs:
            raise RuntimeError("input staging failed: " + "; ".join(probs))
        try:
            raw = adapter.execute(task, system, workdir, cap_s, run_dir / "raw", task.prompt)
        except BaseException as e:
            if adapter.external_cost:
                record_unreported_cost(adapter, system, hold, e)
            raise
        if adapter.external_cost:
            record_run_cost(adapter, system, raw)
    cost = get_meter().run_cost(run_id) if adapter.spend is not None else None
    return finalize(task, system, tier, repeat, raw, runs_dir, run_id=run_id, extra_deviations=dev, cost=cost)


def run_cap(adapter: Adapter, system: SystemManifest) -> float:
    """The active profile's per-run cap for this kind of run, lowered by the system's own cap if it has one."""
    meter = get_meter()
    cap = getattr(meter.budgets.profiles[meter.scope(None).profile].per_run, adapter.spend)
    return min(cap, system.budget_usd_per_run) if system.budget_usd_per_run else cap


def record_unreported_cost(adapter: Adapter, system: SystemManifest, hold: Optional[Hold], error: BaseException) -> None:
    """An externally paid run that raised never reported its cost. It may have spent up to the rest of its
    reservation, so that is what is recorded (estimated, high): the caps must never see less than was spent."""
    source = f"{adapter.name} raised {type(error).__name__} before reporting its cost"
    cost = (Cost(usd=hold.unspent, basis="estimated", source=source + "; charged the unspent run reservation")
            if hold is not None else Cost(basis="unknown", source=source))
    get_meter().record_external(cost, purpose="system_run", provider=adapter.name, model=system.model_routing,
                                system_id=system.id, key=adapter.spend_key(system))


def record_run_cost(adapter: Adapter, system: SystemManifest, raw: RawResult) -> None:
    """Record what an externally paid run reported it cost; no figure is recorded as an unknown cost."""
    usage = raw.usage or {}
    usd, credits = usage.get("cost_usd"), usage.get("credits")
    source = str(usage.get("basis") or adapter.name)
    basis = usage.get("cost_basis", "estimated")
    if basis == "credits" and credits is not None:
        cost = Cost(basis="credits", credits=float(credits), source=source)
    elif usd is not None and basis in ("measured", "estimated"):
        cost = Cost(usd=float(usd), basis=basis, source=source)
    else:  # a vendor that bills credits without reporting them, or no figure at all
        cost = Cost(basis="unknown", source=source + ("; credits used but not reported" if basis == "credits" else ""))
    get_meter().record_external(cost, purpose="system_run", provider=adapter.name, model=system.model_routing,
                                system_id=system.id, key=adapter.spend_key(system))
