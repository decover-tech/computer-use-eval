"""Operator mode for products without a supported automation route (DESIGN.md section 4).

A trained operator uploads inputs, submits the exact prompt, executes prescribed replies,
and downloads outputs, following the generated sheet. They record what happened in
capture.yaml, and `cueval import` converts it into the same run bundle an adapter produces.
Operators may not suggest sources, repair artifacts, or ask a system to improve its answer.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

import yaml

from ..models import Intervention, SystemManifest, Task
from ..util import parse_iso, sha256_file
from .base import RawResult

DEFAULT_REPLY = "Use the assumptions stated in the task; otherwise state reasonable assumptions and proceed."
STATES = {"completed", "ran_to_cap", "product_error", "budget_exhausted", "unsupported_capability", "evaluator_invalid"}


def operator_sheet(task: Task, system: SystemManifest, tier: str, repeat: int, tasks_dir: Path) -> tuple[str, str]:
    cap = task.run.caps_min[tier]
    files = []
    for f in task.data_sources.files:
        p = tasks_dir / "inputs" / task.id / f.name
        files.append(f"- `{f.name}`  sha256 `{sha256_file(p) if p.exists() else 'MISSING'}`")
    clar = [f"- If the product asks about: {c.trigger}\n  Reply exactly: {c.reply}" for c in task.clarifications]
    sheet = f"""# Operator sheet: {task.id} on {system.display_name} (tier {tier}, repeat {repeat})

Cap: **{cap} minutes**, same for every product. The clock starts when you submit the prompt, including any queue time.

## 1. Preflight (before the clock)
- [ ] Surface is exactly: {system.surface}. Tier/plan: {system.tier_plan}. Version noted: ______
- [ ] New empty session. Personal memory off. No private connectors enabled.
- [ ] Credits/quota sufficient (declared ceiling per run: {system.budget_usd_per_run or 'not set'}).
- [ ] Upload the input bundle now and note setup seconds: ______
{chr(10).join(files) if files else '- (no input files for this task)'}

## 2. Submit the exact prompt (copy byte-for-byte)
Record `submit_utc` the moment you submit.

```text
{task.prompt}
```

## 3. During the run
- Do not suggest sources, hint, repair, or ask for improvements.
- Do not tell the product what the eval is for.
- If the product asks a question:
  - Optional preference: reply once, exactly: "{DEFAULT_REPLY}"
{chr(10).join(textwrap.indent(c, '  ') for c in clar) if clar else '  - (no essential-fact replies scripted for this task)'}
  - Log every reply in capture.yaml (`utc`, `kind`, `text`, `delay_s`). A reply delay over 60 s is an evaluator deviation.

## 4. At the cap ({cap} min after submit)
- [ ] Request cancellation. Record `cancel_requested_utc`. If it cannot stop, keep watching and record when it finishes (cost/time continue separately).
- [ ] Copy the final message **verbatim** into `final_message.md`. Record `final_message_utc`.
- [ ] Download every artifact. Record `available_utc` for each from the product (not from your download time) if shown.
- [ ] If sources appear only in the UI (hover cards, side panel), capture them now with the scripted procedure: expand each, paste into `sources_panel.txt`. A source the product never surfaced is not credited.
- [ ] Do not convert, repair or reformat files.

## 5. Record
Fill `capture.yaml` (template alongside). Terminal state values: completed, ran_to_cap, product_error, budget_exhausted, unsupported_capability, evaluator_invalid (only with independent evidence of an evaluator failure).
"""
    template = {
        "task_id": task.id, "system_id": system.id, "tier": tier, "repeat": repeat, "operator": "",
        "product_version_observed": "", "setup_seconds": 0,
        "submit_utc": "", "end_utc": "", "cancel_requested_utc": "",
        "final_message_file": "final_message.md", "final_message_utc": "",
        "artifacts": [{"file": "", "available_utc": ""}],
        "sources_panel_file": "sources_panel.txt",
        "interventions": [{"utc": "", "kind": "clarification_reply", "text": "", "delay_s": 0}],
        "terminal_state": "completed",
        "usage": {"cost_usd": None, "basis": system.tier_plan},
        "notes": "",
    }
    return sheet, yaml.safe_dump(template, sort_keys=False)


def load_capture(capture_dir: Path) -> tuple[dict, RawResult]:
    cap = yaml.safe_load((capture_dir / "capture.yaml").read_text())
    for k in ("task_id", "system_id", "tier", "submit_utc", "end_utc", "terminal_state"):
        if not cap.get(k):
            raise ValueError(f"capture.yaml missing required field: {k}")
    if cap["terminal_state"] not in STATES:
        raise ValueError(f"terminal_state must be one of {sorted(STATES)}")
    fm_file = capture_dir / cap.get("final_message_file", "final_message.md")
    fm = fm_file.read_text() if fm_file.exists() else None
    arts = []
    for a in cap.get("artifacts") or []:
        if not a.get("file"):
            continue
        p = capture_dir / "artifacts" / a["file"]
        if not p.exists():
            p = capture_dir / a["file"]
        if not p.exists():
            raise FileNotFoundError(f"artifact listed but not captured: {a['file']}")
        arts.append((p, parse_iso(a["available_utc"]) if a.get("available_utc") else None))
    panel_file = capture_dir / cap.get("sources_panel_file", "sources_panel.txt")
    inter = [Intervention(utc=i["utc"], kind=i.get("kind", ""), text=i.get("text", ""), delay_s=i.get("delay_s"))
             for i in (cap.get("interventions") or []) if i.get("utc")]
    deviations = [f"operator reply delay {i.delay_s}s exceeds 60s" for i in inter if (i.delay_s or 0) > 60]
    state = "timed_out" if cap["terminal_state"] == "ran_to_cap" else cap["terminal_state"]
    usage = dict(cap.get("usage") or {})
    raw = RawResult(
        submit_utc=parse_iso(cap["submit_utc"]), end_utc=parse_iso(cap["end_utc"]), state=state, reason=cap.get("notes", "") or "",
        final_message=fm, final_message_utc=parse_iso(cap["final_message_utc"]) if cap.get("final_message_utc") else None,
        artifacts=arts, raw_dir=capture_dir, interventions=inter, usage=usage,
        extra_sources_text=panel_file.read_text() if panel_file.exists() else None,
        setup_seconds=float(cap.get("setup_seconds") or 0), deviations=deviations, operator=cap.get("operator") or None,
    )
    return cap, raw
