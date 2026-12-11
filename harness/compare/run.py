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
from .collect import collect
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


def grade_folder(task: CompareTask, task_dir: Path, judge, force: bool = False, passes: int = 1, only: list[str] | None = None) -> list[Path]:
    """Grade every report.md that has no grade.json yet. The product name is never passed to the judge."""
    done = []
    for run_dir in sorted(p for p in task_dir.glob("[!_]*/*") if p.is_dir()):
        collect(run_dir)  # a deliverable dropped in by hand becomes report.md; the original is left as it is
    for rep in sorted(task_dir.glob("[!_]*/*/report.md")):
        out = rep.with_name("grade.json")
        if out.exists() and not force or only and rep.parts[-3] not in only:
            continue
        grade = grade_report(task, rep.read_text(), judge, task_dir / "_snapshots", passes=passes)
        out.write_text(json.dumps({"product": rep.parts[-3], "run": rep.parts[-2], **grade}, indent=2, ensure_ascii=False))
        done.append(out)
    return done


def scorecard(task: CompareTask, task_dir: Path) -> str:
    grades: dict[str, list[dict]] = {}
    for g in sorted(task_dir.glob("[!_]*/*/grade.json")):  # folders starting with _ are set aside
        d = json.loads(g.read_text())
        grades.setdefault(d["product"], []).append(d)
    if not grades:
        return f"No graded reports under {task_dir}."
    products = sorted(grades)
    # a run the evaluator broke (expired login, stale selector) says nothing about the product
    runs = [r for r in (json.loads(f.read_text()) for f in sorted(task_dir.glob("[!_]*/*/run.json"))) if r["state"] != "evaluator_invalid"]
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
    rep = lambda p, f: fmt(mean([v for v in (f(g["reported"]) for g in grades[p]) if v is not None]), 1)
    for label, f in (("False claims made", lambda r: len(r["false_claims_made"])),
                     ("Negative-bucket sources cited", lambda r: r["negative_bucket_citations"]),
                     ("Uncited statements of law", lambda r: r["uncited_statements_of_law"]),
                     ("Citations (links)", lambda r: r["citations"]),
                     ("Authorities named in the text", lambda r: r.get("named_authorities")),
                     ("Citations that could not be fetched", lambda r: r["citations_inaccessible"]),
                     ("Statements checked against the code section or opinion they name", lambda r: sum(v for k, v in r["authority_statements"].items() if k != "inaccessible") if "authority_statements" in r else None),
                     ("  of those, supported", lambda r: r["authority_statements"]["supports"] if "authority_statements" in r else None),
                     ("  named authority could not be read", lambda r: r["authority_statements"]["inaccessible"] if "authority_statements" in r else None),
                     ("Checked facts decided by a split vote", lambda r: r.get("items_decided_by_split_vote")),
                     ("Cited pages that are law or official", lambda r: r["source_kinds"]["primary_law"] + r["source_kinds"]["official"] if "source_kinds" in r else None),
                     ("Cited pages that are commentary or other", lambda r: r["source_kinds"]["secondary"] + r["source_kinds"]["other"] if "source_kinds" in r else None),
                     ("Cited pages of unknown kind (unreadable)", lambda r: r["source_kinds"]["unknown"] if "source_kinds" in r else None),
                     ("Self-contradictions", lambda r: r["self_contradictions"])):
        lines.append(f"| {label} | " + " | ".join(rep(p, f) for p in products) + " |")
    lines.append("| Runs graded | " + " | ".join(str(len(grades[p])) for p in products) + " |")
    usd = lambda p: [g["cost"]["usd"] for g in grades[p] if g.get("cost", {}).get("usd") is not None]
    lines.append("| Grading cost (USD, all runs) | " + " | ".join(f"{sum(usd(p)):.2f}" if usd(p) else "n/a" for p in products) + " |")
    if runs:  # reports dropped in by hand have no run.json, so these rows cover runner-made runs only
        of = lambda p, f: [f(r) for r in runs if r["product"] == p and f(r) is not None]
        for label, f, nd in (("Runs that produced no report", None, 0),
                             ("Time to finish (minutes, mean)", lambda r: r["seconds"] / 60 if r.get("seconds") is not None else None, 1),
                             ("Product cost (USD, mean per run)", lambda r: r["usage"].get("cost_usd"), 2)):
            vals = lambda p: [not r["report"] for r in runs if r["product"] == p] if f is None else of(p, f)
            lines.append(f"| {label} | " + " | ".join((str(sum(vals(p))) if f is None else fmt(mean(vals(p)), nd)) if any(r["product"] == p for r in runs) else "n/a" for p in products) + " |")
    if all(g.get("points_summary") for p in products for g in grades[p]):
        ps = {p: grades[p][-1]["points_summary"] for p in products}   # the latest run of each product
        lines += ["", "| Gold points (latest run) | " + " | ".join(products) + " |", "|---|" + "---|" * len(products)]
        for k, label in (("critical", "Critical points stated"), ("important", "Important points stated"), ("minor", "Minor points stated (depth, not scored)")):
            lines.append(f"| {label} | " + " | ".join(f"{ps[p]['counts'][k]['stated']} of {ps[p]['counts'][k]['of']}" for p in products) + " |")
        if "traps" in ps[products[0]]["counts"]:
            lines.append("| Traps handled / fallen into / not addressed | " + " | ".join("{stated} / {wrong} / {0}".format(t["of"] - t["stated"] - t["wrong"], **t) for t in (ps[p]["counts"]["traps"] for p in products)) + " |")
        lines.append("| Points stated wrongly | " + " | ".join(str(len(ps[p]["wrong"])) for p in products) + " |")
        lines.append("| Errors in total (wrong points, false statements, contradicted citations) | " + " | ".join(str(ps[p]["errors"]) for p in products) + " |")
        lines.append("| Settled rules the report says it could not confirm, and never states | " + " | ".join(str(len(ps[p].get("disclaimed_but_findable", []))) for p in products) + " |")
        lines.append("| Points stated that neither research answer had raised | " + " | ".join(str(ps[p]["found_by_no_product_before"]) for p in products) + " |")
        cols = list(next(iter(ps[products[0]]["grid"].values())))
        lines += ["", "Coverage grid: critical and important points stated, of those in the cell.", "",
                  "| Scenario | Question | " + " | ".join(products) + " |", "|---|---|" + "---|" * len(products)]
        for r in sorted(ps[products[0]]["grid"]):
            for c in cols:
                if ps[products[0]]["grid"][r][c]["of"]:
                    lines.append(f"| {r} | {c} | " + " | ".join(f"{ps[p]['grid'][r][c]['stated']} of {ps[p]['grid'][r][c]['of']}" for p in products) + " |")
    lines += ["", "Not measured yet: structure and readability (pairwise)." + ("" if runs else " Time and cost are recorded only for runs made with `cueval compare run`.")]
    return "\n".join(lines) + "\n"


