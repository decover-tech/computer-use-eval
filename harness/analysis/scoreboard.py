"""The release scoreboard: one row per task and one row per gate (decover-computer-v1 PLAN section 1.2).

Uses each task's latest scored run for the system. Quality is reported on the harness 0-100 scale and as /10.
"Compliance" is the rubric checklist completion as /10 (the rubric items encode the prompt's explicit requirements),
alongside whether every explicit expectation (Task.expect) passed.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from statistics import median

from ..models import RunRecord, ScoreRecord, Task
from ..util import parse_iso

START, END = "<!-- scoreboard:start -->", "<!-- scoreboard:end -->"
GATES = [
    # (label, Phase 1 target, final target)
    ("Public research (median /10)", "≥ 8.0", "≥ 8.5"),
    ("Legal research (median /10)", "≥ 8.0", "≥ 8.5"),
    ("Deliverables (median /10)", "—", "≥ 8.5"),
    ("Pairwise win + tie", "—", "≥ 60%"),
    ("Sourcing (min /10)", "≥ 8", "≥ 8"),
    ("Prompt compliance (min /10)", "≥ 9", "≥ 9"),
    ("Citation support rate", "≥ 90%", "≥ 90%"),
    ("Fabricated sources", "0", "0"),
    ("Matter/local claim accuracy", "≥ 95%", "≥ 95%"),
    ("Visual defects in files", "—", "0"),
    ("First activity p50", "≤ 2 s", "≤ 2 s"),
    ("Light / Medium / High p50", "30 s / 3 min / 12 min", "same"),
    ("Sources read at High (median)", "≥ 40", "≥ 40"),
    ("Runs with tokens and cost", "100%", "100%"),
]


def categories(task: Task) -> set[str]:
    if task.scope and task.scope.matter_id:
        return {"matter"}
    if task.scope and task.scope.fixture_folder:
        return {"local"}
    out = set()
    if task.type == "A":
        out.add("deliverable")
    out.add("legal" if task.persona == "Legal" else "public")
    return out


def latest_rows(runs_dir: Path, scores_dir: Path, tasks: dict[str, Task], system: str, pairwise_dir: Path | None = None) -> list[dict]:
    best: dict[str, tuple[RunRecord, ScoreRecord]] = {}
    for rp in sorted(runs_dir.glob("*/run.json")):
        run = RunRecord.model_validate_json(rp.read_text())
        sp = scores_dir / f"{run.run_id}.json"
        if run.system_id != system or run.task_id not in tasks or not sp.exists():
            continue
        if run.task_id not in best or run.submit_utc > best[run.task_id][0].submit_utc:
            best[run.task_id] = (run, ScoreRecord.model_validate_json(sp.read_text()))
    rows = []
    for tid, (run, sc) in sorted(best.items()):
        u = run.usage or {}
        secs = (parse_iso(run.end_utc) - parse_iso(run.submit_utc)).total_seconds()
        tokens = sum((u.get("tokens") or {}).values()) if isinstance(u.get("tokens"), dict) else None
        pw = None
        if pairwise_dir is not None and (pairwise_dir / f"{run.run_id}.json").exists():
            pw = [r["outcome"] for r in json.loads((pairwise_dir / f"{run.run_id}.json").read_text()).values()]
        rows.append({
            "task": tid, "type": tasks[tid].type, "split": tasks[tid].split, "cats": categories(tasks[tid]), "run": run.run_id,
            "state": run.terminal_state, "quality": sc.final_quality, "usable": sc.usable,
            "sourcing": round(sc.dimensions["D2"] * 2.5, 1) if "D2" in sc.dimensions else None,
            "compliance": round(10 * float(sc.provenance.get("checklist_score", 0)), 1) if tasks[tid].is_research else round(sc.final_quality / 10, 1),
            "expect_ok": not sc.expectations, "support": sc.support.get("support_rate"),
            "fabricated": len(sc.support.get("suspected_fabricated", [])) + int(any("fabricated_source" == f for f in sc.critical_flags)),
            "defects": sum(len(r.get("defects", [])) for r in sc.visual.values()),
            "accuracy": sc.agent.get("accuracy"), "pairwise": pw, "secs": round(secs),
            "first": u.get("first_activity_s"), "effort": (u.get("effort") or {}).get("resolved"),
            "sources": u.get("sources_read"), "tokens": tokens, "cost": u.get("cost_usd"),
            "failures": sc.usable_failures,
        })
    return rows


def _med(xs):
    xs = [x for x in xs if x is not None]
    return median(xs) if xs else None


def _fmt(x, kind=""):
    if x is None:
        return "—"
    if kind == "pct":
        return f"{100 * x:.0f}%"
    if kind == "secs":
        return f"{x:.0f} s" if x < 120 else f"{x / 60:.1f} min"
    return f"{x:.1f}" if isinstance(x, float) else str(x)


def gate_values(rows: list[dict]) -> dict[str, str]:
    q = lambda cat: _fmt(_med([r["quality"] / 10 for r in rows if cat in r["cats"]]))
    pw = [o for r in rows for o in (r["pairwise"] or [])]
    support = [r["support"] for r in rows if r["support"] is not None]
    by_effort = {e: _med([r["secs"] for r in rows if r["effort"] == e]) for e in ("low", "medium", "high")}
    high_sources = _med([r["sources"] for r in rows if r["effort"] == "high"])
    priced = sum(1 for r in rows if r["tokens"] and r["cost"] is not None)
    return {
        GATES[0][0]: q("public"), GATES[1][0]: q("legal"), GATES[2][0]: q("deliverable"),
        GATES[3][0]: f"{100 * sum(o in ('win', 'tie') for o in pw) / len(pw):.0f}% ({len(pw)})" if pw else "—",
        GATES[4][0]: _fmt(min((r["sourcing"] for r in rows if r["sourcing"] is not None), default=None)),
        GATES[5][0]: _fmt(min((r["compliance"] for r in rows if r["compliance"] is not None), default=None)) + f" (expectations met {sum(r['expect_ok'] for r in rows)}/{len(rows)})",
        GATES[6][0]: _fmt(sum(support) / len(support), "pct") if support else "—",
        GATES[7][0]: str(sum(r["fabricated"] for r in rows)),
        GATES[8][0]: _fmt(min((r["accuracy"] for r in rows if r["accuracy"] is not None), default=None), "pct"),
        GATES[9][0]: str(sum(r["defects"] for r in rows)),
        GATES[10][0]: _fmt(_med([r["first"] for r in rows]), "secs"),
        GATES[11][0]: " / ".join(_fmt(by_effort[e], "secs") for e in ("low", "medium", "high")),
        GATES[12][0]: _fmt(high_sources),
        GATES[13][0]: f"{100 * priced / len(rows):.0f}%" if rows else "—",
    }


def render(rows: list[dict], system: str, title: str) -> str:
    vals = gate_values(rows)
    L = [f"**{title}** — system `{system}`, {len(rows)} tasks, latest scored run each.", "",
         "| Gate (PLAN §1.2) | Measured | Phase 1 | V1 |", "|---|---|---|---|"]
    L += [f"| {g} | {vals[g]} | {p1} | {v1} |" for g, p1, v1 in GATES]
    L += ["", "| Task | Split | State | /100 | /10 | Usable | Support | Fab. | Defects | Accuracy | Pairwise | Time | First | Effort | Tokens | Cost |",
          "|---|---|---|---:|---:|---|---:|---:|---:|---:|---|---:|---:|---|---:|---:|"]
    for r in rows:
        L.append(f"| {r['task']} | {r['split']} | {r['state']} | {r['quality']:.0f} | {r['quality'] / 10:.1f} | {'yes' if r['usable'] else 'no'} | "
                 f"{_fmt(r['support'], 'pct')} | {r['fabricated']} | {r['defects']} | {_fmt(r['accuracy'], 'pct')} | "
                 f"{'/'.join(r['pairwise']) if r['pairwise'] else '—'} | {_fmt(r['secs'], 'secs')} | {_fmt(r['first'], 'secs')} | "
                 f"{r['effort'] or '—'} | {r['tokens'] or '—'} | {('$' + format(r['cost'], '.2f')) if r['cost'] is not None else '—'} |")
    return "\n".join(L)


def write_into(status: Path, text: str) -> None:
    doc = status.read_text()
    if START not in doc or END not in doc:
        raise ValueError(f"{status} has no {START} ... {END} block")
    status.write_text(re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: f"{START}\n{text}\n{END}", doc, count=1, flags=re.S))
