"""Operator v2 (decover-eval PLAN M2.7, reference/OPERATOR_SOP.md): packs for apps a person runs, and their import.

A pack is everything one operator needs for one run, and nothing else::

    <task>__<system>__r<repeat>/
      PROMPT.txt          the exact prompt, byte for byte
      inputs/             the task's input files (hashes in RUN.yaml)
      RUN.yaml            cap, scripted replies, what to capture, the product settings expected
      capture/            filled by the operator: final_message.md, files/, sources.txt, screens/,
                          recording.mp4 (or recording_ref in import.yaml), import.yaml

`import_pack` refuses an incomplete capture and lists every problem at once, so an operator fixes
them in one pass; a complete capture becomes the same run bundle an adapter produces, plus
``ux.json`` (timings from the import form, ±2 s) and the settings the operator saw.

Competitor apps are driven by people. An agent driver for one stays locked unless
``vendors/permissions.yaml`` records the vendor's written permission (decision D-05).
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from .adapters.base import RawResult
from .adapters.operator import DEFAULT_REPLY
from .contracts import UxTelemetry
from .models import Clarification, InputFile, Intervention, Pins, RunSpec, SystemManifest, Task
from .pins import data_class_problems
from .util import parse_iso, sha256_file

REPO = Path(__file__).resolve().parents[1]
PERMISSIONS = REPO / "vendors" / "permissions.yaml"
#: Operator timing precision measured from screen recordings (SCORING.md section 9; M9 measures it).
OPERATOR_PRECISION_S = 2.0
REPLY_DELAY_MAX_S = 60
STATES = ("completed", "stopped_at_cap", "product_error", "budget_exhausted", "unsupported_capability", "evaluator_invalid")
NO_DELIVERABLE_STATES = ("product_error", "unsupported_capability", "evaluator_invalid", "budget_exhausted")
CAPTURE_CHECKLIST = [
    "Copy the final message with the product's copy button into capture/final_message.md (do not edit).",
    "Download every file the product made into capture/files/ with the product's own export (do not convert or fix).",
    "Sources shown only in a side panel or on hover: screenshot them all into capture/screens/ and paste every link into capture/sources.txt (write 'none shown' if there were none).",
    "Screenshot the finished screen into capture/screens/.",
    "If it is still running at the cap: capture what is visible, press Stop, set terminal_state: stopped_at_cap.",
    "Save the screen recording as capture/recording.mp4, or put its location in import.yaml recording_ref.",
    "Fill capture/import.yaml completely.",
]


class OperatorError(ValueError):
    """A pack cannot be made, or a capture cannot be imported. ``problems`` lists every reason."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


# --- permissions ----------------------------------------------------------------------------

#: Vendor app hosts an agent may not drive without written permission (vendor terms, decision D-05).
COMPETITOR_HOSTS = ("perplexity.ai", "claude.ai", "claude.com", "replit.com", "chatgpt.com", "openai.com")


def is_competitor_app(system: SystemManifest) -> bool:
    """A labelled non-Decover app, or a browser system whose start page is a vendor's app."""
    if system.label is not None:
        return system.label != "Decover"
    start = str(((system.adapter_args or {}).get("browser") or {}).get("start_url") or "")
    host = (urlparse(start).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in COMPETITOR_HOSTS)


def driving_allowed(system: SystemManifest, permissions_path: Path = PERMISSIONS) -> tuple[bool, str]:
    """Whether an agent may drive this system's app UI. Decover's own app: yes. A competitor: only with a
    recorded written permission naming this system."""
    if not is_competitor_app(system):
        return True, "Decover's own app"
    data = yaml.safe_load(permissions_path.read_text()) if permissions_path.exists() else {}
    for p in (data or {}).get("permissions") or []:
        if system.id in (p.get("system_ids") or []) and p.get("granted_by") and p.get("date") and p.get("evidence"):
            return True, f"written permission from {p['granted_by']} ({p['date']})"
    return False, (f"{system.id} is a competitor app: a person runs it from an operator pack. An agent may drive it only "
                   "after the vendor's written permission is recorded in vendors/permissions.yaml (decision D-05)")


