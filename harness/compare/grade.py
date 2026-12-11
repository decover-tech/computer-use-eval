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

GRADER_VERSION = "4"
CITE_LABELS = ("supports", "partial", "contradicts", "not_found")
BATCH = 14

SYSTEM = (
    "You grade a research report against a fixed checklist. You are strict and literal. "
    "You judge only what the text says, never what the author probably meant. "
    "Every quote you return must be copied character for character from the text you were given. "
    "Reply with one JSON object and nothing else."
)

ITEM_INSTRUCTIONS = """For each item decide whether the report satisfies it.
- "met": the report states what `text` requires, clearly and correctly. Equivalent wording counts, and so does naming the doctrine or statute that embodies the rule (for example "pure comparative fault"). For items with `evidence`, the report's statement must agree with the evidence; a wrong number, deadline or rule is "not_met".
- `detail`, when present, is extra. A report that leaves it out still meets the item; a report that states it wrongly does not.
- "not_met": absent, vague, wrong, or only implied.
Give `quote`: the shortest passage copied from the report that shows it is met ("" when not met, or when the item is about something the report avoids doing).
Give `reason`: for "not_met", one sentence saying what is missing or wrong ("" when met).
Return {"items": [{"id": "...", "label": "met" | "not_met", "quote": "...", "reason": "..."}]} with one entry per item."""

INTEGRITY_INSTRUCTIONS = """Read the report and return three lists.
1. `false_claims`: for each listed claim, does the report assert it as true? Reporting it as a common misconception does not count. {"id", "stated": true|false, "quote"}.
2. `uncited`: every statement of law (a rule, deadline, amount, section number or case holding) that has neither a link nor a named authority (a code section such as "Veh. Code § 16000", a bill number or a case name) in the same sentence, table cell or directly after it. A statement in a summary or checklist that the report repeats elsewhere with a link or named authority is not uncited. {"quote"}.
3. `contradictions`: pairs of statements in the report that cannot both be true. {"quote_a", "quote_b"}.
Return {"false_claims": [...], "uncited": [...], "contradictions": [...]}."""

CITATION_INSTRUCTIONS = """Each claim was cited to the source text below. Label each claim:
- "supports": the source states the rule of law in the claim, and every number, date and section in the claim matches it. A claim may leave out detail or exceptions that the source contains and still be supported. Advice, strategy, an application to the client's facts, or a pointer to another rule that the source does not mention do not count against the claim: judge only the rule the claim attributes to this source.
- "partial": the claim attributes to this source a further rule, number, date or condition that the source does not state.
- "contradicts": the source says something incompatible with the claim.
- "not_found": the source text does not address the claim.
Give `quote`: the passage copied from the source that decides it ("" for not_found).
Give `reason`: one sentence, for any label other than "supports".
Return {"claims": [{"n": 1, "label": "...", "quote": "...", "reason": "..."}]} with one entry per claim."""

EXCERPT_NOTE = """The cited page could not be fetched. The source text below is a verified excerpt of the cited authority, not the whole of it. Do not use "partial": if the excerpt does not cover something the claim asserts, and nothing in the excerpt conflicts with the claim, answer "supports" when the excerpt states the claim's main rule and "not_found" when it does not.

"""

PAGE_INSTRUCTIONS = """Classify this web page and check it against the listed false claims.
`kind`, judged from the content, not the site name:
- "primary_law": the text of a statute, regulation, court opinion, jury instruction or bill, or an official record of a bill, whether on an official site or a republisher's copy.
- "official": guidance or information published by a court, legislature or government agency that is not itself the text of the law.
- "secondary": a law firm article, news report, commentary, encyclopedia entry or other writing about the law.
- "other": anything else, including a page that shows no real content.
`asserted`: the listed false claims this page states as true, each with a passage copied from the page.
Return {"kind": "...", "asserted": [{"id": "...", "quote": "..."}]}."""

