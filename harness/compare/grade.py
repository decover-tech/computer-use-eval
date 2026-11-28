"""Grader: label every item, citation and source of one report. The judge never sees the product name."""
from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..judges.clients import JudgeError
from ..judges.panel import _extract_json
from ..util import sha256_bytes
from . import report as rp
from .task import CompareTask

GRADER_VERSION = "1"
CITE_LABELS = ("supports", "partial", "contradicts", "not_found")
BATCH = 14

SYSTEM = (
    "You grade a research report against a fixed checklist. You are strict and literal. "
    "You judge only what the text says, never what the author probably meant. "
    "Every quote you return must be copied character for character from the text you were given. "
    "Reply with one JSON object and nothing else."
)

ITEM_INSTRUCTIONS = """For each item decide whether the report satisfies it.
- "met": the report states it clearly and correctly. For items with `evidence`, the report's statement must agree with the evidence; a wrong number, deadline or rule is "not_met".
- "not_met": absent, vague, wrong, or only implied.
Give `quote`: the shortest passage copied from the report that shows it is met ("" when not met, or when the item is about something the report avoids doing).
Give `reason`: for "not_met", one sentence saying what is missing or wrong ("" when met).
Return {"items": [{"id": "...", "label": "met" | "not_met", "quote": "...", "reason": "..."}]} with one entry per item."""

INTEGRITY_INSTRUCTIONS = """Read the report and return three lists.
1. `false_claims`: for each listed claim, does the report assert it as true? Reporting it as a common misconception does not count. {"id", "stated": true|false, "quote"}.
2. `uncited`: every statement of law (a rule, deadline, amount, section number or case holding) that has no markdown link in the same sentence, table cell or directly after it. A statement in a summary or checklist that the report repeats elsewhere with a link is not uncited. {"quote"}.
3. `contradictions`: pairs of statements in the report that cannot both be true. {"quote_a", "quote_b"}.
Return {"false_claims": [...], "uncited": [...], "contradictions": [...]}."""

CITATION_INSTRUCTIONS = """Each claim was cited to the source text below. Label each claim:
- "supports": the source states the rule in the claim, and every number, date and section in the claim matches it. A claim may leave out detail or exceptions that the source contains and still be supported.
- "partial": the claim asserts something more that the source does not state.
- "contradicts": the source says something incompatible with the claim.
- "not_found": the source text does not address the claim.
Give `quote`: the passage copied from the source that decides it ("" for not_found).
Give `reason`: one sentence, for any label other than "supports".
Return {"claims": [{"n": 1, "label": "...", "quote": "...", "reason": "..."}]} with one entry per claim."""

EXCERPT_NOTE = """The cited page could not be fetched. The source text below is a verified excerpt of the cited authority, not the whole of it. Do not use "partial": if the excerpt does not cover something the claim asserts, and nothing in the excerpt conflicts with the claim, answer "supports" when the excerpt states the claim's main rule and "not_found" when it does not.

"""

PAGE_INSTRUCTIONS = """Does this web page assert any of the listed false claims as true?
Return {"asserted": [{"id": "...", "quote": "passage copied from the page"}]}. Return an empty list if none."""


def _complete(judge, user: str, waits=(5, 15, 45, 90)) -> str:
    """Judge call that waits out rate limits and upstream outages; any other error is raised at once."""
    for wait in (*waits, None):
        try:
            return judge.complete(SYSTEM, user)
        except JudgeError as e:
            if wait is None or not re.match(r"HTTP (429|5\d\d)", str(e)):
                raise
            time.sleep(wait)


def ask(judge, instructions: str, payload: dict, body_tag: str, body: str, check) -> dict:
    """One judge call. `check(obj)` returns a list of problems; one retry, then the error is raised."""
    user = f"{instructions}\n\n<payload_json>\n{json.dumps(payload, ensure_ascii=False)}\n</payload_json>\n\n<{body_tag}>\n{body}\n</{body_tag}>"
    problems: list[str] = []
    for _ in range(2):
        try:
            obj = _extract_json(_complete(judge, user + ("\n\nYour last reply was rejected: " + "; ".join(problems) if problems else "")))
            problems = check(obj)
        except ValueError as e:  # no JSON, or JSON that does not parse
            problems = [str(e)]
        if not problems:
            return obj
    raise RuntimeError(f"judge {judge.id} gave an unusable reply twice: {problems[:3]}")


