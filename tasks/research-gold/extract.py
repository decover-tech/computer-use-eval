"""Steps 3 and 4 of the gold method for one topic: sort the fetched pages, then extract facts with three model families.

    python tasks/research-gold/extract.py classify tasks/research-gold/<topic>   3-pack/: evidence (primary) and negative (secondary)
    python tasks/research-gold/extract.py facts    tasks/research-gold/<topic>   4-facts/<model>/: facts with checked quotes
    python tasks/research-gold/extract.py agree    tasks/research-gold/<topic>   4-facts/agreed.json and queue.json

Needs OPENROUTER_API_KEY. Every step is cached on disk and skips work already done, and prints its measured cost.
"""
import csv, json, re, shutil, sys, threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness.compare import report as rp  # noqa: E402
from harness.judges.clients import JudgeClient  # noqa: E402
from harness.judges.panel import _extract_json  # noqa: E402

MODELS = [JudgeClient(id=i, family=f, provider="openrouter", model=m, api_key_env="OPENROUTER_API_KEY", params={"temperature": 0})
          for i, f, m in (("luna", "openai", "openai/gpt-6-luna"), ("haiku", "anthropic", "anthropic/claude-haiku-5.5"),
                          ("flash", "google", "google/gemini-3.8-flash"))]
SORTER = MODELS[0]  # cheapest; sorting pages and grouping facts are reading tasks, not the facts themselves
WINDOW, KEEP = 6000, 5  # a long document is read as its KEEP windows most relevant to the topic
WHOLE = WINDOW * KEEP
SYSTEM = ("You read source documents for a research benchmark's answer key. You report only what the text in front of you says, "
          "never your own knowledge. Every quote you return is copied character for character from the text. Reply with one JSON object.")

CLASSIFY = """Classify this document from its content, not its web address.
`kind`: "law" (text of a statute, regulation, directive, bill or official standard) | "court" (a court decision, order or docket record) |
"official" (a regulator's, government's or standard-setter's own page, guidance, consultation, register or press release) |
"filing" (a company filing or report) | "paper" (a peer-reviewed paper or its abstract) | "data" (an official dataset or statistics) |
"secondary" (news, law-firm or consultancy commentary, blog, encyclopedia, vendor page) | "empty" (no real content: an error, login or cookie page).
`on_topic`: true if the document bears on the topic below.
`title`, `issuer`, `date`: as the document itself gives them ("" if absent).
Return {"kind": "...", "on_topic": true|false, "title": "...", "issuer": "...", "date": "..."}."""

FACTS = """Extract every checkable fact in this document that bears on the topic. A fact is one statement that is either right or wrong.
- `statement`: one sentence that stands alone: name the law, body, company, study or figure; no "it" or "this rule".
- `quote`: the shortest passage that proves the statement, copied character for character from the document, at most 60 words.
- `kind`: "rule" | "figure" | "date" | "status" | "finding" | "position" | "change".
- `effective`: the date the statement takes or took effect, if the document gives one, else null.
- `facet`: the number of the topic facet it belongs to, or 0.
One fact per item: split a rule from its exceptions, a figure from its period, a status from its date. Keep units and periods with figures.
State only what this document says. No interpretation, no outside knowledge, nothing about other documents.
Return {"facts": [...]}. Return {"facts": []} if the document holds no such fact."""

AGREE = """Three readers extracted facts from the same document. Group the facts that state the same thing: the same claim with the same
numbers, dates and conditions. Different wording is fine; a different number, date, scope or condition is a different fact.
Every fact id appears in exactly one group; a fact that matches no other is a group of one.
For each group give `statement`: the clearest wording of what the group's members all say, adding nothing.
Return {"groups": [{"members": ["id", ...], "statement": "..."}]}."""


def call(model: JudgeClient, instructions: str, payload: dict, body: str, check) -> dict:
    user = f"{instructions}\n\n<payload_json>\n{json.dumps(payload, ensure_ascii=False)}\n</payload_json>\n\n<document>\n{body}\n</document>"
    problems = []
    for _ in range(3):
        try:
            obj = _extract_json(model.complete(SYSTEM, user + ("\n\nYour last reply was rejected: " + "; ".join(problems) if problems else "")))
            problems = check(obj)
            if not problems:
                return obj
        except Exception as e:
            problems = [f"{type(e).__name__}: {str(e)[:150]}"]
    raise RuntimeError(f"{model.id}: {problems}")


