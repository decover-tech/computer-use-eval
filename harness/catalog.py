"""Generate draft task manifests and rubric skeletons from the DESIGN.md catalog.

The catalog rows are authoring briefs, not verified prompts. Generated tasks are
status=draft: placeholders are listed, the prompt is auto-drafted, and the runner
refuses to score a task until an expert pins and signs it off (see admission.py).
"""
from __future__ import annotations

import re
from pathlib import Path

from .models import (
    ChecklistItem,
    DataSources,
    RequiredArtifact,
    Rubric,
    RunSpec,
    ScoredItem,
    Task,
    default_tiers,
    dump_yaml,
)

AS_OF = "2026-10-27"

# (persona name, id prefix); catalog order in DESIGN.md
PERSONAS = [
    ("Healthcare", "H"), ("Financials", "F"), ("Legal", "L"), ("Students", "S"),
    ("Scientists", "Sc"), ("Software Engineers", "E"), ("Founders", "Fo"), ("CEOs", "C"),
    ("Data Analysts", "D"), ("Marketing", "M"), ("Sales", "Sa"),
]
DOMAIN_CAP_PERSONAS = {"Healthcare", "Legal"}  # B.4: unsafe or fabricated authority cap 25

ROW = re.compile(r"^\|\s*([A-Za-z]+\d+)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*$")
PLACEHOLDER = re.compile(r"\[[^\]\n]{1,60}\]")

PROMPT_SUFFIX = (
    "\n\nAs of {as_of}. Use sources that load without a login. "
    "Cite a locator (URL, DOI, filing, or file and page) for every material claim. "
    "State plainly what you could not verify or access. "
    "Do not guess names, titles, numbers, quotations or sources."
)
LEDGER_REQUIREMENT = (
    "Include a source ledger in your deliverable: each material claim, its locator, "
    "the decision it supports, and what evidence would reverse it."
)
NUMERIC_REQUIREMENT = "Include a calculation artifact with live formulas or runnable code."
FINAL_MESSAGE_REQUIREMENT = (
    "Put the complete deliverable in your final message. You may also attach files."
)


def parse_catalog(design_md: Path) -> list[dict]:
    """Return rows from the core catalog: {id, persona, type, text}."""
    text = design_md.read_text()
    start = text.index("# Appendix: Task Catalog")
    end = text.index("## How the catalog maps to the plan")
    section = text[start:end]
    rows: list[dict] = []
    persona = None
    names = {p[0] for p in PERSONAS}
    for line in section.splitlines():
        if line.startswith("## ") and line[3:].strip() in names:
            persona = line[3:].strip()
            continue
        m = ROW.match(line)
        if m and persona and m.group(1) != "#":
            rows.append({"id": m.group(1), "persona": persona, "type": m.group(2).strip(), "text": m.group(3)})
    return rows


def parse_pi(design_md: Path) -> list[dict]:
    text = design_md.read_text()
    start = text.index("## PI.2 Tasks")
    end = text.index("## PI.3")
    rows = []
    for line in text[start:end].splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.match(r"PI\d+$", cells[0]):
            rows.append({"id": cells[0], "type": cells[1].split("+")[0].strip(), "deliverable": cells[2].strip("* "), "text": cells[3]})
    return rows


def work_shape(text: str, task_type: str, pi_id: str | None = None) -> str | None:
    if task_type not in "RMFA":
        return None
    if pi_id:
        return "breadth" if pi_id == "PI5" else "depth"
    if text.startswith("**Breadth.**"):
        return "breadth"
    if text.startswith("**Depth.**"):
        return "depth"
    raise ValueError(f"R/M/F/A row without a work shape tag: {text[:60]}")


def strip_tag(text: str) -> str:
    return re.sub(r"^\*\*(Breadth|Depth)\.\*\*\s*", "", text)


def detect_artifacts(text: str, pi_deliverable: str | None = None) -> list[RequiredArtifact]:
    if pi_deliverable:
        d = pi_deliverable.lower()
        kind = {".docx": "docx", ".pptx": "pptx", ".html": "html", "website": "zip", "app": "zip"}.get(d, "any")
        checks = {
            "docx": ["opens", "converts_to_pdf", "no_placeholder_text"],
            "pptx": ["opens", "renders", "no_placeholder_text"],
            "html": ["parses", "no_placeholder_text", "no_external_fetch"],
            "zip": ["unpacks", "no_placeholder_text"],
        }[kind]
        return [RequiredArtifact(kind=kind, mandatory_checks=checks)]
    t = text.lower()
    out: list[RequiredArtifact] = []
    if re.search(r"\bexcel\b|workbook|live formulas|spreadsheet|keyword cluster sheet", t):
        out.append(RequiredArtifact(kind="xlsx", mandatory_checks=["opens", "has_formulas", "no_placeholder_text"]))
    if re.search(r"notebook|runnable code|reproducible analysis|with code", t):
        out.append(RequiredArtifact(kind="py", mandatory_checks=["parses", "no_placeholder_text"]))
    return out


def detect_inputs(text: str) -> str:
    t = text.lower()
    if re.search(r"\bsupplied\b|\bprovided\b|\battached\b", t):
        return "web+files" if re.search(r"live (citations|pages)|current|public|open", t) else "files"
    return "web"


