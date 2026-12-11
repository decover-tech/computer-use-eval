"""Put one product's dropped files into a common shape, so every answer can be read and graded the same way.

Reads a run folder (answer.md, a saved page .html, PDFs, a source list, or a Decover engine run's final-view.json) and writes:
  answer.md               the deliverable as text with its links and tables
  citations.json          every link in the answer with the statement it is attached to
  sources_cited.json      the distinct pages the answer cites, and how often
  sources_listed.json     the sources the product lists beside the answer (its Sources panel), cited or not
  tables.md               the tables from the answer
  meta.json               counts, where each part came from, and what the page says about the run
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from . import report as rp
from .collect import VIEW, collect, page_info, view_info

host = lambda u: re.sub(r"^https?://(www\.)?([^/:]+).*", r"\2", u).lower()


def normalize(run_dir: Path, out_dir: Path, task_id: str = "", prompt: str = "") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "report.md").unlink(missing_ok=True)
    src = collect(run_dir)
    md = (run_dir / "report.md").read_text() if src else ""
    (out_dir / "answer.md").write_text(md)
    cites = rp.citations(md)
    dump = lambda name, obj: (out_dir / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    dump("citations.json", [{"n": i + 1, "url": c["url"], "site": host(c["url"]), "statement": c["claim"]} for i, c in enumerate(cites)])
    count: dict[str, int] = {}
    for c in cites:
        count[c["url"]] = count.get(c["url"], 0) + 1
    dump("sources_cited.json", [{"url": u, "site": host(u), "times_cited": n} for u, n in sorted(count.items(), key=lambda x: -x[1])])
    pages = [page_info(p) for p in sorted(run_dir.iterdir()) if p.suffix.lower() in (".html", ".htm")]
    pages += [view_info(p) for p in sorted(run_dir.iterdir()) if p.name.endswith(VIEW)]
    listed = {s["url"]: {**s, "site": host(s["url"]), "cited_in_answer": s["url"] in count} for pg in pages for s in pg["sources_listed"]}
    dump("sources_listed.json", list(listed.values()))
    tables = [b for b in re.split(r"\n\s*\n", md) if b.lstrip().startswith("|")]
    (out_dir / "tables.md").write_text("\n\n".join(tables) + "\n")
    meta = {"task": task_id, "product": run_dir.parent.name, "run": run_dir.name, "answer_from": src, "inputs": sorted(p.name for p in run_dir.iterdir() if p.name not in ("report.md", "run.json", "grade.json") and not p.name.startswith(".")),
            "words": rp.words(md), "tables": len(tables), "citations": len(cites), "sources_cited": len(count), "sites_cited": len({host(u) for u in count}),
            "sources_listed": len(listed), "sources_reviewed_but_not_listed": next((pg["sources_reviewed_but_not_listed"] for pg in pages if pg["sources_reviewed_but_not_listed"]), None),
            "page_title": next((pg["title"] for pg in pages if pg["title"]), None), "time_taken": next((pg["time_taken"] for pg in pages if pg["time_taken"]), None),
            "run_facts": next((pg["run_facts"] for pg in pages if pg.get("run_facts")), None)}
    dump("meta.json", meta)
    if prompt:
        (out_dir / "PROMPT.txt").write_text(prompt + "\n")
    return meta


def normalize_set(root: Path) -> list[dict]:
    """Normalise every <task>/<product>/<run>/ folder under a dated batch that holds files into _normalized/, and write the index.
    The request is <task>/PROMPT.txt, or <task>/PROMPT-<run>.txt for a follow-up turn. Folders starting with _ are skipped."""
    index = []
    for run in sorted(p for p in root.glob("[!_]*/[!_]*/*") if p.is_dir() and any(not f.name.startswith(".") for f in p.iterdir())):
        task = run.parts[-3]
        prompt = next((f for f in (run.parents[1] / f"PROMPT-{run.name}.txt", run.parents[1] / "PROMPT.txt") if f.exists()), None)
        index.append(normalize(run, root / "_normalized" / task / run.parent.name / run.name, task, prompt.read_text().strip() if prompt else ""))
    (root / "_normalized").mkdir(exist_ok=True)
    (root / "_normalized" / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    return index


if __name__ == "__main__":
    import sys
    for m in normalize_set(Path(sys.argv[1])):
        print(f"{m['task']:<36} {m['product']:<16} {m['run']:<6} words {m['words']:>5}  tables {m['tables']:>2}  citations {m['citations']:>3}  sources cited {m['sources_cited']:>3}  listed {m['sources_listed']:>3}")