def detail(task: CompareTask, task_dir: Path) -> str:
    """Item by item: which product stated each checked fact, each product's citations by verdict, and the sentences behind them."""
    grades = {}
    for g in sorted(task_dir.glob("[!_]*/*/grade.json")):
        d = json.loads(g.read_text())
        grades[f"{d['product']}/{d['run']}"] = d
    cols = sorted(grades)
    if not cols:
        return f"No graded reports under {task_dir}."
    mark = lambda g, i: "yes" if g["items"][i]["label"] == "met" else "no"
    lines = [f"# Item-by-item comparison: {task.id}", "", "| Item | Severity | What is checked | " + " | ".join(cols) + " |", "|---|---|---|" + "---|" * len(cols)]
    for c in task.criteria:
        if not c.items:
            continue
        lines.append(f"| **{c.name}** | | | " + " | ".join(f"**{sum(grades[k]['items'][i]['label'] == 'met' for i in c.items)}/{len(c.items)}**" for k in cols) + " |")
        by_id = {i.id: i for i in task.judged_items()}
        for i in c.items:
            lines.append(f"| {i} | {getattr(by_id[i], 'severity', '')} | {by_id[i].text.strip().replace('|', '/')[:150]} | " + " | ".join(mark(grades[k], i) for k in cols) + " |")
    lines += ["", "## Citations", "", "| | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for label in ("supports", "partial", "contradicts", "not_found", "inaccessible", "mention"):
        lines.append(f"| {label} | " + " | ".join(str(sum(c["label"] == label for c in grades[k]["citations"])) for k in cols) + " |")
    for b in ("A", "B", "C", "D", "X", "U"):
        lines.append(f"| source bucket {b}: {task.source_buckets[b].name if b in task.source_buckets else 'unlisted'} | " + " | ".join(str(sum(c["bucket"] == b for c in grades[k]["citations"])) for k in cols) + " |")
    for k in cols:
        g = grades[k]
        lines += ["", f"## {k}", "", "### Facts stated, with the sentence that satisfied each", ""]
        lines += [f"- **{i}**: {v['quote'][:260]}" for i, v in g["items"].items() if v["label"] == "met" and v.get("quote")]
        lines += ["", "### Facts not stated, with the grader's reason", ""]
        lines += [f"- **{i}**: {v.get('note') or v.get('reason') or ''}" for i, v in g["items"].items() if v["label"] != "met"]
        lines += ["", "### Citations that did not check out", ""]
        lines += [f"- {c['label']}: {c['claim'][:200]} -> {c['url']} ({c.get('reason', '')[:160]})" for c in g["citations"] if c["label"] in ("partial", "contradicts", "not_found")] or ["- none"]
        if g.get("points_summary"):
            lines += ["", "### Gold points stated wrongly", ""] + ([f"- **{w['id']}** {w['must'][:200]} ({w['authority'][:60]}). Report says: {w['quote'][:240]}" for w in g["points_summary"]["wrong"]] or ["- none"])
            pts = {p["id"]: p for p in task.points}
            miss = [i for i, v in g["points"].items() if v["label"] == "absent" and pts[i]["importance"] == "critical"]
            lines += ["", "### Critical gold points not stated", ""] + ([f"- **{i}** [{pts[i]['row']} / {pts[i]['col']}] {pts[i]['must'][:220]}" for i in miss] or ["- none"])
        lines += ["", "### Statements the named code section does not support", ""]
        lines += [f"- {a['label']} ({', '.join(a['sections'])}; {a['basis']}): {a['quote'][:220]} ({a.get('reason', '')[:180]})"
                  for a in g.get("authorities", []) if a["label"] in ("partial", "contradicts", "not_found")] or ["- none"]
        lines += ["", "### False claims stated", ""] + ([f"- {f}" for f in g["reported"]["false_claims_made"]] or ["- none"])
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
