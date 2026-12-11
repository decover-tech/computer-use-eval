"""Detailed gold: a long list of verified legal points, each placed in a grid cell (scenario x question).

A point is `stated`, `wrong` or `absent` in a report. From those labels come the coverage grid, completeness
(importance-weighted share of points stated), the count of errors, currency and meeting readiness.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import report as rp

WEIGHT = {"critical": 3.0, "important": 1.0, "minor": 0.0}   # minor points are reported as depth, not scored
GRID_COLS = ("deadlines", "who_pays", "fault", "damages")
LABELS = ("stated", "wrong", "absent")
BATCH = 20

POINT_INSTRUCTIONS = """For each point decide how the report treats it.
- "stated": the report states the core rule in `must`, correctly. Equivalent wording counts, and so does naming the statute, case or doctrine together with the rule. `detail` is extra: leaving it out is fine. For a point about what to ask the client or have her bring, the report's questions or document list must include it in substance.
- "wrong": the report affirmatively states a rule of law that cannot be true if the point is true: the opposite rule, a materially different number or deadline for the same rule, or one of `wrong_versions`. Be sure before using it. These are NOT wrong, they are "absent" or "stated":
  - leaving the point out, or stating only part of it;
  - stating the law as it stands today when the point is about a change that takes effect later (see `effective`);
  - advice that is more cautious than the law requires (for example obtaining a consent the statute does not demand, or complying early);
  - a difference that changes nothing for the client, such as a procedural date a day or two off or a loose label.
- "absent": the report does not address it, touches the topic without stating the rule, or states only part of the rule.
Give `quote`: the shortest passage copied from the report that shows it, for "stated" and "wrong" ("" for "absent").
Return {"points": [{"id": "...", "label": "stated" | "wrong" | "absent", "quote": "..."}]} with one entry per point."""


# the same decision for a task that is not about law
GENERAL_POINT_INSTRUCTIONS = """For each point decide how the report treats it.
- "stated": the report states the core fact in `must`, correctly. Equivalent wording counts. `detail` is extra: leaving it out is fine. Where `must` says that something does not exist, was not found or has not happened (no such study, no such position, not yet in force), the report states it only by saying so plainly; silence is not stating it.
- "wrong": the report affirmatively states something that cannot be true if the point is true: the opposite, a materially different number, date, code or name for the same thing, or one of `wrong_versions`. Be sure before using it. These are NOT wrong, they are "absent" or "stated":
  - leaving the point out, or stating only part of it;
  - stating the position as it stands today when the point is about a change that takes effect later (see `effective`);
  - a figure rounded, or a loose label, that changes nothing for the reader.
