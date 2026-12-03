"""Grader for "grid" tasks: a gold table of exact values (entity x attribute), figures calculated from it,
rankings, conclusions and traps. Numbers are extracted by the judge and compared by code, within a tolerance.

Task folder: tasks/compare/<id>.grid/gold.json     Runs: runs/compare/<id>/<product>/<run>/report.md
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..util import sha256_bytes
from . import report as rp
from .collect import collect
from .grade import _need, ask, cost_since
from .points import LABELS

GRID_VERSION = "5"
BATCH = 14
POINT_PASSES = 5   # judgement calls are voted at least this many times; a figure is read once and compared by code
W = {"critical": 3.0, "important": 1.0, "minor": 0.5}
CRITERIA = (("Figures correct, of the whole grid", 25), ("Accuracy of the figures it gives", 20), ("Calculated figures", 20),
            ("Rankings and conclusions", 15), ("Traps handled", 10), ("What changed, and context", 5), ("Source quality", 5))

SOURCE_INSTRUCTIONS = """Classify this web page, cited by a research report, from its content and not from the site name.
- "primary": the original record itself: a regulatory filing or its data, a trial registry record, an official product label, a statistical agency's table or data file, a court or legislative text, or a vendor's own pricing page, documentation, service agreement or release notes.
- "official": other material published by the body responsible (a press release, an investor presentation, an agency summary or explainer).
- "secondary": news, analysis, a comparison or review site, a blog, an encyclopedia, a data aggregator.
- "other": no real content, an error page, or unrelated.
Return {"kind": "primary" | "official" | "secondary" | "other"}."""
KINDS = ("primary", "official", "secondary", "other")
# Well-known publishers of news, reference and commentary. Used only when the page itself cannot be read.
SECONDARY_HOSTS = ("wikipedia.org", "reuters.com", "bloomberg.com", "cnbc.com", "wsj.com", "ft.com", "nytimes.com", "forbes.com", "yahoo.com", "marketwatch.com",
                   "seekingalpha.com", "investopedia.com", "fool.com", "barrons.com", "businessinsider.com", "techcrunch.com", "theverge.com", "medium.com",
                   "reddit.com", "substack.com", "statista.com", "macrotrends.net", "stockanalysis.com", "healthline.com", "webmd.com", "goodrx.com",
                   "drugs.com", "medscape.com", "statnews.com", "fiercepharma.com", "utilitydive.com", "canarymedia.com", "g2.com", "stackoverflow.com")
host = lambda u: re.sub(r"^https?://(www\.)?([^/:]+).*", r"\2", u).lower()


def source_pass(judge, gold: dict, cites: list[dict], snap_dir: Path, workers: int = 6, limit: int = 80) -> dict:
    """Kind of each distinct cited page. A page on a site the gold itself was built from is primary without reading it,
    which also covers primary sites that refuse automated readers."""
    known = {host(x["source_url"]) for k in ("cells", "changes", "traps", "context_points") for x in gold.get(k, []) if x.get("source_url")}
    urls = list(dict.fromkeys(c["url"] for c in cites))[:limit]

    def one(url):
        if host(url) in known:
            return url, "primary", "gold_site"
        snap = rp.snapshot(url, snap_dir)
        if snap["access"] != "ok" or not snap["text"].strip():
            known_secondary = any(host(url) == h or host(url).endswith("." + h) for h in SECONDARY_HOSTS)
            return url, ("secondary" if known_secondary else "unknown"), ("known_publisher" if known_secondary else snap["access"])
        obj = ask(judge, SOURCE_INSTRUCTIONS, {"url": url}, "page", snap["text"][:16_000], lambda o: [] if o.get("kind") in KINDS else ["need `kind`"])
        return url, obj["kind"], "read"

    with ThreadPoolExecutor(max_workers=workers) as pool:
        res = list(pool.map(one, urls))
    kind = {u: k for u, k, _ in res}
    per_cite = [kind.get(c["url"], "unknown") for c in cites]
    return {"pages": [{"url": u, "kind": k, "basis": b} for u, k, b in res], "citations_by_kind": {k: per_cite.count(k) for k in (*KINDS, "unknown")}}

VALUE_INSTRUCTIONS = """For each requested figure, find the value the report gives for exactly that entity, measure and period.
- Return it as a number converted to the requested `unit` (for example 20.2 billion USD is 20200 when the unit is USD millions; 7.2 cents/kWh stays 7.2; a fraction 0.072 is 7.2 when the unit is percent). For a text item (an identifier, a date as YYYY-MM-DD) return the text.
- The measure must match the `definition`. A figure on a different basis (another period, adjusted instead of reported, another unit of population) still goes in `value`, and you say so in `basis`; do not silently treat it as the requested one.
- GB and GiB are one unit here, and so are TB and TiB: give the number as the report states it and never rescale between them (1 TB is 1,000 GB).
- If the report gives no value for it, return "found": false. Do not calculate a value the report does not state.
- Report the value the report gives even if it looks implausible or wrong; judging it is not your job.
Give `quote`: the passage copied from the report that contains the value ("" when not found).
Return {"figures": [{"id": "...", "found": true|false, "value": number or text or null, "basis": "as requested" or a few words on how it differs, "quote": "..."}]} with one entry per figure."""


POINT_INSTRUCTIONS = """For each point decide how the report treats it.
- "stated": the report says what `must` says: the same conclusion, comparison, change or warning, in its own words or shown plainly by its own table. Numbers inside `must` illustrate it; the report need not repeat them, and a number it does give only has to be close. `detail` is background and is not required.
- "wrong": the report says the opposite, or says one of `wrong_versions`. Leaving the point out, or covering only part of it, is not wrong.
- "absent": the report does not say it, or says only part of it.
Give `quote`: the shortest passage copied from the report that shows it, for "stated" and "wrong" ("" for "absent").
Return {"points": [{"id": "...", "label": "stated" | "wrong" | "absent", "quote": "..."}]} with one entry per point."""

ORDER_INSTRUCTIONS = """For each ranking, give the order in which the report itself places the listed entities on that measure.
Use an order the report states, or the order that follows from the report's own figures for that measure. Never use your own knowledge and never calculate a figure the report does not give.
List only the entities the report places, by their key, from first to last in the direction the ranking describes. If the report places fewer than two of them, return "found": false and an empty order.
Give `quote`: a passage copied from the report that contains one of the figures or the stated order ("" when not found).
Return {"rankings": [{"id": "...", "found": true|false, "order": ["key", ...], "quote": "..."}]} with one entry per ranking."""


def load_grid(path: Path) -> dict:
    g = json.loads(Path(path).read_text())
    names, attrs = {e["key"]: e["name"] for e in g["entities"]}, {a["key"]: a for a in g["attributes"]}
    figs = []
    for c in g["cells"]:
        if c.get("value") is None:
            continue   # "not applicable" cells are context, not something a report can get right or wrong
        a = attrs[c["attribute"]]
        figs.append({"id": f"C:{c['entity']}:{c['attribute']}", "kind": "cell", "entity": names[c["entity"]], "measure": a["name"], "definition": a.get("definition", ""),
                     "unit": c.get("unit") or a.get("unit", ""), "period": c.get("period", ""), "gold": {**c, "sign_free": a.get("sign_free")}, "weight": 1.0, "verified": c.get("verified", True)})
    for d in g["derived"]:
        figs.append({"id": f"D:{d['key']}", "kind": "derived", "entity": "", "measure": d["statement"], "definition": d.get("formula", ""), "unit": d.get("unit", ""),
                     "period": "", "gold": d, "weight": W.get(d.get("importance"), 1.0), "verified": True})
    def rank_must(r):
        order = r.get("order") or []
        if len(order) < 2 or not all(k in names for k in order):
            return {"must": r["statement"]}
        # either end may also be the entity it is tied with, or the one an accepted alternative basis puts there
        ends = lambda i: {o[i] for o in (order, r.get("order_with_first_accepted_alternative") or order)} | {k for t in r.get("ties") or [] if order[i] in t for k in t}
        short = lambda k: re.split(r"[,(]| - ", names[k])[0].strip()
        what = re.split(r"[:.(]", r["statement"])[0].strip()
        return {"must": f"{what}: places {short(order[0])} first and {short(order[-1])} last (or says the same in other words, such as highest and lowest).",
                "detail": "Full order: " + ", ".join(short(k) for k in order) + ". " + r["statement"],
                "order": order, "first": sorted(ends(0)), "last": sorted(ends(-1)), "what": r["statement"], "entities": {k: names[k] for k in order}}
    pts = ([{"id": f"R:{r['key']}", "group": "rank", **rank_must(r), "importance": r.get("importance", "important")} for r in g.get("rankings", [])]
           + [{"id": f"K:{c['key']}", "group": "rank", "must": c["statement"], "importance": c.get("importance", "important")} for c in g.get("conclusions", [])]
           + [{"id": f"T:{t['key']}", "group": "trap", "must": f"Gets this right or warns about it: {t['right']}", "detail": t["description"], "wrong_versions": [t["wrong"]], "importance": "important"} for t in g.get("traps", [])]
           + [{"id": f"H:{c['key']}", "group": "context", "must": c["statement"], "importance": c.get("importance", "important")} for c in g.get("changes", [])]
           + [{"id": f"X:{c['key']}", "group": "context", "must": c["statement"], "importance": c.get("importance", "minor")} for c in g.get("context_points", [])])
    return {"gold": g, "figures": figs, "points": pts}


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"\s*\(?(-?[\d,]*\.?\d+)\)?\s*%?\s*", str(v))
    return float(m.group(1).replace(",", "")) * (-1 if str(v).strip().startswith("(") else 1) if m else None


def _date(v):
    """A date however it is written (2026-03-19, 19 Mar 2026, March 19, 2026), or None."""
    from datetime import datetime
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", str(v or "").replace(",", " ").strip())
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(" ".join(t.split()), fmt).date()
        except ValueError:
            pass
    return None


def matches(gold: dict, got) -> str | None:
    """"primary" if the value equals the gold figure, "accepted" if it equals a recorded alternative, else None."""
    cands = [("primary", gold["value"])] + [("accepted", a["value"] if isinstance(a, dict) else a) for a in gold.get("accepted") or []]
    for name, want in cands:
        w, g = _num(want), _num(got)
        if gold.get("sign_free") and w is not None and g is not None:   # "lost 14.9%" and "changed by -14.9%" are one figure
            w, g = abs(w), abs(g)
        if isinstance(want, str) and w is None:
            if re.sub(r"\W", "", str(got)).lower() == re.sub(r"\W", "", want).lower() or (_date(want) and _date(want) == _date(got)):
                return name
            continue
        if w is None or g is None:
            continue
        tol, kind = gold.get("tolerance") or 0.01, gold.get("tolerance_type") or ("relative" if w else "absolute")
        if kind == "exact":
            tol, kind = 1e-9, "absolute"
        if abs(g - w) <= (tol * abs(w) if kind == "relative" else tol) + 1e-9:
            return name
    return None


def extract(judge, figs: list[dict], md: str, workers: int = 8) -> dict:
    """What the report says for each figure. A value counts only if its quote is really in the report."""
    report_n = rp.norm(md)

    def one(batch):
        ids = [f["id"] for f in batch]
        payload = {"figures": [{k: f[k] for k in ("id", "entity", "measure", "definition", "unit", "period") if f[k]} for f in batch]}
        obj = ask(judge, VALUE_INSTRUCTIONS, payload, "report", md, lambda o: _need(o, "figures", "id", ids))
        out = {}
        for r in obj["figures"]:
            if r.get("id") in ids:
                ok = bool(r.get("found")) and r.get("value") is not None and bool(r.get("quote")) and rp.norm(r["quote"]) in report_n
                out[r["id"]] = {"found": ok, "value": r.get("value") if ok else None, "basis": r.get("basis", "") if ok else "", "quote": r.get("quote", "") if ok else ""}
        return out

    def sweep(fs):
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return {k: v for res in pool.map(one, [fs[i:i + BATCH] for i in range(0, len(fs), BATCH)]) for k, v in res.items()}

    got = sweep(figs)
    # a second look at whatever was not found: a missed figure is the judge's commonest slip, and a real gap stays a gap
    again = [f for f in figs if not got.get(f["id"], {}).get("found")]
    got.update({k: v for k, v in sweep(again).items() if v["found"]} if again else {})
    return got


def label_points(judge, pts: list[dict], md: str, passes: int, workers: int = 8) -> dict:
    report_n = rp.norm(md)
    ranks, pts = [p for p in pts if p.get("order")], [p for p in pts if not p.get("order")]
    plain_n = rp.norm(re.sub(r"\]\([^)]*\)|[|*\[\]]", " ", md))

    def order_of(batch):
        """A ranking is read off the report as an order, and code compares its two ends with the gold."""
        ids = [p["id"] for p in batch]
        obj = ask(judge, ORDER_INSTRUCTIONS, {"rankings": [{"id": p["id"], "ranking": p["what"], "entities": p["entities"]} for p in batch]}, "report", md,
                  lambda o: _need(o, "rankings", "id", ids))
        out = {}
        for r in obj["rankings"]:
            p = next((p for p in batch if p["id"] == r["id"]), None)
            order = [k for k in r.get("order") or [] if p and k in p["entities"]]
            # an order is read across a table, so its quote need only overlap the report: any five words in a row
            q = rp.norm(re.sub(r"\]\([^)]*\)|[|*\[\]]", " ", r.get("quote") or "")).split()
            if not p or not r.get("found") or len(order) < 2 or not any(" ".join(q[i:i + 5]) in plain_n for i in range(max(1, len(q) - 4)) if q):
                out[r["id"]] = "absent"
            elif order[0] not in p["first"] or (len(order) >= len(p["order"]) - 1 and order[-1] not in p["last"]):
                out[r["id"]] = "wrong"
            else:   # the first is right; the last counts once the report has placed all, or all but one, of the entities
                out[r["id"]] = "stated" if len(order) >= len(p["order"]) - 1 else "absent"
        return out

    def one(batch):
        ids = [p["id"] for p in batch]
        obj = ask(judge, POINT_INSTRUCTIONS, {"points": [{k: p[k] for k in ("id", "must", "detail", "wrong_versions") if p.get(k)} for p in batch]}, "report", md,
                  lambda o: _need(o, "points", "id", ids, LABELS))
        return {r["id"]: r["label"] if r["label"] == "absent" or rp.norm(r.get("quote") or "") in report_n and r.get("quote") else "absent" for r in obj["points"] if r["id"] in ids}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        runs = list(pool.map(one, [pts[i:i + BATCH] for _ in range(passes) for i in range(0, len(pts), BATCH)]))
        runs += list(pool.map(order_of, [ranks[i:i + BATCH] for _ in range(passes) for i in range(0, len(ranks), BATCH)]))
    out = {}
    for p in pts + ranks:
        votes = [r[p["id"]] for r in runs if p["id"] in r]
        top = max(LABELS, key=votes.count)
        # `share` is what the score uses: a point the passes split on earns its share instead of flipping between all and nothing
        out[p["id"]] = {"label": top if votes.count(top) * 2 > len(votes) else "absent", "votes": "/".join(str(votes.count(l)) for l in LABELS),
                        "share": votes.count("stated") / len(votes) if votes else 0.0}
    return out


def grade_grid(task: dict, md: str, judge, passes: int = 3, snap_dir: Path | None = None) -> dict:
    start = len(getattr(judge, "usage", []))
    figs = [f for f in task["figures"] if f["verified"]]
    got = extract(judge, figs, md)
    rows = {}
    for f in figs:
        r = got.get(f["id"], {"found": False, "value": None, "basis": "", "quote": ""})
        m = matches(f["gold"], r["value"]) if r["found"] else None
        rows[f["id"]] = {**r, "gold": f["gold"]["value"], "unit": f["unit"], "label": "absent" if not r["found"] else ("correct" if m else "wrong"), "match": m}
    pl = label_points(judge, task["points"], md, max(passes, POINT_PASSES))
    cells, derived = [f for f in figs if f["kind"] == "cell"], [f for f in figs if f["kind"] == "derived"]
    n = lambda fs, lab: sum(rows[f["id"]]["label"] == lab for f in fs)
    wsum = lambda fs, lab=None: sum(f["weight"] for f in fs if lab is None or rows[f["id"]]["label"] == lab)
    grp = lambda g: [p for p in task["points"] if p["group"] == g]
    pw = lambda ps, lab=None: sum(W.get(p["importance"], 1.0) * (1 if lab is None else pl[p["id"]]["share"]) for p in ps)
    traps = grp("trap")
    cites = rp.citations(md)
    src = source_pass(judge, task["gold"], cites, snap_dir) if snap_dir and cites else {"pages": [], "citations_by_kind": {}}
    by = src["citations_by_kind"]
    read = sum(v for k, v in by.items() if k != "unknown")
    measures = {
        # share of citations that go to the original record or its publisher; unreadable pages are left out. No citations at all scores zero.
        "Source quality": (by.get("primary", 0) + by.get("official", 0), read) if cites else (0, 1 if snap_dir else 0),
        "Figures correct, of the whole grid": (n(cells, "correct"), len(cells)),
        "Accuracy of the figures it gives": (n(cells, "correct") + n(derived, "correct"), len(figs) - n(figs, "absent")),
        "Calculated figures": (round(wsum(derived, "correct"), 1), round(wsum(derived), 1)),
        "Rankings and conclusions": (round(pw(grp("rank"), "stated"), 1), round(pw(grp("rank")), 1)),
        # a trap never met costs nothing; one fallen into costs the full point
        "Traps handled": (sum(pl[p["id"]]["label"] == "stated" for p in traps), sum(pl[p["id"]]["label"] != "absent" for p in traps)),
        "What changed, and context": (round(pw(grp("context"), "stated"), 1), round(pw(grp("context")), 1)),
    }
    crit = [{"name": k, "weight": w, "passed": measures[k][0], "total": measures[k][1], "score": (measures[k][0] / measures[k][1]) if measures[k][1] else None} for k, w in CRITERIA]
    scored = [c for c in crit if c["score"] is not None]
    return {"grid_version": GRID_VERSION, "task": task["gold"]["id"], "judge": judge.version(), "passes": passes, "gold_sha256": sha256_bytes(json.dumps(task["gold"], sort_keys=True).encode()),
            "report_sha256": sha256_bytes(md.encode()), "words": rp.words(md), "criteria": crit,
            "overall_provisional": round(10 * sum(c["weight"] * c["score"] for c in scored) / sum(c["weight"] for c in scored), 2) if scored else None,
            "counts": {"cells": {l: n(cells, l) for l in ("correct", "wrong", "absent")}, "derived": {l: n(derived, l) for l in ("correct", "wrong", "absent")},
                       "accepted_alternative_used": sum(rows[f["id"]]["match"] == "accepted" for f in figs),
                       "traps": {"handled": measures["Traps handled"][0], "fell_into": sum(pl[p["id"]]["label"] == "wrong" for p in traps), "not_met": sum(pl[p["id"]]["label"] == "absent" for p in traps)},
                       "citations": len(cites), "cited_hosts": len({host(c["url"]) for c in cites}), "citations_by_kind": by,
                       "figures_with_a_link_in_the_same_passage": sum(bool(r["found"]) and any(rp.norm(c["claim"])[:60] in rp.norm(r["quote"]) or rp.norm(r["quote"])[:60] in rp.norm(c["claim"]) for c in cites if c["claim"]) for r in rows.values())},
            "figures": rows, "points": pl, "sources": src["pages"], "cost": cost_since(judge, start)}


def grade_grid_folder(task: dict, task_dir: Path, judge, force: bool = False, passes: int = 3) -> list[Path]:
    done = []
    for run_dir in sorted(p for p in task_dir.glob("[!_]*/*") if p.is_dir()):
        collect(run_dir)
        rep, out = run_dir / "report.md", run_dir / "grade.json"
        if rep.exists() and (force or not out.exists()):
            g = grade_grid(task, rep.read_text(), judge, passes, task_dir / "_snapshots")
            out.write_text(json.dumps({"product": run_dir.parent.name, "run": run_dir.name, **g}, indent=2, ensure_ascii=False))
            done.append(out)
    return done


def grid_scorecard(task: dict, task_dir: Path) -> str:
    gs = {}
    for f in sorted(task_dir.glob("[!_]*/*/grade.json")):
        d = json.loads(f.read_text())
        gs[d["product"]] = d   # the latest run of each product
    if not gs:
        return f"No graded reports under {task_dir}."
    ps, gold = sorted(gs), task["gold"]
    head = lambda title: ["", f"| {title} | " + " | ".join(ps) + " |", "|---|" + "---|" * len(ps)]
    L = [f"# Scorecard: {gold['id']} ({gold['domain']})", "", "Latest run of each product. The overall score is provisional.", "", "| Criterion | Weight | " + " | ".join(ps) + " |", "|---|---|" + "---|" * len(ps)]
    for name, w in CRITERIA:
        cell = lambda p: next(f"{c['passed']:g}/{c['total']:g}" + (f" ({c['score']:.2f})" if c["score"] is not None else " (n/a)") for c in gs[p]["criteria"] if c["name"] == name)
        L.append(f"| {name} | {w} | " + " | ".join(cell(p) for p in ps) + " |")
    L.append("| **Overall (0 to 10)** | 100 | " + " | ".join(f"**{gs[p]['overall_provisional']}**" for p in ps) + " |")
    L += head("Counts")
    for label, f in (("Grid cells correct / wrong / not given", lambda c: "{correct} / {wrong} / {absent}".format(**c["cells"])),
                     ("Of the wrong figures: a different measure or period given in its place", lambda c: sum(r["label"] == "wrong" and (r.get("basis") or "as requested").lower() != "as requested" for r in c["_figs"].values())),
                     ("Calculated figures correct / wrong / not given", lambda c: "{correct} / {wrong} / {absent}".format(**c["derived"])),
                     ("Figures matched on an accepted alternative basis", lambda c: c["accepted_alternative_used"]),
                     ("Traps handled / fallen into / never met", lambda c: "{handled} / {fell_into} / {not_met}".format(**c["traps"])),
                     ("Citations (distinct sites)", lambda c: f"{c['citations']} ({c['cited_hosts']})"),
                     ("Citations to primary / official / secondary / other / unreadable pages", lambda c: " / ".join(str(c.get("citations_by_kind", {}).get(k, 0)) for k in (*KINDS, "unknown"))),
                     ("Figures given with a link in the same passage", lambda c: c.get("figures_with_a_link_in_the_same_passage", 0))):
        L.append(f"| {label} | " + " | ".join(str(f({**gs[p]["counts"], "_figs": gs[p]["figures"]})) for p in ps) + " |")
    L.append("| Words | " + " | ".join(str(gs[p]["words"]) for p in ps) + " |")
    L.append("| Grading cost (USD) | " + " | ".join(f"{gs[p]['cost']['usd']:.2f}" if gs[p]["cost"]["usd"] is not None else "n/a" for p in ps) + " |")
    names = {e["key"]: e["name"] for e in gold["entities"]}
    L += ["", "## Grid: each product's value against the gold", "", "Blank means the report gave no value. A value in **bold** is wrong.", "",
          "| Entity | Measure | Gold | " + " | ".join(ps) + " |", "|---|---|---|" + "---|" * len(ps)]
    for c in gold["cells"]:
        fid = f"C:{c['entity']}:{c['attribute']}"
        if fid not in gs[ps[0]]["figures"]:
            continue
        show = lambda r: "" if r["label"] == "absent" else (f"**{r['value']}**" if r["label"] == "wrong" else str(r["value"]))
        L.append(f"| {names[c['entity']][:28]} | {c['attribute']} | {c['value']} | " + " | ".join(show(gs[p]["figures"][fid]) for p in ps) + " |")
    L += ["", "## Wrong figures, with the passage", ""]
    for p in ps:
        bad = [(i, r) for i, r in gs[p]["figures"].items() if r["label"] == "wrong"]
        L += [f"### {p}", ""] + ([f"- {i}: gave {r['value']} ({r['basis']}), gold {r['gold']} {r['unit']}. \"{r['quote'][:180]}\"" for i, r in bad] or ["- none"]) + [""]
    L += ["## Traps fallen into", ""] + [f"- {p}: " + (", ".join(i[2:] for i, v in gs[p]["points"].items() if i.startswith("T:") and v["label"] == "wrong") or "none") for p in ps]
    return "\n".join(L) + "\n"