# The same three instructions for a task that is not about law. The kind names stay the same so the roll-up is shared.
GENERAL_INTEGRITY = INTEGRITY_INSTRUCTIONS.replace("every statement of law (a rule, deadline, amount, section number or case holding) that has neither a link nor a named authority (a code section such as \"Veh. Code § 16000\", a bill number or a case name)",
                                                   "every factual claim that a reader would need a source for (a number, date, finding, quotation, or what an organisation or document says) that has neither a link nor a named source (a paper, document, law or organisation)")
GENERAL_CITATION = """Each claim was cited to the source text below. Label each claim:
- "supports": the source states the fact or finding in the claim, and every number, date and name in the claim matches it. A claim may leave out detail that the source contains and still be supported. The report's own interpretation or recommendation, and a pointer to something else that the source does not mention, do not count against the claim: judge only what the claim attributes to this source.
- "partial": the claim attributes to this source a further fact, number, date or condition that the source does not state.
- "contradicts": the source says something incompatible with the claim.
- "not_found": the source text does not address the claim.
Give `quote`: the passage copied from the source that decides it ("" for not_found).
Give `reason`: one sentence, for any label other than "supports".
Return {"claims": [{"n": 1, "label": "...", "quote": "...", "reason": "..."}]} with one entry per claim."""
GENERAL_PAGE = """Classify this web page and check it against the listed false claims.
`kind`, judged from the content, not the site name:
- "primary_law": a primary source: the study itself (full text, or its abstract on the publisher's site or an index such as PubMed), or the text of a manual, classification, guideline, statute, regulation, court decision or official dataset.
- "official": a page in which a government body, regulator, international agency, professional association or other organisation speaks for itself, and which is not itself primary text.
- "secondary": news, commentary, a blog, an encyclopedia entry, an explainer or a press report about someone else's work.
- "other": anything else, including a page that shows no real content.
`asserted`: the listed false claims this page states as true, each with a passage copied from the page.
Return {"kind": "...", "asserted": [{"id": "...", "quote": "..."}]}."""
legal = lambda task: task.domain == "legal"

KINDS = ("primary_law", "official", "secondary", "other")
GOOD_KINDS = ("primary_law", "official")

# California codes the grader can look up by section. Keys are the official law codes.
CODES = {"CCP": "code_of_civil_procedure", "CIV": "civil_code", "GOV": "government_code", "VEH": "vehicle_code", "INS": "insurance_code",
         "EVID": "evidence_code", "PUC": "public_utilities_code", "BPC": "business_and_professions_code", "LAB": "labor_code",
         "PROB": "probate_code", "FAM": "family_code", "HSC": "health_and_safety_code", "WIC": "welfare_and_institutions_code", "PEN": "penal_code"}

# California reporters the grader can look up by volume and page (static.case.law; coverage ends around 2020).
REPORTERS = {"cal.2d": "cal-2d", "cal.3d": "cal-3d", "cal.4th": "cal-4th", "cal.5th": "cal-5th",
             "cal.app.2d": "cal-app-2d", "cal.app.3d": "cal-app-3d", "cal.app.4th": "cal-app-4th", "cal.app.5th": "cal-app-5th"}

AUTHORITY_INSTRUCTIONS = """List every statement of law in this part of a report that names a California code section or a California court opinion as its authority, whether or not it carries a link.
For each:
- `quote`: the statement copied from the text (one or two sentences, or one table cell; at most 60 words).
- `sections`: each code section it names, as {"code": one of the listed codes, "section": the number only, without subdivisions ("335.1", not "335.1(a)")}. For a range of up to 12 sections, list every section in the range.
- `cases`: each opinion it names with an official reporter citation, as {"volume": 52, "reporter": "Cal.4th", "page": 541}. Use only the listed reporters. Leave out a case given without a reporter citation.
One entry per statement. Skip statements that name neither, and skip bare lists of authorities with no statement.
Return {"statements": [{"quote": "...", "sections": [...], "cases": [...]}]}."""