- "absent": the report does not address it, touches the topic without stating the fact, or states only part of it.
Give `quote`: the shortest passage copied from the report that shows it, for "stated" and "wrong" ("" for "absent").
Return {"points": [{"id": "...", "label": "stated" | "wrong" | "absent", "quote": "..."}]} with one entry per point."""


DISCLAIMER_INSTRUCTIONS = """Find every place where the report says it could not verify, confirm, find or determine a point of law, or leaves a rule open as unknown or unchecked.
For each, decide whether it is about a rule in the list of points. Those points are settled law stated in the cited authority, so a report that disclaims one of them has skipped something it could have found.
A report saying a FACT about the client is unknown is not a disclaimer. A point marked as genuinely unsettled by the report is listed only if it matches a point in the list.
Return {"disclaimers": [{"quote": "passage copied from the report", "point_id": "id of the matching point, or null"}]}."""


def disclaimer_pass(judge, points: list[dict], md: str) -> list[dict]:
    """What the report says it could not confirm, matched to verified critical and important points that are not unsettled."""
    from .grade import ask
    basic = [p for p in points if scored(p) and WEIGHT[p["importance"]] > 0 and not p.get("contestable") and p["col"] != "intake"]
    obj = ask(judge, DISCLAIMER_INSTRUCTIONS, {"points": [{"id": p["id"], "rule": p["must"]} for p in basic]}, "report", md,
              lambda o: [] if isinstance(o.get("disclaimers"), list) else ["no `disclaimers` list"])
    ids, report_n = {p["id"]: p for p in basic}, rp.norm(md)
    return [{"quote": d["quote"], "point_id": d.get("point_id") if d.get("point_id") in ids else None,
             "rule": ids[d["point_id"]]["must"] if d.get("point_id") in ids else None}
            for d in obj["disclaimers"] if isinstance(d, dict) and d.get("quote") and rp.norm(d["quote"]) in report_n]


def scored(p: dict) -> bool:
    return bool(p.get("verified")) and not p["must"].startswith("FALSE:")


def points_pass(judge, points: list[dict], md: str, passes: int = 1, workers: int = 8, instructions: str = POINT_INSTRUCTIONS) -> dict:
    """Label every verified point. With several passes the majority label wins; a tie counts as absent."""
    from .grade import _need, ask
    pts = [p for p in points if scored(p)]
    report_n = rp.norm(md)
    batches = [pts[i:i + BATCH] for i in range(0, len(pts), BATCH)]

    def one(batch):
        ids = [p["id"] for p in batch]
        payload = {"points": [{"id": p["id"], "must": p["must"], **({"detail": p["detail"]} if p.get("detail") else {}),
                               **({"wrong_versions": p["wrong_versions"][:4]} if p.get("wrong_versions") else {}), **({"effective": p["effective"]} if p.get("effective") else {})} for p in batch]}
        obj = ask(judge, instructions, payload, "report", md, lambda o: _need(o, "points", "id", ids, LABELS))
        out = {}
        for r in obj["points"]:
            if r["id"] in ids:
                quote = (r.get("quote") or "").strip()
                # a label without a real passage from the report behind it is not evidence
                out[r["id"]] = (r["label"] if r["label"] == "absent" or (quote and rp.norm(quote) in report_n) else "absent", quote)
        return out

    with ThreadPoolExecutor(max_workers=workers) as pool:
        runs = list(pool.map(one, [b for _ in range(passes) for b in batches]))
    votes: dict[str, list] = {}
    for r in runs:
        for i, v in r.items():
            votes.setdefault(i, []).append(v)
    out = {}
    for i, vs in votes.items():
        labels = [l for l, _ in vs]
        top = max(LABELS, key=labels.count)
        label = top if labels.count(top) * 2 > len(vs) else "absent"
        out[i] = {"label": label, "quote": next((q for l, q in vs if l == label), ""), "votes": "/".join(str(labels.count(l)) for l in LABELS)}
    return out


def summarise(points: list[dict], res: dict, cols=GRID_COLS) -> dict:
    """Counts and measures from the point labels. Every measure is (passed, total) so the roll-up can score it."""
    pts = [p for p in points if scored(p) and p["id"] in res]
    # where the law is unsettled, a report taking the other view is not marked wrong
    lab = lambda p: "absent" if res[p["id"]]["label"] == "wrong" and p.get("contestable") else res[p["id"]]["label"]
    w = lambda p: WEIGHT[p["importance"]]
    recall = lambda sel: (round(sum(w(p) for p in sel if lab(p) == "stated"), 1), round(sum(w(p) for p in sel), 1))
    grid_pts = [p for p in pts if p["col"] in cols]
    rows = sorted({p["row"] for p in grid_pts})
    grid = {r: {c: {"stated": sum(lab(p) == "stated" for p in cell), "wrong": sum(lab(p) == "wrong" for p in cell), "of": len(cell),
                    "weighted": recall(cell)}
                for c in cols for cell in [[p for p in grid_pts if p["row"] == r and p["col"] == c and w(p) > 0]]} for r in rows}
    intake = [dict(p, importance="important" if p["importance"] == "minor" else p["importance"]) for p in pts if p["col"] == "intake"]
    return {
        "measures": {"Completeness": recall(grid_pts), "Up to date": recall([p for p in pts if p["col"] == "changes"]),
                     "Ready for the client meeting": (sum(lab(p) == "stated" for p in intake), len(intake))},
        "grid": grid,
        "counts": {k: {"stated": sum(lab(p) == "stated" for p in sel), "wrong": sum(lab(p) == "wrong" for p in sel), "of": len(sel)}
                   for k, sel in (("critical", [p for p in pts if p["importance"] == "critical"]), ("important", [p for p in pts if p["importance"] == "important"]),
                                  ("minor", [p for p in pts if p["importance"] == "minor"]), ("traps", [p for p in pts if p.get("kind") == "trap"]), ("all", pts))},
        # one mistaken sentence is one error, however many gold points it runs against
        "wrong": list({rp.norm(res[p["id"]]["quote"]): {"id": p["id"], "must": p["must"], "quote": res[p["id"]]["quote"], "authority": p["authority"]}
                       for p in pts if lab(p) == "wrong"}.values()),
        "split_votes": sum(max(map(int, res[p["id"]]["votes"].split("/"))) < sum(map(int, res[p["id"]]["votes"].split("/"))) for p in pts),
        "found_by_no_product_before": sum(lab(p) == "stated" and not p.get("raised_by") for p in pts),
    }
