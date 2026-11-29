"""Collector: read a markdown report into citations and sections, and snapshot the cited pages."""
from __future__ import annotations

import json
import math
import re
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from ..extract import _html_text, _pdf_text
from ..util import sha256_bytes

LINK = re.compile(r"\[([^\]]*)\]\((https?://[^)\s]+)\)")
BARE_URL = re.compile(r"(?<![(\[<])\bhttps?://[^\s)>\]]+")
FOOTNOTE = re.compile(r"\[\^?\d+\](?!\()")
HEADING = re.compile(r"^#{1,6}\s+(.*\S)\s*$")
MAX_BYTES = 40_000_000
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def norm(text: str) -> str:
    """Comparison form for checking that a judge's quote really is in the text."""
    text = LINK.sub(r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>|\[\]()]", " ", text)).strip().lower()


def words(text: str) -> int:
    return len(re.findall(r"\b[\w'’-]+\b", LINK.sub(r"\1", text)))


def sections(md: str) -> list[tuple[str, str]]:
    """(heading, body) pairs in document order."""
    out: list[tuple[str, list[str]]] = []
    for line in md.splitlines():
        m = HEADING.match(line)
        if m:
            out.append((m.group(1), []))
        elif out:
            out[-1][1].append(line)
    return [(h, "\n".join(b)) for h, b in out]


def citations(md: str) -> list[dict]:
    """Each inline link with the statement it is attached to: the text on its line since the previous link.

    A link in the middle of a sentence carries that whole sentence. If a later link closes the same sentence,
    the earlier one only names an authority: it is a mention, bucketed but not judged for support.
    """
    out: list[dict] = []
    for lineno, line in enumerate(md.splitlines(), 1):
        table = line.lstrip().startswith("|")
        links = list(LINK.finditer(line))
        prev_end, prev_claim = 0, ""
        for k, m in enumerate(links):
            seg = LINK.sub(r"\1", line[prev_end:m.start()])
            after = line[m.end():links[k + 1].start() if k + 1 < len(links) else len(line)]
            if table:  # table row: the statement is the cell holding the link
                seg, after = seg.rsplit("|", 1)[-1], after.split("|", 1)[0]
            mid = (not re.search(r"[.!?:]\W*$", seg) and re.match(r"\W*[a-z]", after)
                   and not re.fullmatch(r"\W*(and|or|see also)?\W*", after))
            end = re.search(r"[.!?](?=\s|$)", after)
            mention = bool(mid and k + 1 < len(links) and (not end or not after[end.end():].strip()))
            if mid and not mention:
                seg += m.group(1) + (after[:end.end()] if end else after)
            claim = "" if mention else re.sub(r"^[\s\-*>|.,;:()]+|[\s(|]+$", "", seg)
            if not mention and len(claim) < 15:  # links placed side by side support the same statement
                claim = prev_claim
            if not mention and len(claim) < 15:  # a link that opens its line: the statement is what follows it
                claim = re.sub(r"^[\s\-*>|.,;:()]+|[\s(|]+$", "", m.group(1) + " " + LINK.sub(r"\1", after))
            out.append({"n": len(out) + 1, "line": lineno, "url": m.group(2), "anchor": m.group(1), "claim": claim, "mention": mention})
            if not mention:  # a mention stays inside the statement of the link that closes the sentence
                prev_end, prev_claim = m.end(), claim
    return out


AUTHORITY = re.compile(r"§+\s*[\d.]+[a-z]?(?:\([a-z0-9]+\))*|\b[A-Z][\w.'&-]+ v\.? [A-Z][\w.'&-]+|\b(?:SB|AB) \d+\b|CACI No\. \d+")


def named_authorities(md: str) -> list[str]:
    """Authorities the report names in its text (code sections, cases, bills), linked or not."""
    return sorted({re.sub(r"\s+", " ", a) for a in AUTHORITY.findall(LINK.sub(r"\1", md))})


