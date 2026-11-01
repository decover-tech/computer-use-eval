"""One shared, versioned extractor builds the normalized text view (DESIGN.md section 7a).

Content judges see this view: the final message plus text extracted from artifacts.
No rewriting, no truncation. Product identity never appears because bundles carry none.
"""
from __future__ import annotations

import html
import json
import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path

EXTRACTOR_VERSION = "1.0"
TEXT_SUFFIXES = {".md", ".txt", ".csv", ".json", ".py", ".js", ".css", ".tsv", ".yaml", ".yml", ".xml"}


class _Strip(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if tag in ("p", "div", "li", "tr", "h1", "h2", "h3", "h4", "br"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _html_text(raw: str) -> str:
    p = _Strip()
    p.feed(raw)
    return html.unescape(re.sub(r"\n\s*\n+", "\n\n", "".join(p.parts))).strip()


def _docx_para(p) -> str:
    """A paragraph's text, each link followed by the address it opens."""
    out = []
    for item in p.iter_inner_content():
        text = item.text
        address = getattr(item, "address", "")
        out.append(f"{text} <{address}>" if address and address not in text else text)
    return "".join(out)


def _docx_text(path: Path) -> str:
    try:
        import docx  # type: ignore
        d = docx.Document(str(path))
        parts = [_docx_para(p) for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                parts.append(" | ".join(" ".join(_docx_para(p) for p in c.paragraphs) for c in row.cells))
        return "\n".join(parts)
    except ImportError:
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf8", "ignore")
        return re.sub(r"<[^>]+>", " ", xml.replace("</w:p>", "\n"))


def _pptx_text(path: Path) -> str:
    try:
        from pptx import Presentation  # type: ignore
        def para(p) -> str:
            # A linked run is shown with the address it opens, as a reader
            # clicking it would find.
            return "".join(
                f"{r.text} <{r.hyperlink.address}>" if r.hyperlink.address else r.text for r in p.runs
            )

        out = []
        for i, s in enumerate(Presentation(str(path)).slides, 1):
            out.append(f"--- slide {i} ---")
            for sh in s.shapes:
                if sh.has_text_frame:
                    out.append("\n".join(para(p) for p in sh.text_frame.paragraphs))
                elif getattr(sh, "has_table", False) and sh.has_table:
                    for row in sh.table.rows:
                        out.append(" | ".join(
                            " ".join(para(p) for p in cell.text_frame.paragraphs) for cell in row.cells))
            if s.has_notes_slide:
                out.append("[notes] " + s.notes_slide.notes_text_frame.text)
        return "\n".join(out)
    except ImportError:
        with zipfile.ZipFile(path) as z:
            names = sorted(n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml", n))
            return "\n".join(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf8", "ignore")) for n in names)


def _xlsx_text(path: Path) -> str:
    """Values and formulas both, so judges can see live formulas."""
    import openpyxl  # type: ignore
    wf = openpyxl.load_workbook(str(path), data_only=False)
    wv = openpyxl.load_workbook(str(path), data_only=True)
    out = []
    for ws in wf.worksheets:
        out.append(f"--- sheet {ws.title} ---")
        wsv = wv[ws.title]
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                v = wsv[c.coordinate].value
                if isinstance(c.value, str) and c.value.startswith("="):
                    out.append(f"{c.coordinate}: {c.value}  => {v}")
                else:
                    out.append(f"{c.coordinate}: {c.value}")
    return "\n".join(out)


def _pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        return f"[pdf text extraction unavailable: install pypdf] {path.name}"
    pages = []
    for page in PdfReader(str(path)).pages:
        links = []
        for annot in page.get("/Annots") or []:
            uri = (annot.get_object().get("/A") or {}).get("/URI")
            if uri and uri not in links:
                links.append(str(uri))
        text = page.extract_text() or ""
        pages.append(text + (f"\n[links on this page: {' '.join(links)}]" if links else ""))
    return "\n".join(pages)


def _ipynb_text(path: Path) -> str:
    nb = json.loads(path.read_text())
    out = []
    for c in nb.get("cells", []):
        out.append(f"[{c.get('cell_type')}]\n" + "".join(c.get("source", [])))
        for o in c.get("outputs", []):
            if "text" in o:
                out.append("[output]\n" + "".join(o["text"]))
    return "\n".join(out)


def extract_text(path: Path) -> str:
    s = path.suffix.lower()
    try:
        if s in TEXT_SUFFIXES:
            return path.read_text(errors="replace")
        if s in (".html", ".htm"):
            return _html_text(path.read_text(errors="replace"))
        if s == ".docx":
            return _docx_text(path)
        if s == ".pptx":
            return _pptx_text(path)
        if s == ".xlsx":
            return _xlsx_text(path)
        if s == ".pdf":
            return _pdf_text(path)
        if s == ".ipynb":
            return _ipynb_text(path)
        if s == ".zip":
            with zipfile.ZipFile(path) as z:
                return "\n".join(f"[zip member] {n}" for n in z.namelist())
    except Exception as e:  # an evaluator parser crash is not a malformed output (section 6)
        return f"[extractor error: {type(e).__name__}: {e}]"
    return f"[binary file: {path.name}]"


def normalized_view(bundle_dir: Path) -> str:
    parts = []
    fm = bundle_dir / "final_message.md"
    parts.append("=== final_message ===\n" + (fm.read_text(errors="replace") if fm.exists() else "[no final message by the cutoff]"))
    art = bundle_dir / "artifacts"
    if art.exists():
        for p in sorted(art.rglob("*")):
            if p.is_file():
                parts.append(f"=== artifact: {p.relative_to(art)} ===\n{extract_text(p)}")
    return "\n\n".join(parts)
