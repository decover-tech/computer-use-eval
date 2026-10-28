"""Canonical run bundle (DESIGN.md section 7a).

    runs/<run_id>/raw/            raw capture, hashed, never edited
    runs/<run_id>/bundle/final_message.md
    runs/<run_id>/bundle/artifacts/
    runs/<run_id>/bundle/sources.json
    runs/<run_id>/bundle/run.json   analysis only; content judges never read it
    runs/<run_id>/late/           artifacts available after the cutoff: kept, never graded

Conversion is lossless. Nothing here summarizes, repairs, reformats or reorders content.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from .extract import extract_text
from .models import ArtifactRecord
from .sources import extract_sources
from .util import hash_tree, iso, sha256_bytes, sha256_file, sha256_json


def build_bundle(
    run_dir: Path,
    final_message: str | None,
    final_message_utc: datetime | None,
    artifacts: list[tuple[Path, datetime | None]],
    deadline: datetime,
    extra_sources_text: str | None = None,
) -> dict:
    bundle = run_dir / "bundle"
    art_dir = bundle / "artifacts"
    late_dir = run_dir / "late"
    art_dir.mkdir(parents=True, exist_ok=True)

    records: list[ArtifactRecord] = []
    has_text = final_message is not None and final_message.strip() != ""
    fm_ok = has_text and (final_message_utc is None or final_message_utc <= deadline)
    if has_text and not fm_ok:
        late_dir.mkdir(exist_ok=True)
        (late_dir / "final_message.md").write_text(final_message)
    if fm_ok:
        (bundle / "final_message.md").write_text(final_message)

    for src, avail in artifacts:
        late = avail is not None and avail > deadline
        dest_root = late_dir if late else art_dir
        dest_root.mkdir(parents=True, exist_ok=True)
        dest = dest_root / src.name
        shutil.copy2(src, dest)
        rel = ("late/" if late else "bundle/artifacts/") + src.name
        records.append(ArtifactRecord(path=rel, sha256=sha256_file(dest),
                                      available_utc=iso(avail) if avail else None, graded=not late, late=late))

    sources = []
    if fm_ok:
        sources += extract_sources(final_message, "final_message")
    for r in records:
        if r.graded:
            sources += extract_sources(extract_text(run_dir / r.path), r.path)
    if extra_sources_text:  # sources panel captured by the scripted operator procedure at the cutoff
        sources += extract_sources(extra_sources_text, "sources_panel")
    seen, uniq = set(), []
    for s in sources:
        key = (s["identifier"], s["claim_location"])
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    (bundle / "sources.json").write_text(json.dumps(uniq, indent=2))

    return {"final_message_available": fm_ok, "artifacts": records, "bundle_hashes": hash_tree(bundle)}


def raw_capture_hash(raw_dir: Path | None) -> str:
    return sha256_json(hash_tree(raw_dir)) if raw_dir and raw_dir.exists() else sha256_bytes(b"")
