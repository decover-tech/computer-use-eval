"""Head-to-head comparison: every task, every system, one score out of ten.

For each system, each task's latest scored run (as the scoreboard picks it). Tasks
are grouped by use case; each system gets a mean per use case and overall, over
the tasks it was run on. With ``before``, a system is also shown against its own
latest run before that instant, so a change can be read as before and after.

Scores are the harness's final quality (0-100) over ten, from a panel of two judges
outside the system's own model family: OpenAI and Gemini for Decover, Claude and
Perplexity; Gemini and Claude for GPT. Because the panels differ, ``common_judge``
also scores every run from one judge that is outside every system's family (its
stored verdict, through the same scoring), so the systems can be read side by side
on one yardstick. A system that cannot run a task (a private matter, local files)
has no score there, never a zero.

Writes compare.md, compare.json and compare.html (a self-contained page with a
chart) into ``out``. Nothing in them is answer text: task ids, scores, times, cost.
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from statistics import mean, median

from typing import Callable, Optional

from ..models import RunRecord, ScoreRecord, Task
from ..util import parse_iso
from .scoreboard import latest_rows

USE_CASES = [
    "Legal research",
    "Public research",
    "Deliverables (deck, memo, PDF)",
    "Matter documents",
    "Local folders",
]
#: Colours for up to five systems, in order (bars, legend).
PALETTE = ["#2563eb", "#d97706", "#059669", "#7c3aed", "#dc2626"]


def use_case(task: Task) -> str:
    if task.scope and task.scope.matter_id:
        return "Matter documents"
    if task.scope and task.scope.fixture_folder:
        return "Local folders"
    if any(a.kind in ("pptx", "docx", "pdf", "xlsx") for a in task.required_artifacts):
        return "Deliverables (deck, memo, PDF)"
    return "Legal research" if task.persona == "Legal" else "Public research"


def _before_rows(runs_dir: Path, scores_dir: Path, tasks: dict[str, Task], system: str, before: datetime) -> dict[str, float]:
    """Each task's latest scored run for ``system`` submitted before ``before``: quality /10."""
    best: dict[str, tuple] = {}
    for rp in sorted(runs_dir.glob("*/run.json")):
        run = RunRecord.model_validate_json(rp.read_text())
        sp = scores_dir / f"{run.run_id}.json"
        if run.system_id != system or run.task_id not in tasks or not sp.exists():
            continue
        if parse_iso(run.submit_utc) >= before:
            continue
        if run.task_id not in best or run.submit_utc > best[run.task_id][0].submit_utc:
            best[run.task_id] = (run, ScoreRecord.model_validate_json(sp.read_text()))
    return {tid: round(sc.final_quality / 10, 1) for tid, (_, sc) in best.items()}


def one_judge_quality(root: Path, tasks: dict[str, Task], rubric_dirs: list[Path], judge_id: str) -> Callable[[str], Optional[float]]:
    """A run's final quality (0-100) from one judge's stored verdict alone, scored as
    the panel's is; None when that judge did not score the run."""
    from ..extract import extract_text
    from ..judges.panel import aggregate
    from ..runner import find_rubric
    from ..scoring import score_run
    from ..validators.artifacts import validate_bundle

    def quality(run_id: str) -> Optional[float]:
        path = root / "judgments" / run_id / f"{judge_id}.json"
        if not path.exists():
            return None
        verdict = json.loads(path.read_text())
        if not verdict.get("ok"):
            return None
        run = RunRecord.model_validate_json((root / "runs" / run_id / "run.json").read_text())
        task = tasks[run.task_id]
        rubric = find_rubric(task, list(reversed(rubric_dirs)))
        # One judge: each item's score is its own median.
        own = {"items": [{"item_id": i["item_id"], "allowed_scores": [i["score"]]} for i in verdict["parsed"]["items"]]}
        validation = validate_bundle(root / "runs" / run_id / "bundle", [r.model_dump() for r in task.required_artifacts], extract_text)
        return score_run(task, rubric, run, aggregate([verdict], rubric, own), validation).final_quality

    return quality


