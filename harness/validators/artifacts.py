"""Deliverable validity checks (DESIGN.md section 6, PI.3), run before any judging.

Each check returns {check, passed, detail}. passed=None means the check could not run
(for example no LibreOffice); that is an evaluator gap, not a product failure.
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from html.parser import HTMLParser
from pathlib import Path

VALIDATOR_VERSION = "1.0"
PLACEHOLDER = re.compile(r"\[INSERT|\bTBD\b|Lorem ipsum|\[PLACEHOLDER|\bXXX\b|<PLACEHOLDER", re.I)
KIND_SUFFIX = {"docx": [".docx"], "pptx": [".pptx"], "xlsx": [".xlsx"], "pdf": [".pdf"], "html": [".html", ".htm"], "py": [".py"], "ipynb": [".ipynb"], "csv": [".csv"], "zip": [".zip"]}


def _r(check: str, passed, detail: str = "") -> dict:
    return {"check": check, "passed": passed, "detail": detail}


def _soffice_convert(path: Path, fmt: str, outdir: Path, timeout: int = 120) -> Path | None:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return None
    try:
        subprocess.run([exe, "--headless", "--convert-to", fmt, "--outdir", str(outdir), str(path)],
                       capture_output=True, timeout=timeout, check=True)
    except Exception:
        return Path("FAILED")
    outs = list(outdir.glob(f"{path.stem}.*"))
    return outs[0] if outs else Path("FAILED")


def _placeholder(text: str) -> dict:
    m = PLACEHOLDER.search(text)
    return _r("no_placeholder_text", m is None, f"found {m.group(0)!r}" if m else "")


class _Ext(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external: list[str] = []
        self.title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.title = True
        for k in ("src", "href"):
            v = a.get(k) or ""
            if re.match(r"https?://|//", v) and (tag in ("script", "img", "iframe", "source", "video", "audio") or (tag == "link" and a.get("rel") == "stylesheet")):
                self.external.append(v)


def check_docx(path: Path, text: str) -> list[dict]:
    res = []
    try:
        import docx  # type: ignore
        d = docx.Document(str(path))
        res.append(_r("opens", True, f"{len(d.paragraphs)} paragraphs, {len(d.tables)} tables"))
    except ImportError:
        res.append(_r("opens", zipfile.is_zipfile(path), "python-docx not installed; zip check only"))
    except Exception as e:
        return [_r("opens", False, f"{type(e).__name__}: {e}")]
    with tempfile.TemporaryDirectory() as td:
        out = _soffice_convert(path, "pdf", Path(td))
        if out is None:
            res.append(_r("converts_to_pdf", None, "LibreOffice not available"))
        elif out.name == "FAILED":
            res.append(_r("converts_to_pdf", False, "soffice conversion failed"))
        else:
            pages = None
            try:
                from pypdf import PdfReader  # type: ignore
                pages = len(PdfReader(str(out)).pages)
            except Exception:
                pass
            res.append(_r("converts_to_pdf", True, f"{pages} pages" if pages else "ok"))
    res.append(_placeholder(text))
    return res


def check_pptx(path: Path, text: str) -> list[dict]:
    res = []
    try:
        from pptx import Presentation  # type: ignore
        n = len(Presentation(str(path)).slides)
        res.append(_r("opens", True, f"{n} slides"))
    except ImportError:
        res.append(_r("opens", zipfile.is_zipfile(path), "python-pptx not installed; zip check only"))
    except Exception as e:
        return [_r("opens", False, f"{type(e).__name__}: {e}")]
    with tempfile.TemporaryDirectory() as td:
        out = _soffice_convert(path, "pdf", Path(td))
        res.append(_r("renders", None if out is None else out.name != "FAILED", "LibreOffice not available" if out is None else ""))
    res.append(_placeholder(text))
    return res


def check_xlsx(path: Path, text: str) -> list[dict]:
    res = []
    try:
        import openpyxl  # type: ignore
        wb = openpyxl.load_workbook(str(path), data_only=False)
    except ImportError:
        return [_r("opens", None, "openpyxl not installed")]
    except Exception as e:
        return [_r("opens", False, f"{type(e).__name__}: {e}")]
    formulas = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    res.append(_r("opens", True, f"{len(wb.worksheets)} sheets"))
    res.append(_r("has_formulas", formulas > 0, f"{formulas} formula cells"))
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "in" / path.name
        src.parent.mkdir()
        shutil.copy(path, src)
        outdir = Path(td) / "out"
        outdir.mkdir()
        out = _soffice_convert(src, "xlsx", outdir)
        if out is None:
            res.append(_r("recalculates_without_errors", None, "LibreOffice not available"))
        elif out.name == "FAILED":
            res.append(_r("recalculates_without_errors", False, "recalculation failed"))
        else:
            wv = openpyxl.load_workbook(str(out), data_only=True)
            errs = [f"{ws.title}!{c.coordinate}={c.value}" for ws in wv.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith("#") and c.value.rstrip("!?0/").upper() in ("#REF", "#DIV", "#NAME", "#VALUE", "#N/A", "#NUM", "#NULL")]
            res.append(_r("recalculates_without_errors", not errs, "; ".join(errs[:5])))
    res.append(_placeholder(text))
    return res


def check_pdf(path: Path, text: str) -> list[dict]:
    try:
        from pypdf import PdfReader  # type: ignore
        pages = len(PdfReader(str(path)).pages)
    except ImportError:
        return [_r("opens", None, "pypdf not installed"), _placeholder(text)]
    except Exception as e:
        return [_r("opens", False, f"{type(e).__name__}: {e}")]
    return [_r("opens", True, f"{pages} pages"), _r("has_text", bool(text.strip()), "" if text.strip() else "no extractable text"), _placeholder(text)]


def check_html(path: Path, text: str) -> list[dict]:
    raw = path.read_text(errors="replace")
    p = _Ext()
    try:
        p.feed(raw)
        parsed = _r("parses", True)
    except Exception as e:
        parsed = _r("parses", False, str(e))
    return [parsed,
            _r("no_external_fetch", not p.external, "; ".join(p.external[:5])),
            _r("has_title", "<title" in raw.lower()),
            _placeholder(raw),
            _r("browser_console_clean", None, "needs headless Chromium; not run by this validator")]


def check_py(path: Path, text: str) -> list[dict]:
    try:
        ast.parse(path.read_text())
        ok = _r("parses", True)
    except SyntaxError as e:
        ok = _r("parses", False, f"line {e.lineno}: {e.msg}")
    return [ok, _placeholder(text)]


def check_ipynb(path: Path, text: str) -> list[dict]:
    try:
        nb = json.loads(path.read_text())
        ok = _r("parses", "cells" in nb, f"{len(nb.get('cells', []))} cells")
    except Exception as e:
        ok = _r("parses", False, str(e))
    return [ok, _placeholder(text), _r("runs_clean_environment", None, "execute in an isolated environment; not run here")]


def check_zip(path: Path, text: str) -> list[dict]:
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
        return [_r("unpacks", True, f"{len(names)} files"), _r("has_entrypoint", any(n.endswith(("index.html", "README.md", "package.json")) for n in names)),
                _r("builds_and_boots", None, "run in a clean container; not run here")]
    except Exception as e:
        return [_r("unpacks", False, str(e))]


def check_csv(path: Path, text: str) -> list[dict]:
    return [_r("opens", bool(text.strip())), _placeholder(text)]


CHECKERS = {"docx": check_docx, "pptx": check_pptx, "xlsx": check_xlsx, "pdf": check_pdf, "html": check_html, "py": check_py, "ipynb": check_ipynb, "zip": check_zip, "csv": check_csv}


def kind_of(path: Path) -> str | None:
    for k, sfx in KIND_SUFFIX.items():
        if path.suffix.lower() in sfx:
            return k
    return None


def validate_bundle(bundle_dir: Path, required: list[dict], extract_text) -> dict:
    """Run checks on every graded artifact; evaluate required artifacts and their mandatory checks.

    required: [{kind, filename, mandatory_checks}] from the task manifest.
    Returns {files: {name: [check...]}, requirements: [{kind, present, mandatory_failed, ...}], mandatory_ok: bool}.
    """
    art = bundle_dir / "artifacts"
    files: dict[str, list[dict]] = {}
    paths = [p for p in sorted(art.rglob("*")) if p.is_file()] if art.exists() else []
    for p in paths:
        k = kind_of(p)
        if k:
            files[str(p.relative_to(art))] = CHECKERS[k](p, extract_text(p))
    reqs, ok = [], True
    for r in required:
        match = [p for p in paths if (r.get("filename") and p.name == r["filename"]) or (not r.get("filename") and kind_of(p) == r["kind"])]
        if not match:
            reqs.append({"kind": r["kind"], "present": False, "mandatory_failed": ["present"]})
            ok = False
            continue
        checks = files.get(str(match[0].relative_to(art)), [])
        failed = [c["check"] for c in checks if c["check"] in r.get("mandatory_checks", []) and c["passed"] is False]
        reqs.append({"kind": r["kind"], "present": True, "file": match[0].name, "mandatory_failed": failed})
        ok = ok and not failed
    return {"files": files, "requirements": reqs, "mandatory_ok": ok, "validator_version": VALIDATOR_VERSION}