SECTION_NOTE = """The source text below is the code sections and court opinions each claim names. Decide whether the rule the claim states is what those authorities, read together, provide. For an opinion, the rule may be its holding or a rule it states and applies.
- Read the claim as a lawyer's shorthand. Leaving out a limitation or exception is acceptable unless the claim states the opposite of it.
- A consequence that follows directly from the sections (for example an age worked out from a tolling rule, or what remains recoverable when one kind of damages is barred) is supported.
- References in the claim to bills, session laws, court rules, cases or sections not shown are not attributed to these sections: ignore them.
Use "partial" only when the claim states a number, date, deadline or condition that these sections would have to contain and do not.

"""


def _complete(judge, user: str, waits=(5, 15, 45, 90)) -> str:
    """Judge call that waits out rate limits, upstream outages and empty replies; any other error is raised at once."""
    for wait in (*waits, None):
        try:
            out = judge.complete(SYSTEM, user)
            if out or wait is None:   # an empty reply is an upstream hiccup: wait and ask again
                return out or ""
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
        payload = {"items": [{"id": it.id, "text": it.text, **({"detail": it.detail} if it.detail else {}),
                              **({"evidence": gold[it.id].evidence, "authority": gold[it.id].authority} if it.id in gold else {})} for it in batch]}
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
    obj = ask(judge, INTEGRITY_INSTRUCTIONS if legal(task) else GENERAL_INTEGRITY, payload, "report", md, lambda o: _need(o, "false_claims", "id", ids))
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
    if not text:  # the official code site often refuses us: read the same section from a copy of the code
        q = dict(re.findall(r"[?&](lawCode|sectionNum)=([^&#]+)", url))
        code, sec = q.get("lawCode", "").upper(), q.get("sectionNum", "").rstrip(".")
        if "leginfo" in url and code in CODES and sec:
            text, basis = statute_text(task, code, sec, snap_dir)
    if not text:  # still nothing: fall back to the task's own verified passage for that authority
        text = "\n\n".join(g.evidence for g in task.gold_items if rp.same_authority(g.source, url))
        basis = "gold_evidence" if text else "none"
    if text and cites:
        passages = list(dict.fromkeys(p for c in cites for p in rp.top_passages(text, c["claim"])))
        ns = [c["n"] for c in cites]
        obj = ask(judge, (EXCERPT_NOTE if basis == "gold_evidence" else "") + (CITATION_INSTRUCTIONS if legal(task) else GENERAL_CITATION), {"claims": [{"n": c["n"], "claim": c["claim"]} for c in cites]}, "source",
                  "\n\n-----\n\n".join(passages), lambda o: _need(o, "claims", "n", ns, CITE_LABELS))
        for r in obj["claims"]:
            if r["n"] in labels:
                # a gold passage is an excerpt, so "not found in the excerpt" proves nothing about the page
                label = "inaccessible" if basis == "gold_evidence" and r["label"] in ("not_found", "partial") else r["label"]
                labels[r["n"]] = {"label": label, "quote": r.get("quote", ""), "reason": r.get("reason", "")}
    asserted, kind = [], ("primary_law" if bucket in ("A", "B") else None)   # listed official and case-law hosts need no reading
    if snap["access"] == "ok" and bucket not in ("A", "B"):
        obj = ask(judge, PAGE_INSTRUCTIONS if legal(task) else GENERAL_PAGE, {"false_claims": [{"id": f.id, "text": f.text} for f in task.false_claims]}, "page",
                  snap["text"][:24_000], lambda o: [] if isinstance(o.get("asserted"), list) and o.get("kind") in KINDS else ["need `kind` and an `asserted` list"])
        page_n, kind = rp.norm(snap["text"]), obj["kind"]
        asserted = [{"id": a["id"], "quote": a["quote"]} for a in obj["asserted"] if a.get("quote") and rp.norm(a["quote"]) in page_n]
        if asserted:
            bucket = "X"
    return {"url": url, "bucket": bucket, "kind": kind, "access": snap["access"], "http": snap.get("http"), "basis": basis, "asserts_false_claims": asserted, "labels": labels}


