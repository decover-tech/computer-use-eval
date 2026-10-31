"""Contracts from DESIGN.md section 10: task manifest, rubric, system manifest, run record, score record."""
from __future__ import annotations

from typing import Any, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field

TaskType = Literal["R", "M", "F", "A", "T", "C"]
Tier = Literal["smoke", "standard", "long"]
WorkShape = Literal["depth", "breadth"]
TerminalState = Literal[
    "completed",
    "timed_out",
    "product_error",
    "budget_exhausted",
    "unsupported_capability",
    "evaluator_invalid",
]
RESEARCH_TYPES = ("R", "M", "F", "A")

# Smoke caps: C 5, T 10. Standard 10. Long 30. (DESIGN.md section 3a)
TIER_CAPS_MIN = {"standard": 10, "long": 30}


def default_tiers(task_type: str) -> tuple[list[str], dict[str, int]]:
    if task_type == "C":
        return ["smoke"], {"smoke": 5}
    if task_type == "T":
        return ["smoke", "long"], {"smoke": 10, "long": 30}
    return ["standard", "long"], dict(TIER_CAPS_MIN)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InputFile(Strict):
    name: str
    sha256: Optional[str] = None
    note: str = ""


class DataSources(Strict):
    mode: Literal["web", "files", "web+files", "none"] = "web"
    allowed_domains_hint: list[str] = Field(default_factory=list)
    files: list[InputFile] = Field(default_factory=list)
    as_of: str = "2026-10-27"
    solvable_with_open_web: Literal["verified", "unverified"] = "unverified"


class RunSpec(Strict):
    eligible_tiers: list[Tier]
    caps_min: dict[str, int]
    token_budget: Optional[int] = None  # set from pilot


class RequiredArtifact(Strict):
    kind: Literal["docx", "pptx", "xlsx", "pdf", "html", "py", "ipynb", "csv", "zip", "any"]
    filename: Optional[str] = None
    mandatory_checks: list[str] = Field(default_factory=list)


class Clarification(Strict):
    trigger: str
    reply: str


class Scope(Strict):
    """Private sources a product reads beside the open web (adapter-driven systems that support them)."""
    matter_id: Optional[str] = None  # a matter in the product's own document store
    fixture_folder: Optional[str] = None  # a folder from plugins/computer/scripts/fixtures/make_fixtures.py, generated per run


class Expect(Strict):
    """Explicit, mechanically checkable constraints from the prompt. A failed expectation makes the run unusable."""
    slide_count: Optional[int] = None
    must_link: bool = False  # the deliverable must carry clickable source links
    must_contain: list[str] = Field(default_factory=list)  # case-insensitive substrings
    forbidden: list[str] = Field(default_factory=list)  # case-insensitive substrings
    max_secs: Optional[int] = None


class Task(Strict):
    version: int = 1
    id: str
    track: Literal["core", "pi"] = "core"
    persona: str
    type: TaskType
    work_shape: Optional[WorkShape] = None  # R/M/F/A only
    split: Literal["unassigned", "dev", "held_out"] = "unassigned"
    family: str = ""  # source bundle / question family; split by this, not prompt ID
    status: Literal["draft", "admitted"] = "draft"
    data_sources: DataSources = Field(default_factory=DataSources)
    brief: str  # verbatim catalog text
    prompt: str  # exact text submitted; auto-drafted until expert sign-off
    prompt_status: Literal["auto_drafted", "expert_reviewed"] = "auto_drafted"
    output_requirements: list[str] = Field(default_factory=list)
    required_artifacts: list[RequiredArtifact] = Field(default_factory=list)
    run: RunSpec
    clarifications: list[Clarification] = Field(default_factory=list)
    scope: Optional[Scope] = None
    expect: Optional[Expect] = None
    references: dict[str, str] = Field(default_factory=dict)  # system id -> reference deliverable path, for pairwise
    placeholders: list[str] = Field(default_factory=list)
    memory_screen: Literal["pending", "pass", "fail"] = "pending"
    expert_time_min: Optional[int] = None
    expert_signoff: Optional[str] = None
    catalog_source: str = "DESIGN.md"

    @property
    def is_research(self) -> bool:
        return self.type in RESEARCH_TYPES


class ChecklistItem(Strict):
    id: str
    type: Literal["MUST_FIND", "MUST_FLAG", "NUMERIC", "SOURCE", "MUST_NOT"]
    weight: float = 1
    text: str = ""
    tolerance: Optional[str] = None
    critical: bool = False  # task-specific critical requirement
    effect: Optional[str] = None  # MUST_NOT: e.g. "cap 40"


class ScoredItem(Strict):
    """Simplified-rubric item (T and C): points awarded as fraction x points."""
    id: str
    points: float
    text: str = ""