def cost(models) -> str:
    u = [x for m in models for x in m.usage]
    return f"{len(u)} calls, {sum(x.get('prompt_tokens', 0) for x in u):,} in / {sum(x.get('completion_tokens', 0) for x in u):,} out tokens, ${sum(x.get('cost') or 0 for x in u):.2f}"


def topic_text(topic: Path) -> str:
    return (topic / "TOPIC.md").read_text()


def classify(topic: Path) -> None:
    fetched = topic / "2-sources" / "fetched"
    links = {r["url"]: r for r in csv.DictReader((topic / "1-links" / "links.csv").open())}
    pages = [json.loads(f.read_text()) | {"key": f.stem} for f in sorted(fetched.glob("*.json"))]
    pages = [p for p in pages if p["access"] == "ok" and p["url"] in links]
    out = topic / "3-pack" / "index.csv"
    done = {r["key"]: r for r in csv.DictReader(out.open())} if out.exists() else {}

    def one(p):
        if p["key"] in done:
            return done[p["key"]]
        text = (fetched / f"{p['key']}.txt").read_text()
        obj = call(SORTER, CLASSIFY, {"topic": topic_text(topic), "url": p["url"]}, text[:5000],
                   lambda o: [] if o.get("kind") in ("law", "court", "official", "filing", "paper", "data", "secondary", "empty") else ["bad kind"])
        return {"key": p["key"], "url": p["url"], "read_url": p.get("read_url", p["url"]), "kind": obj["kind"], "on_topic": int(bool(obj.get("on_topic"))),
                "title": (obj.get("title") or links[p["url"]]["title"])[:200], "issuer": (obj.get("issuer") or "")[:120], "date": (obj.get("date") or "")[:40],
                "found_by": links[p["url"]]["found_by"], "chars": p["chars"]}

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(one, pages))
    for d in ("evidence", "negative"):
        shutil.rmtree(topic / "3-pack" / d, ignore_errors=True)
        (topic / "3-pack" / d).mkdir(parents=True)
    seen = {}
    for r in sorted(rows, key=lambda r: r["url"]):
        text = (fetched / f"{r['key']}.txt").read_text()
        digest = rp.sha256_bytes(re.sub(r"\s+", " ", text).encode())[:16] if hasattr(rp, "sha256_bytes") else ""
        r["fingerprint"], r["duplicate_of"] = digest, seen.get(digest, "")
        seen.setdefault(digest, r["key"])
        # a first-page reading misjudges topic too often (it dropped a Supreme Court docket on the California law), so every
        # primary document is kept and extraction decides; topic only decides whether a secondary page is worth mining
        primary = r["kind"] not in ("secondary", "empty") and not r["duplicate_of"]
        r["bucket"] = "evidence" if primary else "negative" if r["kind"] == "secondary" and r["on_topic"] else "dropped"
        if r["bucket"] != "dropped":
            head = f"URL: {r['url']}\nREAD: {r['read_url']}\nTITLE: {r['title']}\nISSUER: {r['issuer']}\nDATE: {r['date']}\nKIND: {r['kind']}\n\n"
            (topic / "3-pack" / r["bucket"] / f"{r['key']}.txt").write_text(head + text)
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["bucket"], r["kind"], r["url"])))
    print(f"{topic.name}: {len(rows)} readable pages ->", dict(Counter(r["bucket"] for r in rows)), "| kinds:", dict(Counter(r["kind"] for r in rows)))
    print("  cost:", cost([SORTER]))


def doc_body(text: str, topic: str) -> str:
    if len(text) <= WHOLE:
        return text
    rp.WHOLE_PAGE_CHARS = WHOLE
    return "\n\n[...]\n\n".join(rp.top_passages(text, topic, k=KEEP, size=WINDOW))


def quote_ok(quote: str, text_n: str) -> bool:
    parts = [rp.norm(p) for p in re.split(r"\.\.\.|…|\[\.\.\.\]", quote or "") if len(rp.norm(p)) >= 15]
    return bool(parts) and all(p in text_n for p in parts)