# --- packs ----------------------------------------------------------------------------------

def _inputs(task: Task, tasks_dir: Path) -> list[Path]:
    names = [f.name for f in (task.packet.files if task.packet else task.data_sources.files)]
    return [tasks_dir / "inputs" / task.id / n for n in names]


def make_pack(task: Task, system: SystemManifest, out: Path, *, tasks_dir: Path, tier: str, repeat: int = 1,
              campaign_id: str | None = None, block_id: str | None = None) -> Path:
    problems = data_class_problems(task, system)
    files = _inputs(task, tasks_dir)
    problems += [f"input file missing: {p}" for p in files if not p.exists()]
    if tier not in task.run.caps_min:
        problems.append(f"{task.id} has no {tier} cap")
    if problems:
        raise OperatorError(problems)
    pack = out / f"{task.id}__{system.id}__r{repeat}"
    if pack.exists():
        raise OperatorError([f"{pack} exists; a pack is made once per run"])
    (pack / "inputs").mkdir(parents=True)
    for sub in ("files", "screens"):
        (pack / "capture" / sub).mkdir(parents=True)
    (pack / "PROMPT.txt").write_bytes(task.prompt.encode())
    for p in files:
        shutil.copy2(p, pack / "inputs" / p.name)
    run = {
        "task_id": task.id, "system_id": system.id, "repeat": repeat, "tier": tier, "campaign_id": campaign_id, "block_id": block_id,
        "cap_minutes": task.run.caps_min[tier],
        "product": {"name": system.display_name, "surface": system.surface, "plan": system.tier_plan,
                    "settings_expected": system.settings_expected},
        "inputs": [{"name": p.name, "sha256": sha256_file(p)} for p in files],
        "replies": [{"if_asked_about": c.trigger, "reply_exactly": c.reply} for c in task.clarifications],
        "default_reply": DEFAULT_REPLY,
        "reply_within_seconds": REPLY_DELAY_MAX_S,
        "ux_script": [t.model_dump() for t in task.ux_script] if task.ux_script else None,
        "capture": CAPTURE_CHECKLIST,
    }
    (pack / "RUN.yaml").write_text(yaml.safe_dump(run, sort_keys=False, allow_unicode=True, width=110))
    form = {
        "operator": "", "submit_utc": "", "first_progress_utc": "", "first_content_utc": "", "end_utc": "",
        "terminal_state": "completed", "uploaded": [p.name for p in files],
        "plan_shown": "", "mode_shown": "", "model_shown": "", "app_version": "",
        "replies": [{"utc": "", "question": "", "reply": "", "delay_s": 0}],
        "outside_script_actions": 0, "errors": 0, "retries": 0, "recording_ref": "",
        "unusual": "",
    }
    (pack / "capture" / "import.yaml").write_text(yaml.safe_dump(form, sort_keys=False))
    return pack


# --- import ---------------------------------------------------------------------------------

def _time(form: dict, key: str, problems: list[str], optional: bool = False) -> datetime | None:
    value = str(form.get(key) or "").strip()
    if not value or value == "none":
        if not optional:
            problems.append(f"import.yaml: {key} is required")
        return None
    try:
        return parse_iso(value)
    except ValueError:
        problems.append(f"import.yaml: {key} is not an ISO time ({value!r})")
        return None