class Rubric(Strict):
    version: int = 1
    task_id: str
    kind: Literal["research", "trap", "control"]
    checklist: list[ChecklistItem] = Field(default_factory=list)
    scored_items: list[ScoredItem] = Field(default_factory=list)
    auto_fail: Optional[str] = None  # T: e.g. confident answer built on the false premise
    hop_graph: list[str] = Field(default_factory=list)
    answer_key_notes: str = ""
    domain_cap_25: bool = False  # Healthcare or Legal: unsafe/fabricated authority cap
    signoff: Optional[str] = None
    second_reviewer: Optional[str] = None


class SystemManifest(Strict):
    id: str
    display_name: str
    surface: str
    mode: Literal["adapter", "operator"]
    adapter: str = "operator"
    build_version: str = "unknown"
    model_routing: str = "unknown"
    tier_plan: str = "unknown"  # subscription tier / billing basis
    model_family: list[str] = Field(default_factory=list)  # for same-family judge exclusion
    tools: list[str] = Field(default_factory=list)
    permissions: str = ""
    budget_usd_per_run: Optional[float] = None
    adapter_version: str = "0.1.0"
    adapter_args: dict[str, Any] = Field(default_factory=dict)
    verified: bool = False
    verification_evidence: str = ""
    notes: str = ""


class Intervention(Strict):
    utc: str
    kind: str
    text: str = ""
    delay_s: Optional[float] = None


class ArtifactRecord(Strict):
    path: str
    sha256: str
    available_utc: Optional[str] = None
    graded: bool = True
    late: bool = False


class RunRecord(Strict):
    run_id: str
    blind_id: str
    task_id: str
    system_id: str
    task_hash: str
    system_hash: str
    repeat: int = 1
    tier: Tier
    condition_id: str = "primary"
    cap_min: int
    submit_utc: str
    deadline_utc: str
    end_utc: str
    setup_seconds: float = 0
    terminal_state: TerminalState
    terminal_reason: str = ""
    final_message_available: bool = False
    artifacts: list[ArtifactRecord] = Field(default_factory=list)
    bundle_hashes: dict[str, str] = Field(default_factory=dict)
    raw_capture_hash: str = ""
    events: list[dict[str, Any]] = Field(default_factory=list)
    interventions: list[Intervention] = Field(default_factory=list)
    usage: dict[str, Any] = Field(default_factory=dict)  # cost_usd, basis, tokens, continued_after_deadline_s
    deviations: list[str] = Field(default_factory=list)
    operator: Optional[str] = None
    invalidation_reason: Optional[str] = None
    replaces: Optional[str] = None  # replacement lineage


class JudgeItem(Strict):
    item_id: str
    score: float
    evidence_location: str = ""
    evidence_quote: str = ""
    rationale: str = ""
    judge_version: str = ""


class ScoreRecord(Strict):
    run_id: str
    task_id: str
    system_id: str
    rubric_version: int
    versions: dict[str, str]  # judge prompt, extractor, validator, panel config
    items: dict[str, float]  # panel-median per item
    item_evidence: dict[str, Any] = Field(default_factory=dict)
    dimensions: dict[str, float]  # D1..D5 (+D6 diagnostic, may be absent)
    artifact_checks: list[dict[str, Any]] = Field(default_factory=list)
    citation_audit: dict[str, Any] = Field(default_factory=dict)
    critical_flags: list[str] = Field(default_factory=list)
    penalties: list[dict[str, Any]] = Field(default_factory=list)
    caps: list[dict[str, Any]] = Field(default_factory=list)
    raw_quality: float
    final_quality: float
    usable: bool
    usable_failures: list[str] = Field(default_factory=list)
    escalations: list[dict[str, Any]] = Field(default_factory=list)
    needs_human: bool = False
    human_adjudication: Optional[dict[str, Any]] = None
    provisional: bool = True  # true until critical findings are human-reviewed
    provenance: dict[str, Any] = Field(default_factory=dict)
    profile: str = "default"  # "release_gate" adds the gate checks below to usability
    support: dict[str, Any] = Field(default_factory=dict)  # citation support on re-fetch
    visual: dict[str, Any] = Field(default_factory=dict)  # per-file visual reports
    agent: dict[str, Any] = Field(default_factory=dict)  # agent-judge claim check (matter and local tasks)
    expectations: list[str] = Field(default_factory=list)  # failed explicit expectations


def load_yaml(path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def dump_yaml(obj, path) -> None:
    with open(path, "w") as f:
        yaml.safe_dump(obj, f, sort_keys=False, allow_unicode=True, width=100)


def load_task(path) -> Task:
    return Task.model_validate(load_yaml(path))


def load_rubric(path) -> Rubric:
    return Rubric.model_validate(load_yaml(path))


def load_system(path) -> SystemManifest:
    return SystemManifest.model_validate(load_yaml(path))