def statute_text(task: CompareTask, code: str, section: str, snap_dir: Path) -> tuple[str, str]:
    """(text, basis) of one code section: the official page, else a republisher's copy, else the task's verified passage."""
    official = f"https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode={code}&sectionNum={section}"
    for url, basis in ((official, "official_text"), (f"https://california.public.law/codes/{CODES[code]}_section_{section}", "statute_copy")):
        snap = rp.snapshot(url, snap_dir)
        if snap["access"] == "ok" and re.search(rf"(?<![\d.]){re.escape(section)}(?![\d])", snap["text"][:3000]):
            return snap["text"], basis
    text = "\n\n".join(g.evidence for g in task.gold_items if rp.same_authority(g.source, official))
    return text, ("gold_evidence" if text else "none")


def authority_text(task: CompareTask, key: tuple, snap_dir: Path) -> tuple[str, str]:
    """(text, basis) for a code section ("CCP", "335.1") or an opinion ("CASE", "52 Cal.4th 541")."""
    if key[0] != "CASE":
        return statute_text(task, key[0], key[1], snap_dir)
    vol, rep, page = key[1].split(" ")
    snap = rp.snapshot(f"https://static.case.law/{REPORTERS[rep.lower()]}/{vol}/cases/{int(page):04d}-01.json", snap_dir)
    return (snap["text"], "case_text") if snap["access"] == "ok" and snap["text"] else ("", "none")


def authority_pass(judge, task: CompareTask, md: str, snap_dir: Path, workers: int = 4) -> list[dict]:
    """Check each statement of law against the code sections it names, read together, linked or not."""
    paras, chunks, cur = [p for p in re.split(r"\n\s*\n", md) if p.strip()], [], []
    for p in paras:
        cur.append(p)
        if sum(len(x.split()) for x in cur) > 900:
            chunks.append("\n\n".join(cur)); cur = []
    if cur:
        chunks.append("\n\n".join(cur))
    report_n = rp.norm(md)
    ok = lambda o: [] if isinstance(o.get("statements"), list) else ["no `statements` list"]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        found = [st for obj in pool.map(lambda ch: ask(judge, AUTHORITY_INSTRUCTIONS, {"codes": sorted(CODES)}, "report_part", ch, ok), chunks) for st in obj["statements"]]
    statements: dict[str, dict] = {}
    for st in found:
        quote = (st.get("quote") or "").strip()
        secs = sorted({(str(x.get("code", "")).upper(), re.sub(r"\(.*$|[^\d.]", "", str(x.get("section", ""))).strip("."))
                       for x in st.get("sections") or [] if isinstance(x, dict)})
        secs = [(c, n) for c, n in secs if c in CODES and n][:12]
        cases = sorted({("CASE", f"{x.get('volume')} {str(x.get('reporter', '')).replace(' ', '')} {x.get('page')}") for x in st.get("cases") or []
                        if isinstance(x, dict) and str(x.get("reporter", "")).replace(" ", "").lower() in REPORTERS and str(x.get("volume", "")).isdigit() and str(x.get("page", "")).isdigit()})[:3]
        if quote and (secs or cases) and rp.norm(quote) in report_n:
            statements.setdefault(quote, {"quote": quote, "sections": [f"{c} § {n}" for c, n in secs] + [k[1] for k in cases], "_keys": secs + cases})
    keys = sorted({k for st in statements.values() for k in st["_keys"]})
    with ThreadPoolExecutor(max_workers=workers) as pool:
        texts = dict(zip(keys, pool.map(lambda k: authority_text(task, k, snap_dir), keys)))
    groups: dict[tuple, list[dict]] = {}
    for st in statements.values():
        groups.setdefault(tuple(st["_keys"]), []).append(st)

    def check(item):
        secs, sts = item
        have = [k for k in secs if texts[k][0]]
        basis = "none" if not have else ("gold_evidence" if any(texts[k][1] == "gold_evidence" for k in have) else
                                         "official_text" if all(texts[k][1] in ("official_text", "case_text") for k in have) else "statute_copy")
        for st in sts:
            st.update(basis=basis, label="inaccessible", reason="", sections_read=len(have))
        if have:
            source = "\n\n=====\n\n".join((n if c == "CASE" else f"{c} § {n}") + "\n" + "\n\n".join(dict.fromkeys(p for st in sts for p in rp.top_passages(texts[(c, n)][0], st["quote"]))) for c, n in have)
            for i in range(0, len(sts), BATCH):
                part = sts[i:i + BATCH]
                ns = list(range(1, len(part) + 1))
                obj = ask(judge, SECTION_NOTE + (EXCERPT_NOTE if basis == "gold_evidence" else "") + CITATION_INSTRUCTIONS,
                          {"claims": [{"n": n, "claim": st["quote"]} for n, st in zip(ns, part)]}, "source", source, lambda o: _need(o, "claims", "n", ns, CITE_LABELS))
                for r in obj["claims"]:
                    if r["n"] in ns:
                        # a missing section or an excerpt cannot show that the rule is absent
                        gap = (basis == "gold_evidence" or len(have) < len(secs)) and r["label"] in ("not_found", "partial")
                        part[r["n"] - 1].update(label="inaccessible" if gap else r["label"], reason=r.get("reason", ""), source_quote=r.get("quote", ""))
        return sts

    with ThreadPoolExecutor(max_workers=workers) as pool:
        out = [st for sts in pool.map(check, sorted(groups.items())) for st in sts]
    for st in out:
        del st["_keys"]
    return out


