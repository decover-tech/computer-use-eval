"""Source extraction and deterministic citation resolution (DESIGN.md sections 6, 7a, B.3 D2).

Entailment (does the source support the claim) is a model/human judgment and is not done here.
This module only records what was cited and whether the identifier resolves.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

URL = re.compile(r"https?://[^\s)>\]\"'<]+")
DOI = re.compile(r"\b10\.\d{4,9}/[^\s)>\]\"'<]+")
TRAIL = ".,;:"


def extract_sources(text: str, location_prefix: str = "final_message") -> list[dict]:
    """Every identifier cited in text, as {identifier, kind, claim_location}."""
    out, seen = [], set()
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in URL.finditer(line):
            ident = m.group(0).rstrip(TRAIL)
            kind = "url"
            if (location_prefix, ident) not in seen:
                seen.add((location_prefix, ident))
                out.append({"identifier": ident, "kind": kind, "claim_location": f"{location_prefix}:{lineno}"})
        for m in DOI.finditer(line):
            ident = "doi:" + m.group(0).rstrip(TRAIL)
            if (location_prefix, ident) not in seen:
                seen.add((location_prefix, ident))
                out.append({"identifier": ident, "kind": "doi", "claim_location": f"{location_prefix}:{lineno}"})
    return out


def resolve(identifier: str, timeout: float = 15.0) -> dict:
    """resolved | blocked | unresolved | error. A broken URL is not necessarily an invented source."""
    url = identifier
    if identifier.startswith("doi:"):
        url = "https://doi.org/" + identifier[4:]
    if not url.startswith("http"):
        return {"status": "not_checkable"}
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (cueval citation check)"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"status": "resolved", "http": r.status}
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 999):
            return {"status": "blocked", "http": e.code}  # paywall or bot block: not proof of fabrication
        return {"status": "unresolved", "http": e.code}
    except Exception as e:
        return {"status": "error", "detail": type(e).__name__}


def resolve_all(sources: list[dict], cache_path: Path | None = None) -> list[dict]:
    cache = json.loads(cache_path.read_text()) if cache_path and cache_path.exists() else {}
    out = []
    for s in sources:
        r = cache.get(s["identifier"]) or resolve(s["identifier"])
        cache[s["identifier"]] = r
        out.append({**s, "resolution": r})
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=2))
    return out


def audit_stats(resolved: list[dict]) -> dict:
    n = len(resolved)
    by = {k: sum(1 for s in resolved if s["resolution"]["status"] == k) for k in ("resolved", "blocked", "unresolved", "error", "not_checkable")}
    return {
        "cited": n,
        "counts": by,
        "unresolved_share": (n - by["resolved"]) / n if n else None,
        "note": "Resolution is deterministic; support/entailment is judged separately. Unresolved links earn no support credit.",
    }