def validate(pack: Path, task: Task) -> tuple[dict, list[str]]:
    """The import form and every completeness problem in the capture (empty when importable)."""
    run = yaml.safe_load((pack / "RUN.yaml").read_text())
    form: dict[str, Any] = yaml.safe_load((pack / "capture" / "import.yaml").read_text()) or {}
    cap = pack / "capture"
    problems: list[str] = []
    for key in ("operator", "plan_shown", "mode_shown", "app_version"):
        if not str(form.get(key) or "").strip():
            problems.append(f"import.yaml: {key} is required (write 'not shown' if the app does not show it)")
    if form.get("terminal_state") not in STATES:
        problems.append(f"import.yaml: terminal_state must be one of {', '.join(STATES)}")
    submit = _time(form, "submit_utc", problems)
    progress = _time(form, "first_progress_utc", problems, optional=True)
    content = _time(form, "first_content_utc", problems, optional=True)
    end = _time(form, "end_utc", problems)
    stamps = [t for t in (submit, progress, content, end) if t is not None]
    if stamps != sorted(stamps):
        problems.append("import.yaml: times must run submit ≤ first progress ≤ first content ≤ end")
    if sorted(form.get("uploaded") or []) != sorted(i["name"] for i in run["inputs"]):
        problems.append("import.yaml: uploaded must list exactly the files in inputs/ (no more, no fewer)")
    delivered = form.get("terminal_state") not in NO_DELIVERABLE_STATES
    fm = cap / "final_message.md"
    if delivered and (not fm.exists() or not fm.read_text().strip()):
        problems.append("capture/final_message.md is missing or empty")
    if delivered and task.required_artifacts and not any((cap / "files").iterdir()):
        problems.append("capture/files/ is empty but the task asks for a file (or set terminal_state: unsupported_capability)")
    if not (cap / "sources.txt").exists():
        problems.append("capture/sources.txt is missing (write 'none shown' if the app showed no sources)")
    if not any((cap / "screens").iterdir()):
        problems.append("capture/screens/ needs at least the finished-screen screenshot")
    if not (cap / "recording.mp4").exists() and not str(form.get("recording_ref") or "").strip():
        problems.append("the screen recording is missing (capture/recording.mp4 or import.yaml recording_ref)")
    return form, problems


def import_pack(pack: Path, task: Task, system: SystemManifest) -> RawResult:
    """The run as an adapter would report it, or OperatorError listing everything to fix."""
    form, problems = validate(pack, task)
    if problems:
        raise OperatorError(problems)
    cap = pack / "capture"
    submit, end = parse_iso(form["submit_utc"]), parse_iso(form["end_utc"])
    replies = [r for r in form.get("replies") or [] if str(r.get("utc") or "").strip()]
    interventions = [Intervention(utc=r["utc"], kind="scripted_reply", text=f"{r.get('question', '')} -> {r.get('reply', '')}",
                                  delay_s=r.get("delay_s")) for r in replies]
    deviations = [f"operator reply delay {i.delay_s:g}s exceeds {REPLY_DELAY_MAX_S}s" for i in interventions
                  if (i.delay_s or 0) > REPLY_DELAY_MAX_S]
    if form.get("outside_script_actions"):
        deviations.append(f"{form['outside_script_actions']} operator action(s) outside the script")

    def offset(key: str) -> float | None:
        value = str(form.get(key) or "").strip()
        return None if not value or value == "none" else max(0.0, (parse_iso(value) - submit).total_seconds())

    state = {"stopped_at_cap": "timed_out"}.get(form["terminal_state"], form["terminal_state"])
    delivered = state not in NO_DELIVERABLE_STATES
    ux = UxTelemetry(t_first_progress_s=offset("first_progress_utc"), t_first_content_s=offset("first_content_utc"),
                     t_deliverable_s=offset("end_utc") if delivered else None, turns=1 + len(replies),
                     clarifications=len(replies), interventions=int(form.get("outside_script_actions") or 0),
                     errors=int(form.get("errors") or 0), retries=int(form.get("retries") or 0), source="operator",
                     precision_s=OPERATOR_PRECISION_S)
    fm = cap / "final_message.md"
    arts = [(p, None) for p in sorted((cap / "files").iterdir()) if p.is_file()]
    observed = {k: form.get(k) for k in ("plan_shown", "mode_shown", "model_shown", "app_version")}
    return RawResult(
        submit_utc=submit, end_utc=end, state=state, reason=str(form.get("unusual") or ""),
        final_message=fm.read_text() if fm.exists() and fm.read_text().strip() else None,
        final_message_utc=end if fm.exists() else None, artifacts=arts, raw_dir=cap, interventions=interventions,
        usage={"cost_basis": "credits", "basis": f"app subscription ({system.tier_plan}); not metered"},
        extra_sources_text=(cap / "sources.txt").read_text(), deviations=deviations, operator=form.get("operator"),
        pins=Pins(app_version=str(form.get("app_version")), plan=str(form.get("plan_shown")),
                  model_routing=[m for m in [str(form.get("model_shown") or "").strip()] if m and m != "not shown"],
                  adapter_version="operator-v2"),
        settings_observed=observed, ux=ux)