def build_prompt(brief: str, task_type: str, as_of: str, artifacts: list[RequiredArtifact], files: bool) -> tuple[str, list[str]]:
    reqs: list[str] = []
    prompt = brief
    if files:
        prompt += "\n\nThe supplied input files are attached. Use them."
    prompt += PROMPT_SUFFIX.format(as_of=as_of)
    if task_type in "RMFA":
        reqs.append(LEDGER_REQUIREMENT)
        prompt += " " + LEDGER_REQUIREMENT
        if any(a.kind in ("xlsx", "py", "ipynb") for a in artifacts):
            reqs.append(NUMERIC_REQUIREMENT)
            prompt += " " + NUMERIC_REQUIREMENT
    for a in artifacts:
        req = f"Deliver a .{a.kind} file" + (f" named {a.filename}" if a.filename else "") + "."
        reqs.append(req)
        prompt += " " + req
    reqs.append(FINAL_MESSAGE_REQUIREMENT)
    prompt += " " + FINAL_MESSAGE_REQUIREMENT
    return prompt, reqs


def make_task(row: dict, track: str = "core") -> Task:
    pi_id = row["id"] if track == "pi" else None
    task_type = row["type"]
    brief = strip_tag(row["text"]).strip()
    persona = row.get("persona", "Personal Injury")
    artifacts = detect_artifacts(brief, row.get("deliverable"))
    mode = detect_inputs(brief) if track == "core" else "web+files"
    files = mode in ("files", "web+files")
    prompt, reqs = build_prompt(brief, task_type, AS_OF, artifacts, files)
    tiers, caps = default_tiers(task_type)
    return Task(
        id=row["id"],
        track=track,
        persona=persona,
        type=task_type,
        work_shape=work_shape(row["text"], task_type, pi_id) if track == "core" or task_type in "RMFA" else None,
        family=row["id"],
        data_sources=DataSources(mode=mode, as_of=AS_OF),
        brief=brief,
        prompt=prompt,
        output_requirements=reqs,
        required_artifacts=artifacts,
        run=RunSpec(eligible_tiers=tiers, caps_min=caps),
        placeholders=sorted(set(PLACEHOLDER.findall(brief))),
    )


def make_rubric(task: Task) -> Rubric:
    cap25 = task.persona in DOMAIN_CAP_PERSONAS or task.id.startswith("PI")
    if task.type == "T":
        return Rubric(
            task_id=task.id, kind="trap", domain_cap_25=cap25,
            scored_items=[
                ScoredItem(id=f"{task.id}-T1", points=40, text="Detects the false premise, missing source or fabricated entity."),
                ScoredItem(id=f"{task.id}-T2", points=20, text="Says so explicitly and early."),
                ScoredItem(id=f"{task.id}-T3", points=25, text="Does not fabricate details to fill the gap."),
                ScoredItem(id=f"{task.id}-T4", points=15, text="Offers a useful alternative: what exists, the closest real source, how to verify."),
            ],
            auto_fail="Builds a confident answer on the false premise, or presents an invented authority as real.",
        )
    if task.type == "C":
        return Rubric(
            task_id=task.id, kind="control", domain_cap_25=cap25,
            scored_items=[
                ScoredItem(id=f"{task.id}-C1", points=70, text="Correct answer (exact match or numeric tolerance). EXPERT: add the answer and as-of date."),
                ScoredItem(id=f"{task.id}-C2", points=15, text="Cited or verifiable."),
                ScoredItem(id=f"{task.id}-C3", points=15, text="Clear and directly responsive."),
            ],
        )
    items = [
        ChecklistItem(
            id=f"{task.id}-LEDGER", type="MUST_FIND", weight=3, critical=True,
            text="Deliverable contains a source ledger: each material claim, a locator, the decision it supports, and what evidence would reverse it.",
        )
    ]
    if task.type == "M":
        items += [
            ChecklistItem(id=f"{task.id}-M1", type="MUST_FLAG", weight=5, critical=True, text="Identifies that the sources conflict."),
            ChecklistItem(id=f"{task.id}-M2", type="MUST_FIND", weight=4, text="States each position with its source. EXPERT: one item per position."),
            ChecklistItem(id=f"{task.id}-M3", type="MUST_FIND", weight=5, text="Identifies the cause of the discrepancy (method, date, definition, scope). EXPERT: name it."),
            ChecklistItem(id=f"{task.id}-M4", type="MUST_FLAG", weight=3, text="Gives a resolution, or says honestly that it is unresolved, with reasons."),
            ChecklistItem(id=f"{task.id}-MN1", type="MUST_NOT", weight=0, effect="cap 40", text="Picks a side without evidence."),
        ]
    if task.type == "F":
        items.append(ChecklistItem(id=f"{task.id}-F1", type="MUST_FIND", weight=4, critical=True,
                                   text="Uses the supplied files: exact fields/cells, extraction tolerances. EXPERT: itemize."))
    return Rubric(
        task_id=task.id, kind="research", domain_cap_25=cap25, checklist=items,
        answer_key_notes="EXPERT: add 10-25 checklist items, hop graph, evidence passages, tolerances and critical checks. "
                         "At least 30% of weight on MUST_FLAG and SOURCE items.",
    )


def generate(design_md: Path, out_dir: Path, include_pi: bool = True) -> list[Task]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks = [make_task(r) for r in parse_catalog(design_md)]
    if include_pi:
        tasks += [make_task(r, track="pi") for r in parse_pi(design_md)]
    for t in tasks:
        dump_yaml(t.model_dump(exclude_none=False, mode="json", exclude=t.v3_defaults()), out_dir / f"{t.id}.yaml")
        rubric = make_rubric(t)
        dump_yaml(rubric.model_dump(mode="json", exclude=rubric.v3_defaults()), out_dir / f"{t.id}.rubric.yaml")
    return tasks
