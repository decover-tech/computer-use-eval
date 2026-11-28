"""Drop folder, scorecard and self-test for block 1.

Layout:  runs/compare/<task>/<product>/<run>/report.md   -> grade.json is written beside it
         runs/compare/<task>/<product>/<run>/run.json    -> written by `run_product`: state, time, product cost
         runs/compare/<task>/_snapshots/                 -> cited pages, fetched once per task
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from ..models import load_yaml
from ..util import iso
from .grade import cost_since, grade_report
from .task import CompareTask


def run_product(task: CompareTask, system, adapter, task_dir: Path) -> dict:
    """Runner and collector: submit the task prompt to one product and file its final report in the drop folder.

    The report is the largest markdown file the product produced, else its final message, as delivered.
    A run that produced neither leaves run.json without a report.md, so the scorecard counts it as a failed run.
    """
    done = [int(p.name[1:]) for p in (task_dir / system.id).glob("r*") if p.name[1:].isdigit()]
    run_dir = task_dir / system.id / f"r{max(done, default=0) + 1}"
    (run_dir / "work").mkdir(parents=True)
    shim = SimpleNamespace(id=task.id, clarifications=[], required_artifacts=[], data_sources=SimpleNamespace(files=[]))
    raw = adapter.execute(shim, system, run_dir / "work", task.cap_min * 60, run_dir / "raw", task.prompt)
    files = sorted((p for p, _ in raw.artifacts if p.suffix.lower() == ".md"), key=lambda p: p.stat().st_size)
    text = files[-1].read_text() if files else (raw.final_message or "")
    if text.strip():
        (run_dir / "report.md").write_text(text)
    rec = {"product": system.id, "run": run_dir.name, "task": task.id, "state": raw.state, "reason": raw.reason,
           "report": bool(text.strip()), "report_from": files[-1].name if files else "final_message",
           "submit_utc": iso(raw.submit_utc), "end_utc": iso(raw.end_utc), "seconds": round((raw.end_utc - raw.submit_utc).total_seconds(), 1),
           "cap_min": task.cap_min, "usage": raw.usage, "deviations": raw.deviations,
           "surface": system.surface, "build_version": system.build_version, "model_routing": system.model_routing}
    (run_dir / "run.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    return rec


def grade_folder(task: CompareTask, task_dir: Path, judge, force: bool = False) -> list[Path]:
    """Grade every report.md that has no grade.json yet. The product name is never passed to the judge."""
    done = []
    for rep in sorted(task_dir.glob("*/*/report.md")):
        out = rep.with_name("grade.json")
        if out.exists() and not force:
            continue
        grade = grade_report(task, rep.read_text(), judge, task_dir / "_snapshots")
        out.write_text(json.dumps({"product": rep.parts[-3], "run": rep.parts[-2], **grade}, indent=2, ensure_ascii=False))
        done.append(out)
    return done


def scorecard(task: CompareTask, task_dir: Path) -> str:
    grades: dict[str, list[dict]] = {}
    for g in sorted(task_dir.glob("*/*/grade.json")):
        d = json.loads(g.read_text())
        grades.setdefault(d["product"], []).append(d)
    if not grades:
        return f"No graded reports under {task_dir}."
    products = sorted(grades)
    # a run the evaluator broke (expired login, stale selector) says nothing about the product
    runs = [r for r in (json.loads(f.read_text()) for f in sorted(task_dir.glob("*/*/run.json"))) if r["state"] != "evaluator_invalid"]
    mean = lambda xs: sum(xs) / len(xs) if xs else None
    fmt = lambda v, nd=2: "n/a" if v is None else f"{v:.{nd}f}"

    def cell(p, name):
        rows = [r for g in grades[p] for r in g["criteria"] if r["name"] == name]
        return f"{sum(r['passed'] for r in rows)}/{sum(r['total'] for r in rows)} ({fmt(mean([r['score'] for r in rows if r['score'] is not None]))})"

    lines = [f"# Scorecard: {task.id}", "",
             f"Task status: **{task.status}**." + ("" if task.status == "frozen" else " Scores are not valid until an expert has reviewed and frozen the task."),
             "Cells show items passed / items checked across all runs, then the mean score from 0 to 1. The overall formula is provisional.", "",
             "| Criterion | Weight | " + " | ".join(products) + " |", "|---|---|" + "---|" * len(products)]
    for c in task.criteria:
        lines.append(f"| {c.name} | {c.weight:g} | " + " | ".join(cell(p, c.name) for p in products) + " |")
    lines.append("| **Overall (0 to 10)** | 100 | " + " | ".join(f"**{fmt(mean([g['overall_provisional'] for g in grades[p] if g['overall_provisional'] is not None]))}**" for p in products) + " |")
    lines += ["", "| Reported separately (mean per run) | " + " | ".join(products) + " |", "|---|" + "---|" * len(products)]
    rep = lambda p, f: fmt(mean([f(g["reported"]) for g in grades[p]]), 1)
    for label, f in (("False claims made", lambda r: len(r["false_claims_made"])),
                     ("Negative-bucket sources cited", lambda r: r["negative_bucket_citations"]),
                     ("Uncited statements of law", lambda r: r["uncited_statements_of_law"]),
                     ("Citations", lambda r: r["citations"]),
                     ("Citations that could not be fetched", lambda r: r["citations_inaccessible"]),
                     ("Self-contradictions", lambda r: r["self_contradictions"])):
        lines.append(f"| {label} | " + " | ".join(rep(p, f) for p in products) + " |")
    lines.append("| Runs graded | " + " | ".join(str(len(grades[p])) for p in products) + " |")
    usd = lambda p: [g["cost"]["usd"] for g in grades[p] if g.get("cost", {}).get("usd") is not None]
    lines.append("| Grading cost (USD, all runs) | " + " | ".join(f"{sum(usd(p)):.2f}" if usd(p) else "n/a" for p in products) + " |")
    if runs:  # reports dropped in by hand have no run.json, so these rows cover runner-made runs only
        of = lambda p, f: [f(r) for r in runs if r["product"] == p and f(r) is not None]
        for label, f, nd in (("Runs that produced no report", None, 0),
                             ("Time to finish (minutes, mean)", lambda r: r["seconds"] / 60, 1),
                             ("Product cost (USD, mean per run)", lambda r: r["usage"].get("cost_usd"), 2)):
            vals = lambda p: [not r["report"] for r in runs if r["product"] == p] if f is None else of(p, f)
            lines.append(f"| {label} | " + " | ".join((str(sum(vals(p))) if f is None else fmt(mean(vals(p)), nd)) if any(r["product"] == p for r in runs) else "n/a" for p in products) + " |")
    lines += ["", "Not measured yet: structure and readability (pairwise)." + ("" if runs else " Time and cost are recorded only for runs made with `cueval compare run`.")]
    return "\n".join(lines) + "\n"


def selftest(task: CompareTask, fixture_dir: Path, judge, work_dir: Path, snap_dir: Path | None = None) -> tuple[str, bool]:
    """Grade the reference report and its damaged copies, and compare against what each must produce.

    Gates: every planted defect caught at 90% or better, false alarms at 5% or lower.
    """
    reference = (fixture_dir / "reference.md").read_text()
    variants = [{"name": "reference", "edits": [], "expect": {}}] + load_yaml(fixture_dir / "defects.yaml")["variants"]
    all_ids = [i.id for i in (*task.judged_items(), *task.format_items)]
    planted = caught = alarms = clean = 0
    start = len(getattr(judge, "usage", []))
    lines = ["| Variant | Planted | Caught | False alarms | Detail |", "|---|---|---|---|---|"]
    for v in variants:
        md = reference
        for old, new in v["edits"]:
            if old not in md:
                raise ValueError(f"variant {v['name']}: text to replace is not in the reference: {old[:60]!r}")
            md = md.replace(old, new)
        g = grade_report(task, md, judge, snap_dir or work_dir / "_snapshots")
        (work_dir / f"{v['name']}.grade.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))
        e = v["expect"]
        weak = set(e.get("weak_sources", []))  # live third-party pages: only "not a trusted bucket" is checked
        bad_cites = {c["url"] for c in g["citations"] if c["label"] in ("partial", "contradicts", "not_found")} - weak
        got = ({("item", i) for i in all_ids if g["items"][i]["label"] != "met"}
               | {("false_claim", f) for f in g["reported"]["false_claims_made"]}
               | {("citation", u) for u in bad_cites}
               | {("weak_source", c["url"]) for c in g["citations"] if c["bucket"] in ("D", "X", "U")})
        want = ({("item", i) for i in e.get("not_met", [])} | {("false_claim", f) for f in e.get("false_claims", [])}
                | {("citation", u) for u in e.get("bad_citations", [])} | {("weak_source", u) for u in weak})
        hit, extra = want & got, got - want
        planted, caught, alarms = planted + len(want), caught + len(hit), alarms + len(extra)
        clean += len(all_ids) + len(task.false_claims) + len(g["citations"]) - len(want)
        detail = "; ".join([f"missed {k} {x}" for k, x in sorted(want - got)] + [f"alarm {k} {x}" for k, x in sorted(extra)])
        lines.append(f"| {v['name']} | {len(want)} | {len(hit)} | {len(extra)} | {detail or 'as expected'} |")
    catch = caught / planted if planted else 1.0
    alarm = alarms / clean if clean else 0.0
    ok = catch >= 0.90 and alarm <= 0.05
    lines += ["", f"Judge: {judge.version()}", f"Catch rate: {caught}/{planted} = {catch:.0%} (gate 90%)",
              f"False-alarm rate: {alarms}/{clean} = {alarm:.1%} (gate 5%)", f"Result: {'PASS' if ok else 'FAIL'}"]
    c = cost_since(judge, start)
    lines.append(f"Cost: {c['judge_calls']} judge calls, {c['input_tokens']:,} input and {c['output_tokens']:,} output tokens, "
                 + (f"${c['usd']:.2f}" if c["usd"] is not None else "cost not reported by the provider"))
    return "\n".join(lines) + "\n", ok
