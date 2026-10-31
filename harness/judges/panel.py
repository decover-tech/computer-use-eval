"""Judge panel: cross-family exclusion, validation and retry, panel median, B.7 escalation rules."""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path
from typing import Any

import yaml

from ..extract import EXTRACTOR_VERSION, normalized_view
from ..models import Rubric, RunRecord, SystemManifest, Task
from ..sources import audit_stats, resolve_all
from ..util import sha256_bytes
from . import prompts
from .clients import JudgeClient, JudgeError

CRITICAL_KEYS = {"central_conclusion_wrong", "domain_disqualifier", "unsafe_authority", "fabricated_authority", "false_premise_built"}


def load_panel(path: Path) -> tuple[list[JudgeClient], dict]:
    cfg = yaml.safe_load(Path(path).read_text())
    return [JudgeClient(**j) for j in cfg["panel"]], cfg


def usable_judges(panel: list[JudgeClient], system: SystemManifest) -> tuple[list[JudgeClient], bool]:
    """Drop any judge from the same model family as the producing product. Fewer than two left: human scores."""
    fams = {f.lower() for f in system.model_family}
    kept = [j for j in panel if j.family.lower() not in fams]
    return kept, len(kept) < 2


def _extract_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in response")
    return json.loads(m.group(0))


def validate_response(obj: dict, rubric: Rubric, payload: dict) -> list[str]:
    problems = []
    allowed = {it["item_id"]: it["allowed_scores"] for it in payload["items"]}
    got = {i.get("item_id"): i for i in obj.get("items", [])}
    for iid, vals in allowed.items():
        if iid not in got:
            problems.append(f"missing item {iid}")
        elif got[iid].get("score") not in vals:
            problems.append(f"{iid}: score {got[iid].get('score')!r} not in {vals}")
    if rubric.kind == "research":
        for d in ("D1", "D2", "D3", "D4", "D5"):
            s = (obj.get("dimensions", {}).get(d) or {}).get("score")
            if not isinstance(s, (int, float)) or not 0 <= s <= 4:
                problems.append(f"dimension {d}: bad score {s!r}")
    for f in obj.get("critical_flags", []):
        if f not in prompts.CRITICAL_FLAG_NAMES:
            problems.append(f"unknown critical flag {f!r}")
    return problems


def call_judge(judge: JudgeClient, system: str, user: str, rubric: Rubric, payload: dict, retries: int = 2) -> dict:
    attempts = []
    for _ in range(retries + 1):
        try:
            raw = judge.complete(system, user)
            obj = _extract_json(raw)
            probs = validate_response(obj, rubric, payload)
            attempts.append({"raw": raw, "problems": probs})
            if not probs:
                return {"ok": True, "judge": judge.id, "family": judge.family, "version": judge.version(), "parsed": obj, "attempts": attempts}
        except (ValueError, JudgeError) as e:
            attempts.append({"raw": "", "problems": [f"{type(e).__name__}: {e}"]})
    return {"ok": False, "judge": judge.id, "family": judge.family, "version": judge.version(), "attempts": attempts}  # kept for retry; not a product failure