def build(runs_dir: Path, scores_dir: Path, tasks: dict[str, Task], systems: list[str], before: datetime | None = None,
          common: Optional[Callable[[str], Optional[float]]] = None, common_name: str = "") -> dict:
    by_system = {s: {r["task"]: r for r in latest_rows(runs_dir, scores_dir, tasks, s)} for s in systems}
    task_ids = sorted({t for rows in by_system.values() for t in rows}, key=lambda t: (USE_CASES.index(use_case(tasks[t])), t))
    rows = []
    for tid in task_ids:
        scores = {s: round(by_system[s][tid]["quality"] / 10, 1) if tid in by_system[s] else None for s in systems}
        present = {s: v for s, v in scores.items() if v is not None}
        top = max(present.values()) if present else None
        rows.append({
            "task": tid, "use_case": use_case(tasks[tid]), "persona": tasks[tid].persona,
            "scores": scores,
            "best": [s for s, v in present.items() if v == top] if len(present) > 1 else [],
            "usable": {s: by_system[s][tid]["usable"] if tid in by_system[s] else None for s in systems},
            "secs": {s: by_system[s][tid]["secs"] if tid in by_system[s] else None for s in systems},
            "cost": {s: by_system[s][tid]["cost"] if tid in by_system[s] else None for s in systems},
            "support": {s: by_system[s][tid]["support"] if tid in by_system[s] else None for s in systems},
        })
        if common is not None:
            graded = {s: common(by_system[s][tid]["run"]) if tid in by_system[s] else None for s in systems}
            rows[-1]["common"] = {s: None if v is None else round(v / 10, 1) for s, v in graded.items()}

    def avg(values):
        values = [v for v in values if v is not None]
        return round(mean(values), 1) if values else None

    summary = {}
    for case in USE_CASES + ["Overall"]:
        picked = [r for r in rows if case == "Overall" or r["use_case"] == case]
        if not picked:
            continue
        summary[case] = {
            s: {
                "mean": avg(r["scores"][s] for r in picked),
                "tasks": sum(r["scores"][s] is not None for r in picked),
                "usable": sum(bool(r["usable"][s]) for r in picked),
                "wins": sum(s in r["best"] for r in picked),
                "median_secs": _median([r["secs"][s] for r in picked]),
                "cost": round(sum(r["cost"][s] or 0 for r in picked), 2),
                **({"common_mean": avg(r["common"][s] for r in picked)} if common is not None else {}),
            }
            for s in systems
        }
    out = {"generated": datetime.utcnow().isoformat(timespec="seconds") + "Z", "systems": systems,
           "rows": rows, "summary": summary, **({"common_judge": common_name} if common is not None else {})}
    if before is not None:
        first = systems[0]
        earlier = _before_rows(runs_dir, scores_dir, tasks, first, before)
        out["before"] = {"system": first, "cutoff": before.isoformat(), "scores": earlier}
    return out


def _median(values):
    values = [v for v in values if v is not None]
    return median(values) if values else None


def _cell(v) -> str:
    return "—" if v is None else f"{v:.1f}"


