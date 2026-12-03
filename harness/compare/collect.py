"""Collector for deliverables dropped in by hand: turn what the product produced into report.md.

The product's own files are never changed. The deliverable is the longest markdown file or saved
web page (.html), or a PDF when those are only a short summary of it. A PDF is read paragraph by paragraph and every link
annotation becomes an inline link on the words it covers, so citations survive the conversion.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path


def pdf_to_markdown(path: Path) -> str:
    import fitz  # PyMuPDF
    out = []
    for page in fitz.open(str(path)):
        links = [(fitz.Rect(l["from"]), l["uri"]) for l in page.get_links() if l.get("uri")]
        blocks: dict[int, list] = {}
        for x0, y0, x1, y1, word, block, line, _ in page.get_text("words"):
            uri = next((u for r, u in links if r.intersects(fitz.Rect(x0, y0, x1, y1))), None)
            blocks.setdefault(block, []).append((word, uri))
        for words in blocks.values():
            parts, i = [], 0
            while i < len(words):
                word, uri = words[i]
                if uri is None:
                    parts.append(word); i += 1
                    continue
                j = i
                while j < len(words) and words[j][1] == uri:
                    j += 1
                parts.append(f"[{' '.join(w for w, _ in words[i:j])}]({uri})"); i = j
            out.append(" ".join(parts))
    return "\n\n".join(out) + "\n"


# Where each product puts an answer in its page. The last match is the final answer; with no match the page's main text is used.
ANSWER_SELECTORS = ("[data-message-author-role='assistant']", "[data-assistant-markdown-root]", "[data-response-body]", ".font-claude-message",
                    "[data-testid='answer']", ".prose", ".markdown", "article", "main")


def _page(path: Path):
    """A saved chat page and the element holding its final answer."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(path.read_text(errors="ignore"), "html.parser")
    if soup.find("meta", content="Cocoa HTML Writer"):   # page source pasted into TextEdit: the real page is the text of this one
        soup = BeautifulSoup("\n".join(x.get_text() for x in soup.find_all("p")), "html.parser")
    for t in soup(["script", "style", "noscript", "svg", "nav", "header", "footer", "aside", "form", "textarea"]):
        t.decompose()
    for sel in ANSWER_SELECTORS:
        found = [n for n in soup.select(sel) if len(n.get_text(" ", strip=True).split()) >= 150]
        if found:
            return soup, found[-1]
    return soup, soup.body or soup


def html_to_markdown(path: Path) -> str:
    """The final answer in a saved chat page, as markdown with its links and tables kept."""
    from markdownify import markdownify
    node = _page(path)[1]
    for t in node(["button"]):
        t.decompose()
    return re.sub(r"\n{3,}", "\n\n", markdownify(str(node), heading_style="ATX", strip=["img"])).strip() + "\n"


def page_info(path: Path) -> dict:
    """What a saved chat page shows around the answer: its title, how long the run took, and the sources it lists
    outside the answer text (a Sources panel), each with the label the product gives it."""
    soup, node = _page(path)
    inside = {a["href"] for a in node.find_all("a", href=True)}
    listed, seen = [], set()
    for a in soup.find_all("a", href=True):
        u = clean_links(f"]({a['href']})")[2:-1]
        if a["href"].startswith("http") and u not in seen and node not in a.parents and len(a.get_text(" ", strip=True).split()) >= 3:
            seen.add(u)
            listed.append({"url": u, "label": a.get_text(" | ", strip=True)[:400], "cited_in_answer": a["href"] in inside})
    text = soup.get_text("\n", strip=True)
    took = re.search(r"(?:Worked for|Finished|Thought for|Researched for)\s*\n?\s*((?:\d+\s*h\s*)?(?:\d+\s*m\s*)?(?:\d+\s*s)?)", text)
    more = re.search(r"Also reviewed\s*\n?\s*(\d+)", text)
    return {"title": soup.title.get_text(strip=True) if soup.title else None, "time_taken": took.group(1).strip() if took and took.group(1).strip() else None,
            "sources_listed": listed, "sources_reviewed_but_not_listed": int(more.group(1)) if more else None}


MARK = re.compile(r"\[(E?\d+)(?:\.\d+)?\](?!\()")   # [13], or Decover's [E46] and [E46.1] (a passage of source E46)


VIEW = "final-view.json"   # a Decover engine run, as GET /runs/{id} returns it