def format_check(rule: dict, md: str) -> tuple[bool, str]:
    secs = sections(md)
    heads = [h.lower() for h, _ in secs]
    if "sections_in_order" in rule:
        pos = -1
        for key in rule["sections_in_order"]:
            nxt = next((i for i in range(pos + 1, len(heads)) if key in heads[i]), None)
            if nxt is None:
                return False, f"no heading containing {key!r} after position {pos + 1}"
            pos = nxt
        return True, ""
    if "max_words" in rule:
        n = words(md)
        return n <= rule["max_words"], f"{n} words"
    if "section_max_words" in rule:
        for key, limit in rule["section_max_words"].items():
            body = next((b for h, b in secs if key in h.lower()), None)
            if body is None:
                return False, f"no {key!r} section"
            if words(body) > limit:
                return False, f"{key}: {words(body)} words"
        return True, ""
    if "inline_links_only" in rule:
        bare = len(BARE_URL.findall(LINK.sub("", md)))
        foot = len(FOOTNOTE.findall(md))
        n = len(LINK.findall(md))
        return n > 0 and not bare and not foot, f"{n} inline links, {bare} bare URLs, {foot} footnote markers"
    raise ValueError(f"unknown format rule {rule}")


def numbers_present(values: dict, md: str) -> list[str]:
    """Names of the numeric values that do not appear in the report."""
    digits = re.sub(r"(?<=\d),(?=\d{3})", "", md)
    return [k for k, v in values.items() if not re.search(rf"(?<![\d.]){int(v)}(?![\d])", digits)]


# ---- page snapshots -------------------------------------------------------

def _json_text(raw: str) -> str:
    def walk(o):
        if isinstance(o, str):
            return [o] if len(o) > 40 else []
        if isinstance(o, dict):
            o = list(o.values())
        return [s for x in o for s in walk(x)] if isinstance(o, list) else []
    return "\n\n".join(walk(json.loads(raw)))


def snapshot(url: str, cache_dir: Path, timeout: float = 45.0) -> dict:
    """Fetch a cited page once and keep its text. access: ok | blocked | missing | error | unreadable."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = sha256_bytes(url.encode())[:20]
    meta_path, text_path = cache_dir / f"{key}.json", cache_dir / f"{key}.txt"
    if meta_path.exists():
        return {**json.loads(meta_path.read_text()), "text": text_path.read_text() if text_path.exists() else ""}
    meta, text = {"url": url, "access": "error", "http": None, "detail": ""}, ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, ctype, meta["http"] = r.read(MAX_BYTES), r.headers.get("content-type", "").lower(), r.status
        if "pdf" in ctype or raw[:5] == b"%PDF-":
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(raw)
                f.flush()
                text = _pdf_text(Path(f.name))
        elif "json" in ctype:
            text = _json_text(raw.decode("utf-8", "replace"))
        else:
            text = _html_text(raw.decode("utf-8", "replace"))
        meta["access"] = "ok" if len(text.strip()) > 200 and "extraction unavailable" not in text else "unreadable"
    except urllib.error.HTTPError as e:
        meta.update(http=e.code, access="blocked" if e.code in (401, 403, 429, 999) else "missing")
    except Exception as e:  # network, TLS, malformed PDF or JSON: recorded, never scored as a bad citation
        meta["detail"] = f"{type(e).__name__}: {e}"[:200]
    meta["chars"] = len(text)
    text_path.write_text(text)
    meta_path.write_text(json.dumps(meta, indent=2))
    return {**meta, "text": text}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2 or t.isdigit()}


WHOLE_PAGE_CHARS = 300_000  # about 75,000 tokens: below this the judge reads the whole page


def top_passages(text: str, query: str, k: int = 8, size: int = 1800) -> list[str]:
    """The whole page when it fits. For a larger one, the k windows that best match the claim:
    a term found in few windows counts for more, and a number (section, amount) counts triple."""
    if len(text) <= WHOLE_PAGE_CHARS:
        return [text]
    q = _tokens(query)
    chunks = [text[i:i + size] for i in range(0, len(text), size - 300)]
    hits = [_tokens(c) & q for c in chunks]
    df = {t: sum(t in h for h in hits) for t in q}
    weight = lambda t: (3 if t.isdigit() else 1) * math.log(1 + len(chunks) / df[t])
    scored = sorted(((sum(weight(t) for t in h), -i) for i, h in enumerate(hits) if h), reverse=True)
    return [chunks[-i] for _, i in scored[:k]]


def same_authority(a: str, b: str) -> bool:
    """True when two URLs name the same statute section or bill, whatever the host page looks like."""
    if a == b:
        return True
    qa, qb = parse_qs(urlparse(a).query), parse_qs(urlparse(b).query)
    for keys in (("lawCode", "sectionNum"), ("bill_id",)):
        if all(k in qa and k in qb for k in keys):
            return all(qa[k][0].upper().rstrip(".") == qb[k][0].upper().rstrip(".") for k in keys)
    return False