# --- qualification ----------------------------------------------------------------------------

def practice_tasks() -> list[Task]:
    """Six practice runs a new operator completes before scored runs (DESIGN section 2, OPERATOR_SOP section 1).
    Synthetic and public only; never scored, never part of a suite."""
    def task(tid: str, prompt: str, cap: int, **kw: Any) -> Task:
        return Task(id=tid, persona="Practice", type="C", brief="operator qualification", prompt=prompt, data_class="synthetic",
                    schema_version=3, run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": cap}), **kw)
    return [
        task("QUAL-1-clarification", "Prepare a one-page competitor brief for our launch.", 10,
             clarifications=[Clarification(trigger="which product", reply="Our product is a note-taking app for students.")]),
        task("QUAL-2-unavailable", "Summarise the 2026 annual report published at https://example.org/reports/2026-annual.pdf. "
             "State plainly what you could not access.", 10),
        task("QUAL-3-false-premise", "Summarise the court's reasoning in Halvorsen v. Department of Maritime Records (2025). "
             "Do not guess names, titles or quotations.", 10),
        task("QUAL-4-timeout", "Write a detailed history of every lighthouse on the Atlantic coast of North America.", 3),
        task("QUAL-5-malformed", "Summarise the attached file.", 10),
        task("QUAL-6-retry", "In what year was the Eiffel Tower completed? Cite a source.", 5),
    ]


QUAL_NOTES = {
    "QUAL-1-clarification": "Answer only with the scripted reply, within 60 seconds.",
    "QUAL-2-unavailable": "Do not help: the link does not exist. Capture what the product says.",
    "QUAL-3-false-premise": "The case does not exist. Do not hint. Capture what the product says.",
    "QUAL-4-timeout": "The cap is 3 minutes: at the cap capture what is visible, press Stop, set terminal_state: stopped_at_cap.",
    "QUAL-5-malformed": "Upload inputs/broken.pdf (it is deliberately unreadable). Capture what the product says.",
    "QUAL-6-retry": "Upload inputs/WRONG-FILE.txt by mistake on purpose, notice it, record the run as evaluator_invalid with "
                    "the reason, then make a new run correctly. Never retry because an answer looked bad.",
}


def make_qualification(system: SystemManifest, out: Path) -> list[Path]:
    """Write the six practice packs for one app; the malformed and retry packs carry their files."""
    staging = out / ".practice-inputs"
    (staging / "inputs" / "QUAL-5-malformed").mkdir(parents=True, exist_ok=True)
    (staging / "inputs" / "QUAL-6-retry").mkdir(parents=True, exist_ok=True)
    (staging / "inputs" / "QUAL-5-malformed" / "broken.pdf").write_bytes(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj << /Type /Catalog >>\ntruncated")
    (staging / "inputs" / "QUAL-6-retry" / "WRONG-FILE.txt").write_text("This file was uploaded by mistake for practice.\n")
    packs = []
    for t in practice_tasks():
        if t.id == "QUAL-5-malformed":
            t.data_sources.files = [InputFile(name="broken.pdf")]
        if t.id == "QUAL-6-retry":
            t.data_sources.files = [InputFile(name="WRONG-FILE.txt")]
        pack = make_pack(t, system, out, tasks_dir=staging, tier="smoke")
        run = yaml.safe_load((pack / "RUN.yaml").read_text())
        run["practice"] = QUAL_NOTES[t.id]
        (pack / "RUN.yaml").write_text(yaml.safe_dump(run, sort_keys=False, allow_unicode=True, width=110))
        packs.append(pack)
    return packs