def markdown(data: dict, names: dict[str, str]) -> str:
    systems = data["systems"]
    L = [f"# Head-to-head: {' vs '.join(names.get(s, s) for s in systems)}", "",
         f"Generated {data['generated']}. Each score is the latest scored run, out of 10, from two judges outside the "
         "system's own model family (OpenAI and Gemini; Gemini and Claude for GPT). — means the system did not run that "
         "task (private data is never sent to other tools).", "",
         "## By use case (mean /10; tasks run; usable; best on)", "",
         "| Use case | " + " | ".join(names.get(s, s) for s in systems) + " |",
         "|---|" + "---|" * len(systems)]
    for case, per in data["summary"].items():
        cells = []
        for s in systems:
            p = per[s]
            cells.append("—" if p["mean"] is None else f"**{p['mean']:.1f}** ({p['tasks']} run, {p['usable']} usable, best on {p['wins']})")
        L.append(f"| {case} | " + " | ".join(cells) + " |")
    if data.get("common_judge"):
        L += ["", f"## Same judge for every system: {data['common_judge']} (mean /10)", "",
              "| Use case | " + " | ".join(names.get(s, s) for s in systems) + " |", "|---|" + "---:|" * len(systems)]
        for case, per in data["summary"].items():
            L.append(f"| {case} | " + " | ".join(_cell(per[s].get("common_mean")) for s in systems) + " |")
    L += ["", "## Every task (/10; ★ best)", "",
          "| Task | Use case | " + " | ".join(names.get(s, s) for s in systems) + " |",
          "|---|---|" + "---:|" * len(systems)]
    for r in data["rows"]:
        cells = [(_cell(r["scores"][s]) + (" ★" if s in r["best"] else "")) for s in systems]
        L.append(f"| {r['task']} | {r['use_case']} | " + " | ".join(cells) + " |")
    if data.get("before"):
        b = data["before"]
        first = b["system"]
        L += ["", f"## {names.get(first, first)}: before ({b['cutoff']}) and after", "",
              "| Task | Before | After | Change |", "|---|---:|---:|---:|"]
        for r in data["rows"]:
            was, now = b["scores"].get(r["task"]), r["scores"][first]
            change = "—" if was is None or now is None else f"{now - was:+.1f}"
            L.append(f"| {r['task']} | {_cell(was)} | {_cell(now)} | {change} |")
    L += ["", "## Time and cost (median time per task; total cost)", "",
          "| Use case | " + " | ".join(names.get(s, s) for s in systems) + " |", "|---|" + "---|" * len(systems)]
    for case, per in data["summary"].items():
        cells = []
        for s in systems:
            p = per[s]
            t = p["median_secs"]
            cells.append("—" if t is None else f"{t / 60:.1f} min · ${p['cost']:.2f}")
        L.append(f"| {case} | " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n"


def _chart(data: dict, names: dict[str, str]) -> str:
    """Grouped horizontal bars: mean /10 per use case per system, inline SVG."""
    systems, cases = data["systems"], list(data["summary"])
    bar, gap, label_w, width = 14, 10, 230, 760
    scale = (width - label_w - 60) / 10
    height = len(cases) * (len(systems) * bar + gap) + 40
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Mean score out of 10 by use case" '
             f'style="width:100%;max-width:{width}px;font:12px system-ui,sans-serif">']
    y = 10
    for case in cases:
        parts.append(f'<text x="0" y="{y + len(systems) * bar / 2 + 4}" fill="currentColor">{html.escape(case)}</text>')
        for i, s in enumerate(systems):
            v = data["summary"][case][s]["mean"]
            w = (v or 0) * scale
            colour = PALETTE[i % len(PALETTE)]
            parts.append(f'<rect x="{label_w}" y="{y + i * bar}" width="{w:.1f}" height="{bar - 3}" rx="2" fill="{colour}"/>')
            parts.append(f'<text x="{label_w + w + 6}" y="{y + i * bar + bar - 5}" fill="currentColor">'
                         f'{"—" if v is None else f"{v:.1f}"}</text>')
        y += len(systems) * bar + gap
    for i, s in enumerate(systems):
        x = label_w + i * 170
        parts.append(f'<rect x="{x}" y="{height - 18}" width="10" height="10" fill="{PALETTE[i % len(PALETTE)]}"/>'
                     f'<text x="{x + 14}" y="{height - 9}" fill="currentColor">{html.escape(names.get(s, s))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def html_page(data: dict, names: dict[str, str], md: str) -> str:
    def table(lines: list[str]) -> str:
        rows = [ln.strip("|").split("|") for ln in lines if ln.startswith("|") and not set(ln) <= set("|-: ")]
        head, body = rows[0], rows[1:]
        th = "".join(f"<th>{html.escape(c.strip())}</th>" for c in head)
        trs = "".join("<tr>" + "".join(f"<td>{html.escape(c.strip()).replace('**', '')}</td>" for c in r) + "</tr>" for r in body)
        return f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>"

    sections, current, title = [], [], ""
    for line in md.splitlines():
        if line.startswith("## "):
            if current:
                sections.append((title, current))
            title, current = line[3:], []
        elif line.startswith("|"):
            current.append(line)
    if current:
        sections.append((title, current))
    body = "".join(f"<h2>{html.escape(t)}</h2>{table(rows)}" for t, rows in sections)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Head-to-head comparison</title>
<style>
:root{{--bg:#fff;--fg:#111827;--muted:#6b7280;--line:#e5e7eb}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b0f17;--fg:#e5e7eb;--muted:#9ca3af;--line:#1f2937}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,sans-serif;margin:0;padding:24px 16px;max-width:1100px;margin-inline:auto}}
h1{{font-size:22px}} h2{{font-size:16px;margin-top:28px}} p{{color:var(--muted)}}
table{{border-collapse:collapse;width:100%;display:block;overflow-x:auto}} th,td{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;white-space:nowrap}}
</style></head><body>
<h1>Head-to-head: {html.escape(' vs '.join(names.get(s, s) for s in data['systems']))}</h1>
<p>Generated {html.escape(data['generated'])}. Scores out of 10 from two judges outside each system's model family{html.escape(f"; one table also scores every system with {data['common_judge']} alone" if data.get('common_judge') else '')}. — means not run (private data is never sent to other tools).</p>
{_chart(data, names)}
{body}
</body></html>"""


def write(out: Path, data: dict, names: dict[str, str]) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    md = markdown(data, names)
    (out / "compare.md").write_text(md)
    (out / "compare.json").write_text(json.dumps(data, indent=1, default=str))
    (out / "compare.html").write_text(html_page(data, names, md))
    return out