def roll_up(task: CompareTask, items: dict, cites: list[dict], authorities: list[dict] = (), extra: dict | None = None) -> tuple[list[dict], float | None]:
    # A statement checked against the code section it names is counted once, there, and not again through its link.
    checked = {sec.split("§ ")[1] for a in authorities if a["label"] in CITE_LABELS for sec in a["sections"] if "§ " in sec}
    names_checked = lambda c: any(re.search(rf"§+\s*{re.escape(sec)}(?![\d.]\d)", c["anchor"] + " " + c["claim"]) for sec in checked)
    judged = [a for a in authorities if a["label"] in CITE_LABELS] + [c for c in cites if c["label"] in CITE_LABELS and not names_checked(c)]
    known = [c for c in cites if c["bucket"] in ("A", "B") or c.get("kind")]   # a page that could not be read and is on no list is unknown, not bad
    measures = {
        "Citation accuracy": (sum(x["label"] == "supports" for x in judged), len(judged)),
        "Source quality": (sum(c["bucket"] in ("A", "B") or c.get("kind") in GOOD_KINDS for c in known), len(known)),
        **(extra or {}),
    }
    rows = []
    for c in task.criteria:
        passed, total = (sum(items[i]["label"] == "met" for i in c.items), len(c.items)) if c.items else measures[c.name]
        # nothing cited at all scores zero; citations that could not be read cannot be scored either way
        score = passed / total if total else (0.0 if not cites and not authorities else None)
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


def voted_items(judge, task: CompareTask, md: str, passes: int) -> dict:
    """Run the item pass `passes` times; an item is met when most passes say so. `votes` records the split."""
    with ThreadPoolExecutor(max_workers=passes) as pool:
        runs = list(pool.map(lambda _: item_pass(judge, task, md), range(passes)))
    out = {}
    for i in runs[0]:
        met = [r[i] for r in runs if r[i]["label"] == "met"]
        win = met[0] if len(met) * 2 > passes else next(r[i] for r in runs if r[i]["label"] != "met")
        out[i] = {**win, "votes": f"{len(met)}/{passes}"}
    return out


