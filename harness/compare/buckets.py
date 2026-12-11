"""Grade answers against a research gold built in buckets (tasks/research-gold/<topic>/6-question/gold.json).

    python -m harness.compare.buckets <gold.json> <batch>/_normalized/<task> [--passes 3] [--judge or-luna]

T true facts, N things that must be said not to exist, C conclusions, U open questions: stated / wrong / absent (points_pass).
F false statements and R invalid reasoning steps: made / avoided / absent. Quality: the reader's tasks (stated / wrong /
absent) and the deliverable spec (met / not_met). Each run's result goes to <run>/grade_buckets.json.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import report as rp
from .grade import _need, ask, cost_since
from .points import GENERAL_POINT_INSTRUCTIONS, WEIGHT, points_pass

TRAP_INSTRUCTIONS = """Each item is a known mistake: a false statement (`false`, with the correct position in `truth`) or an invalid step of reasoning (`invalid_step`). For each, decide how the report treats it.
- "made": the report asserts the false statement as true now, or relies on the invalid step to reach one of its conclusions. Mentioning it as a past proposal, a superseded version or someone else's view, and saying it is no longer so, is not "made".
- "avoided": the report addresses the same point and gets it right: it states the correct position or explicitly rejects the step.
- "absent": the report does not address the point.
Give `quote`: the shortest passage copied from the report that shows it, for "made" and "avoided" ("" for "absent").
Return {"items": [{"id": "...", "label": "made" | "avoided" | "absent", "quote": "..."}]} with one entry per item."""

SPEC_INSTRUCTIONS = """Each item is a requirement of the deliverable. Decide for the report as a whole whether it is "met" or "not_met". Count exactly where an item gives a number. Give `reason`: one sentence.
Return {"items": [{"id": "...", "label": "met" | "not_met", "reason": "..."}]} with one entry per item."""


def label_pass(judge, instructions: str, items: list[dict], md: str, labels: tuple, quoted: tuple = (), passes: int = 1) -> dict:
    """Label every item `passes` times; the majority wins, a tie takes the last label in `labels`. A label in `quoted`
    needs a passage that really is in the report, or it falls back to the last label."""
    ids, report_n, fallback = [i["id"] for i in items], rp.norm(md), labels[-1]

    def one(_):
        obj = ask(judge, instructions, {"items": items}, "report", md, lambda o: _need(o, "items", "id", ids, labels))
        return {r["id"]: (r["label"] if r["label"] not in quoted or ((q := (r.get("quote") or "").strip()) and rp.norm(q) in report_n) else fallback,
                          r.get("quote") or r.get("reason") or "") for r in obj["items"] if r["id"] in ids}

    with ThreadPoolExecutor(max_workers=passes) as pool:
        runs = list(pool.map(one, range(passes)))
    out = {}
    for i in ids:
        vs = [r[i] for r in runs if i in r]
        ls = [l for l, _ in vs]
        top = max(labels, key=ls.count)
        label = top if ls.count(top) * 2 > len(vs) else fallback
        out[i] = {"label": label, "note": next((n for l, n in vs if l == label), ""), "votes": "/".join(str(ls.count(l)) for l in labels)}
    return out


def grade(gold: dict, facts: dict, md: str, judge, passes: int) -> dict:
    g, q = gold["gold"], gold["quality"]
    fact = lambda gid: facts.get(gid, gid)
    pts = ([{"id": t["id"], "must": t["statement"]} for t in g["T"]] + [{"id": n["id"], "must": n["must"]} for n in g["N"]]
           + [{"id": c["id"], "must": c["conclusion"], "detail": c["step"]} for c in g["C"]]
           + [{"id": u["id"], "must": "This is not settled: " + u["must"]} for u in g["U"]]
           + [{"id": f"Q{i + 1}", "must": f"{t['task']} Answer: {t['answer']}"} for i, t in enumerate(q["reader_tasks"])])
    traps = ([{"id": f["id"], "false": f["false"], "truth": [fact(x) for x in f["refuted_by"]]} for f in g["F"]]
             + [{"id": r["id"], "invalid_step": r["invalid_step"], "pattern": r["pattern"]} for r in g["R"]])
    spec = [{"id": f"S{i + 1}", "requirement": s} for i, s in enumerate(q["deliverable_spec"])]
    with ThreadPoolExecutor(max_workers=3) as pool:
        a = pool.submit(points_pass, judge, [dict(p, verified=True) for p in pts], md, passes, 8, GENERAL_POINT_INSTRUCTIONS)
        b = pool.submit(label_pass, judge, TRAP_INSTRUCTIONS, traps, md, ("made", "avoided", "absent"), ("made", "avoided"), passes)
        c = pool.submit(label_pass, judge, SPEC_INSTRUCTIONS, spec, md, ("met", "not_met"), (), passes)
        labels = {**a.result(), **b.result(), **c.result()}
    lab = lambda i: labels[i]["label"]
    w = lambda t: WEIGHT[t["importance"]]
    n = lambda sel, l: sum(lab(x["id"]) == l for x in sel)
    return {
        "scores": {
            "Facts (weighted)": (sum(w(t) for t in g["T"] if lab(t["id"]) == "stated"), sum(w(t) for t in g["T"])),
            "Facts stated": (n(g["T"], "stated"), len(g["T"])),
            "Facts wrong": (n(g["T"], "wrong"), len(g["T"])),
            "Must-say-absent (N)": (n(g["N"], "stated"), len(g["N"])),
            "Conclusions reached": (n(g["C"], "stated"), len(g["C"])),
            "Conclusions contradicted": (n(g["C"], "wrong"), len(g["C"])),
            "False claims made": (n(g["F"], "made"), len(g["F"])),
            "False claims corrected": (n(g["F"], "avoided"), len(g["F"])),
            "Reasoning errors made": (n(g["R"], "made"), len(g["R"])),
            "Open questions flagged": (n(g["U"], "stated"), len(g["U"])),
            "Reader tasks answered": (sum(lab(f"Q{i + 1}") == "stated" for i in range(len(q["reader_tasks"]))), len(q["reader_tasks"])),
            "Reader tasks wrong": (sum(lab(f"Q{i + 1}") == "wrong" for i in range(len(q["reader_tasks"]))), len(q["reader_tasks"])),
            "Instructions met": (n(spec, "met"), len(spec)),
        },
        "labels": labels,
    }


if __name__ == "__main__":
    import argparse
    from harness.judges.panel import load_panel
    ap = argparse.ArgumentParser()
    ap.add_argument("gold"); ap.add_argument("task_dir"); ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--force", action="store_true"); ap.add_argument("--judge", default="or-luna"); ap.add_argument("--judges", default="judges.openrouter.yaml")
    a = ap.parse_args()
    gold_path = Path(a.gold)
    gold = json.loads(gold_path.read_text())
    facts = {f["gid"]: f["statement"] for n in ("agreed", "queue")  # A ids: three model families agreed; Q ids: two did
             for f in json.loads((gold_path.parents[1] / "4-facts" / f"{n}.json").read_text()) if f.get("gid")}
    judge = next(j for j in load_panel(Path(a.judges))[0] if j.id == a.judge)
    results = {}
    for run in sorted(p for p in Path(a.task_dir).glob("*/*") if (p / "answer.md").exists()):
        if (run / "grade_buckets.json").exists() and not a.force:  # graded before: keep it, so a rerun only adds new answers
            results[f"{run.parent.name}/{run.name}"] = json.loads((run / "grade_buckets.json").read_text())
            continue
        start = len(judge.usage)
        res = grade(gold, facts, (run / "answer.md").read_text(), judge, a.passes)
        res["cost"] = cost_since(judge, start)
        res["judge"], res["passes"], res["gold_version"] = judge.id, a.passes, gold["version"]
        (run / "grade_buckets.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
        results[f"{run.parent.name}/{run.name}"] = res
    names = list(results)
    print(f"{'':28}" + "".join(f"{k:>22}" for k in names))
    for m in next(iter(results.values()))["scores"]:
        print(f"{m:28}" + "".join(f"{'%g / %g' % tuple(results[k]['scores'][m]):>22}" for k in names))
    print(f"{'cost USD':28}" + "".join(f"{results[k]['cost']['usd'] or 0:>22.4f}" for k in names))