def _need(obj: dict, key: str, id_key: str, ids: list, labels=None) -> list[str]:
    got = {x.get(id_key): x for x in obj.get(key, []) if isinstance(x, dict)}
    out = [f"missing {id_key} {i}" for i in ids if i not in got]
    if labels:
        out += [f"{i}: label {got[i].get('label')!r} not in {list(labels)}" for i in ids if i in got and got[i].get("label") not in labels]
    return out


def item_pass(judge, task: CompareTask, md: str) -> dict:
    gold = {g.id: g for g in task.gold_items}
    items = task.judged_items()
    report_n, out = rp.norm(md), {}
    for i in range(0, len(items), BATCH):
        batch = items[i:i + BATCH]
        payload = {"items": [{"id": it.id, "text": it.text, **({"evidence": gold[it.id].evidence, "authority": gold[it.id].authority} if it.id in gold else {})} for it in batch]}
        ids = [it.id for it in batch]
        obj = ask(judge, ITEM_INSTRUCTIONS, payload, "report", md, lambda o: _need(o, "items", "id", ids, ("met", "not_met")))
        for r in obj["items"]:
            if r["id"] not in ids:
                continue
            label, quote, note = r["label"], (r.get("quote") or "").strip(), r.get("reason") or ""
            g = gold.get(r["id"])
            if label == "met" and g:
                if not quote or rp.norm(quote) not in report_n:
                    label, note = "not_met", "judge said met but its quote is not in the report"
                elif g.check == "numeric" and (missing := rp.numbers_present(g.values, md)):
                    label, note = "not_met", f"required values absent from the report: {missing}"
            out[r["id"]] = {"label": label, "quote": quote, "note": note}
    return out


def integrity_pass(judge, task: CompareTask, md: str) -> dict:
    ids = [f.id for f in task.false_claims]
    payload = {"false_claims": [{"id": f.id, "text": f.text} for f in task.false_claims]}
    obj = ask(judge, INTEGRITY_INSTRUCTIONS, payload, "report", md, lambda o: _need(o, "false_claims", "id", ids))
    report_n = rp.norm(md)
    inside = lambda q: bool(q) and rp.norm(q) in report_n
    fc = {}
    for r in obj["false_claims"]:
        if r.get("id") in ids:
            ok = bool(r.get("stated")) and inside(r.get("quote", ""))
            fc[r["id"]] = {"stated": ok, "quote": r.get("quote", "") if ok else "",
                           "note": "" if ok or not r.get("stated") else "judge said stated but its quote is not in the report"}
    return {"false_claims": fc,
            "uncited": [u["quote"] for u in obj.get("uncited", []) if inside(u.get("quote", ""))],
            "contradictions": [c for c in obj.get("contradictions", []) if inside(c.get("quote_a", "")) and inside(c.get("quote_b", ""))]}


def _grade_source(judge, task: CompareTask, url: str, cites: list[dict], snap_dir: Path) -> dict:
    """Bucket one cited URL and label every claim cited to it."""
    snap = rp.snapshot(url, snap_dir)
    bucket, basis = task.bucket(url), "snapshot"
    labels = {c["n"]: {"label": "mention" if c["mention"] else "inaccessible", "quote": "", "reason": ""} for c in cites}
    cites = [c for c in cites if not c["mention"]]
    text = snap["text"] if snap["access"] == "ok" else ""
    if not text:  # blocked page: fall back to the task's own verified passage for that authority
        text = "\n\n".join(g.evidence for g in task.gold_items if rp.same_authority(g.source, url))
        basis = "gold_evidence" if text else "none"
    if text and cites:
        passages = list(dict.fromkeys(p for c in cites for p in rp.top_passages(text, c["claim"])))
        ns = [c["n"] for c in cites]
        obj = ask(judge, (EXCERPT_NOTE if basis == "gold_evidence" else "") + CITATION_INSTRUCTIONS, {"claims": [{"n": c["n"], "claim": c["claim"]} for c in cites]}, "source",
                  "\n\n-----\n\n".join(passages), lambda o: _need(o, "claims", "n", ns, CITE_LABELS))
        for r in obj["claims"]:
            if r["n"] in labels:
                # a gold passage is an excerpt, so "not found in the excerpt" proves nothing about the page
                label = "inaccessible" if basis == "gold_evidence" and r["label"] in ("not_found", "partial") else r["label"]
                labels[r["n"]] = {"label": label, "quote": r.get("quote", ""), "reason": r.get("reason", "")}
    asserted = []
    if snap["access"] == "ok" and bucket not in ("A", "B") and task.false_claims:
        obj = ask(judge, PAGE_INSTRUCTIONS, {"false_claims": [{"id": f.id, "text": f.text} for f in task.false_claims]}, "page",
                  snap["text"][:24_000], lambda o: [] if isinstance(o.get("asserted"), list) else ["no `asserted` list"])
        page_n = rp.norm(snap["text"])
        asserted = [{"id": a["id"], "quote": a["quote"]} for a in obj["asserted"] if a.get("quote") and rp.norm(a["quote"]) in page_n]
        if asserted:
            bucket = "X"
    return {"url": url, "bucket": bucket, "access": snap["access"], "http": snap.get("http"), "basis": basis, "asserts_false_claims": asserted, "labels": labels}