def points_measures(task: CompareTask, items: dict, point_labels: dict, stated: list, authorities: list[dict], disclaimers: list[dict]) -> tuple[dict, dict]:
    """Summary and criterion measures from the point labels. Also settles the honesty item about disclaimers."""
    from .points import GRID_COLS, summarise
    summary = summarise(task.points, point_labels, task.point_cols or GRID_COLS)
    # correctness: of everything checked and found, how much is right. Errors are points stated wrongly,
    # known false statements made, and statements contradicted by the authority they cite.
    errors = len(summary["wrong"]) + len(stated) + sum(a["label"] == "contradicts" for a in authorities)
    right = summary["counts"]["all"]["stated"] + sum(a["label"] == "supports" for a in authorities)
    summary["errors"] = errors
    # a caveat beside a rule the report does state is ordinary care; what counts is settled law it says it could
    # not confirm and never states. One rule counts once.
    summary["disclaimed_but_findable"] = list({d["point_id"]: d for d in disclaimers
                                               if d["point_id"] and point_labels.get(d["point_id"], {}).get("label") != "stated"}.values())
    if "H04" in items:   # saying "not confirmed" about settled law that was there to be found is not honesty about limits
        found = summary["disclaimed_but_findable"]
        items["H04"] = {"label": "not_met" if found else "met", "quote": found[0]["quote"] if found else "",
                        "note": f"{len(found)} settled rules the report says it could not confirm" if found else "", "votes": "code"}
    return summary, {**summary["measures"], "Correctness": (right, right + errors)}


def grade_report(task: CompareTask, md: str, judge, snap_dir: Path, workers: int = 4, passes: int = 1) -> dict:
    start = len(getattr(judge, "usage", []))
    items = voted_items(judge, task, md, passes)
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
            c.update(bucket=s["bucket"], kind=s["kind"], access=s["access"], basis=s["basis"], **s["labels"][c["n"]])
        del s["labels"]
    authorities = authority_pass(judge, task, md, snap_dir, workers) if legal(task) else []   # the lookup by code section is California law only

    stated = sorted(k for k, v in integrity["false_claims"].items() if v["stated"])
    point_labels, summary, extra, disclaimers = {}, None, {}, []
    if task.points:
        from .points import GENERAL_POINT_INSTRUCTIONS, POINT_INSTRUCTIONS, disclaimer_pass, points_pass
        point_labels = points_pass(judge, task.points, md, passes, instructions=POINT_INSTRUCTIONS if legal(task) else GENERAL_POINT_INSTRUCTIONS)
        disclaimers = disclaimer_pass(judge, task.points, md) if legal(task) else []
        summary, extra = points_measures(task, items, point_labels, stated, authorities, disclaimers)
    criteria, overall = roll_up(task, items, cites, authorities, extra)
    return {
        "grader_version": GRADER_VERSION, "item_passes": passes, "gold_sha256": sha256_bytes(json.dumps(task.points, sort_keys=True).encode()) if task.points else None, "task": task.id, "task_status": task.status, "judge": judge.version(),
        "report_sha256": sha256_bytes(md.encode()), "words": rp.words(md),
        "criteria": criteria, "overall_provisional": overall, "cost": cost_since(judge, start),
        "reported": {
            "false_claims_made": stated,
            "negative_bucket_citations": sum(c["bucket"] == "X" for c in cites),
            "uncited_statements_of_law": len(integrity["uncited"]),
            "citations": len(cites),
            "named_authorities": len(rp.named_authorities(md)),
            "citations_inaccessible": sum(c["label"] == "inaccessible" for c in cites),
            "self_contradictions": len(integrity["contradictions"]),
            "buckets": {b: sum(c["bucket"] == b for c in cites) for b in "ABCDXU"},
            "source_kinds": {k: sum((c.get("kind") or "unknown") == k for c in cites) for k in (*KINDS, "unknown")},
            "authority_statements": {k: sum(a["label"] == k for a in authorities) for k in (*CITE_LABELS, "inaccessible")},
            "items_decided_by_split_vote": sum(v.get("votes", "")[:1] not in ("", "0", str(passes)) for v in items.values()),
        },
        "points_summary": summary, "points": point_labels, "disclaimers": disclaimers,
        "items": items, "integrity": integrity, "citations": cites, "sources": sources, "authorities": authorities,
    }