def view_info(path: Path) -> dict:
    """The same facts as page_info for a Decover engine run, plus what its own records say about the run."""
    rec = json.loads(path.read_text())
    v = rec["view"]
    took = lambda a, b: round((datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds(), 1) if a and b else None
    listed = [{"url": s["url"], "label": re.sub(r"</?fc>", "", f"{s['id']} | {s.get('title', '')}"), "cited_in_answer": bool(s.get("cited"))} for s in v.get("sources") or []]
    done = took(rec.get("createdAt"), v.get("doneAt") or rec.get("finishedAt"))
    return {"title": None, "time_taken": f"{int(done // 60)}m {int(done % 60)}s" if done is not None else None, "sources_listed": listed, "sources_reviewed_but_not_listed": None,
            "answer": v.get("answer") or "", "prompt": v.get("prompt"),
            "run_facts": {"run_id": rec.get("runId"), "thread_id": rec.get("threadId"), "status": rec.get("status"), "effort_asked": rec.get("effort"), "effort_worked": v.get("workingEffort"),
                          "seconds_to_answer": done, "seconds_total": took(rec.get("createdAt"), rec.get("finishedAt")), "cost_usd": (v.get("usage") or {}).get("costUsd"),
                          "files": [{k: a.get(k) for k in ("fileName", "kind", "version", "pages", "problems")} for a in v.get("artifacts") or []],
                          "own_checks": {k: x for k, x in (v.get("checks") or {}).items() if k != "notes" and not isinstance(x, (list, dict))}}}


def resolve_numbered(md: str, sources: str) -> tuple[str, int, int]:
    """Turn numbered markers like [13] or [E46.1] into links, using the product's own source list.

    Returns (text, markers resolved, markers left). The source list itself is cut from the text, because once
    every marker carries its link the list would only be read as a second set of citations.
    """
    urls = {}
    for line in sources.splitlines():
        m = re.match(r"\W*\[(E?\d+)\]\W*(.*)$", line.strip())
        u = re.search(r"https?://[^\s)\]>]+", line)
        if m and u:
            urls.setdefault(m.group(1), u.group(0).rstrip(".,;"))
    if not urls:
        return md, 0, len(MARK.findall(md))
    lines = md.splitlines()
    for i in range(len(lines) - 1, -1, -1):   # cut the "Sources" section, up to the next heading
        if re.fullmatch(r"\W*(sources|references|citations|works cited)\W*", lines[i].strip(), re.I):
            j = next((k for k in range(i + 1, len(lines)) if lines[i].startswith("#") and lines[k].startswith("#")), len(lines))
            rest = [l for l in lines[i + 1:j] if l.strip()]
            if rest and sum("http" in l for l in rest) >= len(rest) * 0.4:
                lines = lines[:i] + lines[j:]
            break
    done = left = 0
    def link(m):
        nonlocal done, left
        if m.group(1) in urls:
            done += 1
            return f"{m.group(0)}({urls[m.group(1)]})"
        left += 1
        return m.group(0)
    return MARK.sub(link, "\n".join(lines)) + "\n", done, left


SIDE = re.compile(r"sources?\.(txt|md)", re.I)   # the product's Sources panel, saved beside the answer
REF_DEF = re.compile(r"^[ \t]*\[([^\]\n]+)\]:[ \t]*<?(https?://[^\s>]+)>?.*$", re.M)


def resolve_references(md: str, side: str = "") -> tuple[str, int]:
    """Turn reference-style links ([Delta][d] with a "[d]: url" line elsewhere) into ordinary inline links."""
    urls = {k.lower(): u for k, u in REF_DEF.findall(side + "\n" + md)}
    if not urls:
        return md, 0
    md, done = REF_DEF.sub("", md), 0
    def full(m):
        nonlocal done
        u = urls.get((m.group(2) or m.group(1)).lower())
        if not u:
            return m.group(0)
        done += 1
        return f"[{m.group(1)}]({u})"
    md = re.sub(r"\[([^\]\n]+)\]\[([^\]\n]*)\]", full, md)
    md = re.sub(r"(?<!\])\[([^\]\n]+)\](?![(\[:])", full, md)   # a bare [d]
    return re.sub(r"\n{3,}", "\n\n", md), done


def clean_links(md: str) -> str:
    """Drop what the product adds to a link for its own tracking, so the same page is one address everywhere."""
    def fix(m):
        u = m.group(1).replace("\\", "")
        u = re.sub(r"([?&])utm_[a-z]+=[^&#)]*&?", r"\1", u).rstrip("?&")
        return f"]({u})"
    return re.sub(r"\]\((https?://[^)\s]+)\)", fix, md)


def collect(run_dir: Path) -> str | None:
    """Write report.md in a run folder that has none. Returns the name of the file it came from.

    The deliverable is the longest of the answer and the files the product made, so a short chat summary
    does not stand in for the memo it points to.
    """
    if (run_dir / "report.md").exists():
        return None
    texts, views = {}, []
    for p in run_dir.iterdir():
        if p.suffix.lower() == ".pdf" and p.name != "page.pdf":
            texts[p] = pdf_to_markdown(p)
        elif p.suffix.lower() == ".md" and p.name != "report.md" and not SIDE.fullmatch(p.name):
            texts[p] = p.read_text()
        elif p.suffix.lower() in (".html", ".htm"):
            texts[p] = html_to_markdown(p)
        elif p.name.endswith(VIEW):
            views.append(view_info(p))
            texts[p] = views[-1]["answer"]
    if not texts:
        return None
    # markdown keeps its tables, a converted PDF does not: the PDF is used only when the markdown is a short summary of it
    size = lambda p: len(texts[p].split()) * (0.5 if p.suffix.lower() == ".pdf" else 1)
    src = max(texts, key=size)
    side = "\n".join(p.read_text() for p in sorted(run_dir.iterdir()) if SIDE.fullmatch(p.name))
    side += "\n" + "\n".join(f"[{s['label'].split(' | ')[0]}] {s['url']}" for v in views for s in v["sources_listed"])
    texts[src], refs = resolve_references(texts[src], side)
    # the deliverable's own source list decides what its numbers mean; a separate list is used only for numbers it lacks
    others = "\n".join(t for p, t in texts.items() if p != src)
    md, done, left = resolve_numbered(texts[src], texts[src] + "\n" + side + "\n" + others)
    md = clean_links(md)
    (run_dir / "report.md").write_text(md)
    meta = run_dir / "run.json"
    rec = json.loads(meta.read_text()) if meta.exists() else {"product": run_dir.parent.name, "run": run_dir.name, "state": "completed", "report": True,
                                                                "seconds": None, "usage": {}, "reason": "", "deviations": []}
    rec.update(report_from=src.name, reference_links_resolved=refs, numbered_citations_linked=done, numbered_citations_without_a_source=left)
    meta.write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    return src.name