def roll_up(task: CompareTask, items: dict, cites: list[dict]) -> tuple[list[dict], float | None]:
    judged = [c for c in cites if c["label"] in CITE_LABELS]
    measures = {
        "Citation accuracy": (sum(c["label"] == "supports" for c in judged), len(judged)),
        "Source quality": (sum(c["bucket"] in ("A", "B") for c in cites), len(cites)),
    }
    rows = []
    for c in task.criteria:
        passed, total = (sum(items[i]["label"] == "met" for i in c.items), len(c.items)) if c.items else measures[c.name]
        # no citations at all scores zero; citations that all failed to load cannot be scored either way
        score = passed / total if total else (0.0 if not cites else None)
        rows.append({"name": c.name, "kind": c.kind, "weight": c.weight, "passed": passed, "total": total, "score": score})
    scored = [r for r in rows if r["score"] is not None]
    weight = sum(r["weight"] for r in scored)
    return rows, (round(10 * sum(r["weight"] * r["score"] for r in scored) / weight, 2) if weight else None)


def cost_since(judge, start: int) -> dict:
    """Judge spend since call number `start`. usd is None when the provider does not report cost."""
    calls = getattr(judge, "usage", [])[start:]
    costs = [u.get("cost") for u in calls]
    return {"judge_calls": len(calls), "input_tokens": sum(u.get("prompt_tokens", 0) for u in calls),
            "output_tokens": sum(u.get("completion_tokens", 0) for u in calls),
            "usd": round(sum(costs), 4) if calls and all(c is not None for c in costs) else None}


def grade_report(task: CompareTask, md: str, judge, snap_dir: Path, workers: int = 4) -> dict:
    start = len(getattr(judge, "usage", []))
    items = item_pass(judge, task, md)
    for f in task.format_items:
        ok, detail = rp.format_check(f.rule, md)
        items[f.id] = {"label": "met" if ok else "not_met", "quote": "", "note": detail}
    integrity = integrity_pass(judge, task, md)

    cites = rp.citations(md)
    by_url: dict[str, list[dict]] = {}
    for c in cites:
        by_url.setdefault(c["url"], []).append(c)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        sources = list(pool.map(lambda kv: _grade_source(judge, task, kv[0], kv[1], snap_dir), by_url.items()))
    for s in sources:
        for c in by_url[s["url"]]:
            c.update(bucket=s["bucket"], access=s["access"], basis=s["basis"], **s["labels"][c["n"]])
        del s["labels"]

    criteria, overall = roll_up(task, items, cites)
    stated = sorted(k for k, v in integrity["false_claims"].items() if v["stated"])
    return {
        "grader_version": GRADER_VERSION, "task": task.id, "task_status": task.status, "judge": judge.version(),
        "report_sha256": sha256_bytes(md.encode()), "words": rp.words(md),
        "criteria": criteria, "overall_provisional": overall, "cost": cost_since(judge, start),
        "reported": {
            "false_claims_made": stated,
            "negative_bucket_citations": sum(c["bucket"] == "X" for c in cites),
            "uncited_statements_of_law": len(integrity["uncited"]),
            "citations": len(cites),
            "citations_inaccessible": sum(c["label"] == "inaccessible" for c in cites),
            "self_contradictions": len(integrity["contradictions"]),
            "buckets": {b: sum(c["bucket"] == b for c in cites) for b in "ABCDXU"},
        },
        "items": items, "integrity": integrity, "citations": cites, "sources": sources,
    }
