"""Collector for deliverables dropped in by hand: turn what the product produced into report.md.

The product's own files are never changed. Order of preference: answer.md (the product's Copy button),
then the largest PDF or markdown file it created. A PDF is read paragraph by paragraph and every link
annotation becomes an inline link on the words it covers, so citations survive the conversion.
"""
from __future__ import annotations

import json
import re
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


def resolve_numbered(md: str, sources: str) -> tuple[str, int, int]:
    """Turn numbered markers like [13] into links, using the product's own source list.

    Returns (text, markers resolved, markers left). The source list itself is cut from the text, because once
    every marker carries its link the list would only be read as a second set of citations.
    """
    urls = {}
    for line in sources.splitlines():
        m = re.match(r"\W*\[(\d+)\]\W*(.*)$", line.strip())
        u = re.search(r"https?://[^\s)\]>]+", line)
        if m and u:
            urls.setdefault(m.group(1), u.group(0).rstrip(".,;"))
    if not urls:
        return md, 0, len(re.findall(r"\[\d+\](?!\()", md))
    lines = md.splitlines()
    for i in range(len(lines) - 1, -1, -1):   # cut a trailing "Sources" section
        if re.fullmatch(r"\W*(sources|references|citations|works cited)\W*", lines[i].strip(), re.I):
            rest = [l for l in lines[i + 1:] if l.strip()]
            if rest and sum("http" in l for l in rest) >= len(rest) * 0.4:
                lines = lines[:i]
            break
    done = left = 0
    def link(m):
        nonlocal done, left
        if m.group(1) in urls:
            done += 1
            return f"[{m.group(1)}]({urls[m.group(1)]})"
        left += 1
        return m.group(0)
    return re.sub(r"\[(\d+)\](?!\()", link, "\n".join(lines)) + "\n", done, left


def collect(run_dir: Path) -> str | None:
    """Write report.md in a run folder that has none. Returns the name of the file it came from.

    The deliverable is the longest of the answer and the files the product made, so a short chat summary
    does not stand in for the memo it points to.
    """
    if (run_dir / "report.md").exists():
        return None
    texts = {}
    for p in run_dir.iterdir():
        if p.suffix.lower() == ".pdf" and p.name != "page.pdf":
            texts[p] = pdf_to_markdown(p)
        elif p.suffix.lower() == ".md" and p.name not in ("report.md",):
            texts[p] = p.read_text()
    if not texts:
        return None
    src = max(texts, key=lambda p: len(texts[p].split()))
    side = "\n".join((run_dir / n).read_text() for n in ("sources.txt",) if (run_dir / n).exists())
    # the deliverable's own source list decides what its numbers mean; a separate list is used only for numbers it lacks
    others = "\n".join(t for p, t in texts.items() if p != src)
    md, done, left = resolve_numbered(texts[src], texts[src] + "\n" + side + "\n" + others)
    (run_dir / "report.md").write_text(md)
    meta = run_dir / "run.json"
    rec = json.loads(meta.read_text()) if meta.exists() else {"product": run_dir.parent.name, "run": run_dir.name, "state": "completed", "report": True,
                                                                "seconds": None, "usage": {}, "reason": "", "deviations": []}
    rec.update(report_from=src.name, numbered_citations_linked=done, numbered_citations_without_a_source=left)
    meta.write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    return src.name