def facts(topic: Path) -> None:
    docs = sorted((topic / "3-pack" / "evidence").glob("*.txt"))
    ttext, lock = topic_text(topic), threading.Lock()
    jobs = [(m, d) for d in docs for m in MODELS if not (topic / "4-facts" / m.id / f"{d.stem}.json").exists()]

    def one(job):
        m, d = job
        text = d.read_text()
        body = doc_body(text.split("\n\n", 1)[1], ttext)
        try:
            obj = call(m, FACTS, {"topic": ttext}, body, lambda o: [] if isinstance(o.get("facts"), list) and all(isinstance(f, dict) for f in o["facts"])
                       else ["`facts` must be a list of objects"])
        except RuntimeError as e:
            obj = {"facts": [], "error": str(e)[:300]}
        tn = rp.norm(text)
        for i, f in enumerate(obj["facts"]):
            f["id"], f["model"], f["family"] = f"{m.id}-{i + 1}", m.id, m.family
            f["quote_found"] = quote_ok(f.get("quote", ""), tn)
        out = topic / "4-facts" / m.id / f"{d.stem}.json"
        with lock:
            out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(obj, indent=1, ensure_ascii=False))
        return m.id, len(obj["facts"]), sum(f["quote_found"] for f in obj["facts"])

    with ThreadPoolExecutor(max_workers=12) as pool:
        got = list(pool.map(one, jobs))
    per = {m.id: (sum(n for i, n, _ in got if i == m.id), sum(k for i, _, k in got if i == m.id)) for m in MODELS}
    print(f"{topic.name}: {len(docs)} evidence documents, {len(jobs)} extraction calls")
    print("  facts (extracted, quote found):", per)
    print("  cost:", cost(MODELS))


def agree(topic: Path) -> None:
    fdir = topic / "4-facts"
    docs = sorted({p.stem for m in MODELS for p in (fdir / m.id).glob("*.json")})

    def one(doc):
        out = fdir / "groups" / f"{doc}.json"
        if out.exists():
            return json.loads(out.read_text())
        fs = [f for m in MODELS if (fdir / m.id / f"{doc}.json").exists()
              for f in json.loads((fdir / m.id / f"{doc}.json").read_text())["facts"] if f.get("quote_found")]
        if not fs:
            groups = []
        else:
            by = {f["id"]: f for f in fs}
            # on a long document the grouper drops or repeats a few ids; under 5% slips are repaired below, more is a retry
            slips = lambda o: len(by) - len({i for g in o["groups"] for i in g.get("members", []) if i in by}) + \
                sum(len(g.get("members", [])) for g in o["groups"]) - len({i for g in o["groups"] for i in g.get("members", [])})
            obj = call(SORTER, AGREE, {"facts": [{"id": f["id"], "statement": f["statement"]} for f in fs]}, "(the facts are in the payload)",
                       lambda o: [] if isinstance(o.get("groups"), list) and slips(o) <= len(by) * 0.05
                       else ["every fact id must appear in exactly one group"])
            seen, raw = set(), []
            for g in obj["groups"]:
                ids = [i for i in dict.fromkeys(g.get("members", [])) if i in by and i not in seen]
                seen.update(ids)
                raw += [(ids, g.get("statement", ""))] if ids else []
            raw += [([i], by[i]["statement"]) for i in by if i not in seen]  # a fact the grouper left out stands alone
            groups = [{"doc": doc, "statement": s, "families": sorted({by[i]["family"] for i in ids}), "members": [by[i] for i in ids]}
                      for ids, s in raw]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(groups, indent=1, ensure_ascii=False))
        return groups

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = [g for gs in pool.map(one, docs) for g in gs]
    agreed = [g for g in groups if len(g["families"]) == 3]
    queue = [g for g in groups if len(g["families"]) == 2]
    single = [g for g in groups if len(g["families"]) == 1]
    for p, sel in (("A", agreed), ("Q", queue)):  # the gold cites facts by this id; documents are read in a fixed order, so it is stable
        for i, g in enumerate(sel):
            g["gid"] = f"{p}{i + 1:0{max(3, len(str(len(sel))))}d}"
    for name, sel in (("agreed", agreed), ("queue", queue), ("single", single)):
        (fdir / f"{name}.json").write_text(json.dumps(sel, indent=1, ensure_ascii=False))
    print(f"{topic.name}: {len(groups)} distinct facts across {len(docs)} documents -> all three agree {len(agreed)}, two of three {len(queue)}, one only {len(single)}")
    print("  cost:", cost([SORTER]))


if __name__ == "__main__":
    {"classify": classify, "facts": facts, "agree": agree}[sys.argv[1]](Path(sys.argv[2]))