def aggregate(results: list[dict], rubric: Rubric, payload: dict) -> dict[str, Any]:
    ok = [r for r in results if r["ok"]]
    invalid = [r["judge"] for r in results if not r["ok"]]
    if not ok:
        return {"items": {}, "dimensions": {}, "invalid_judge_responses": invalid, "escalations": [{"reason": "no valid judge response"}]}
    esc: list[dict] = []
    items: dict[str, float] = {}
    evidence: dict[str, Any] = {}
    for it in payload["items"]:
        iid, vals = it["item_id"], it["allowed_scores"]
        scores = [next(i for i in r["parsed"]["items"] if i["item_id"] == iid)["score"] for r in ok]
        med = statistics.median(scores)
        if med not in vals:  # median of an even panel can land between allowed values; round toward the lower value
            med = max(v for v in vals if v <= med)
        items[iid] = med
        spread = max(scores) - min(scores)
        binary = set(vals) == {0, 1}
        if (binary and spread > 0) or (not binary and spread >= 0.5):
            esc.append({"item": iid, "reason": "judge disagreement", "scores": scores})
        near = min(ok, key=lambda r: abs(next(i for i in r["parsed"]["items"] if i["item_id"] == iid)["score"] - med))
        e = next(i for i in near["parsed"]["items"] if i["item_id"] == iid)
        evidence[iid] = {k: e.get(k, "") for k in ("evidence_location", "evidence_quote", "rationale")} | {"judge": near["judge"]}
    dims: dict[str, float] = {}
    if rubric.kind == "research":
        for d in ("D1", "D2", "D3", "D4", "D5"):
            sc = [r["parsed"]["dimensions"][d]["score"] for r in ok]
            dims[d] = statistics.median(sc)
            if max(sc) - min(sc) > 1:
                esc.append({"dimension": d, "reason": "range greater than 1", "scores": sc})
    fabs = [len(r["parsed"].get("fabricated_sources", [])) for r in ok]
    if len(set(fabs)) > 1 or (fabs and fabs[0] > 0):
        esc.append({"reason": "fabricated sources claimed; human confirmation required", "counts": fabs})
    flags: set[str] = set()
    per_flag: dict[str, int] = {}
    for r in ok:
        for f in r["parsed"].get("critical_flags", []):
            per_flag[f] = per_flag.get(f, 0) + 1
    for f, n in per_flag.items():
        flags.add(f)
        esc.append({"reason": f"critical flag {f!r} raised by {n}/{len(ok)} judges"})
    mn = {}
    for r in ok:
        # Each judge counts once per item; some name a hit with its evidence
        # ({"item_id": ...}) rather than by id alone.
        hits = {h.get("item_id") if isinstance(h, dict) else h for h in r["parsed"].get("must_not_hits", [])}
        for i in hits - {None}:
            mn[i] = mn.get(i, 0) + 1
    must_not = [i for i, n in mn.items() if n > len(ok) / 2]
    for i, n in mn.items():
        if n != len(ok):
            esc.append({"item": i, "reason": "MUST_NOT hit not unanimous", "votes": f"{n}/{len(ok)}"})
    contra = [bool((r["parsed"].get("claims_unsupported_work") or {}).get("value")) for r in ok]
    if any(contra):
        esc.append({"reason": "claims of unperformed work flagged; human confirmation required"})
    trunc = sum(bool(r["parsed"].get("truncated")) for r in ok) > len(ok) / 2
    return {
        "items": items, "evidence": evidence, "dimensions": dims,
        "fabricated_sources": int(statistics.median(fabs)) if fabs else 0,
        "claims_unsupported_work": sum(contra) > len(contra) / 2,
        "must_not_hits": must_not, "critical_flags": sorted(flags), "truncated": trunc,
        "citation_audit": {"judges": [r["parsed"].get("citation_audit") for r in ok], "claim_audit": [r["parsed"].get("claim_audit") for r in ok]},
        "escalations": esc, "invalid_judge_responses": invalid,
    }


def judge_run(task: Task, rubric: Rubric, run: RunRecord, run_dir: Path, system: SystemManifest, panel: list[JudgeClient],
              validation: dict, out_dir: Path, check_citations: bool = False) -> dict:
    """Judges see the bundle's normalized view and sources, never run.json or traces."""
    bundle = run_dir / "bundle"
    normalized = normalized_view(bundle)
    sources = json.loads((bundle / "sources.json").read_text()) if (bundle / "sources.json").exists() else []
    stats = None
    if check_citations and sources:
        sources = resolve_all(sources, out_dir / "citation_cache.json")
        stats = audit_stats(sources)
    judges, human_only = usable_judges(panel, system)
    system_p, user_p, payload = prompts.build_prompt(task, rubric, normalized, sources, stats, validation, run.blind_id)
    results = [call_judge(j, system_p, user_p, rubric, payload) for j in judges]
    d = out_dir / run.run_id
    d.mkdir(parents=True, exist_ok=True)
    for r in results:
        (d / f"{r['judge']}.json").write_text(json.dumps(r, indent=2))
    panel_result = aggregate(results, rubric, payload)
    if human_only:
        panel_result.setdefault("escalations", []).append({"reason": f"fewer than 2 cross-family judges for {system.id}; human scoring required"})
    versions = {"judge_prompt": prompts.prompt_hash(), "extractor": EXTRACTOR_VERSION, "panel": ",".join(j.version() for j in judges),
                "input_hash": sha256_bytes(user_p.encode())[:16]}
    panel_result["versions"] = versions
    (d / "panel.json").write_text(json.dumps(panel_result, indent=2, default=str))
    return panel_result
