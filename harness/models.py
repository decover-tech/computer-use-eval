"""Contracts from DESIGN.md section 10: task manifest, rubric, system manifest, run record, score record.

Eval v2 (decover-eval/CONTRACTS.md) extends these records additively: new fields are
optional and listed in each model's ``V3_FIELDS``. Wherever legacy code writes or hashes
a record, the v3 fields that still hold their defaults are left out (``v3_defaults``),
so legacy files, hashes and outputs stay byte-identical. Standalone v2 records (score v3,
gaps, campaigns, budgets, ledger, targets, UX) live in ``harness/contracts.py``.
"""
from __future__ import annotations

from typing import Any, ClassVar, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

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

    #: Fields added for eval v2 (schema 3). Empty for models v2 did not change.
    V3_FIELDS: ClassVar[frozenset[str]] = frozenset()

    def v3_defaults(self) -> set[str]:
        """The v3 fields still at their defaults: pass as ``exclude=`` wherever legacy code
        writes or hashes this record, so a legacy record serialises exactly as before."""
        fields = type(self).model_fields
        return {n for n in self.V3_FIELDS if getattr(self, n) == fields[n].get_default(call_default_factory=True)}


SchemaVersion = Field(1, ge=1, le=3, description="1 = legacy record, 3 = eval v2 record; readers accept 1-3")

UseCase = Literal["legal", "marketing", "sales", "coding", "general"]
#: ``client`` material is never allowed anywhere in the eval, so it has no value here.
DataClass = Literal["public", "synthetic", "decover_only"]
InputKind = Literal["web", "files", "matter", "local_folder", "connector"]
Deliverable = Literal["text", "docx", "pptx", "xlsx", "html", "site", "app", "notebook"]
SourceMode = Literal["frozen", "live"]
Profile = Literal["lean", "standard"]
TargetKind = Literal["local", "stage", "prod", "vendor"]
SurfaceKind = Literal["computer_web", "computer_desktop", "chat", "chat_deep", "app", "cli", "mcp", "api"]
#: Report labels. An API is never labelled as the app.
Label = Literal["Decover", "App (operator)", "App (CLI)", "App (MCP + operator)", "App (MCP)", "App (agent, permitted)", "API"]
CostBasis = Literal["measured", "estimated", "credits", "unknown"]


class InputFile(Strict):
    name: str
    sha256: Optional[str] = None
    note: str = ""


class DataSources(Strict):
    mode: Literal["web", "files", "web+files", "none", "matter", "local_folder", "connector"] = "web"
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


class Packet(Strict):
    """The core input packet every system receives (matter tasks): under the smallest verified upload limit."""
    files: list[InputFile]
    max_bytes: int = Field(gt=0)


class MatterScale(Strict):
    """The full-corpus variant: a Decover matter; systems that cannot take it are ``unsupported_capability``."""
    bundle: str
    matter_ref: str


class ConnectorSpec(Strict):
    kind: Literal["gdrive", "gmail", "gcal", "slack"]
    sandbox_ref: str
    action: bool = False  # the task asks the system to act (post, send), not only read


class OpenSet(Strict):
    """Prospecting and live competitive intelligence: no single gold list (SCORING.md section 7)."""
    n_requested: int = Field(gt=0)
    window_days: int = Field(gt=0)
    fit_criteria: list[str] = Field(min_length=1)


class UxTurn(Strict):
    turn: int = Field(ge=1)
    at_s: int = Field(ge=0)
    text: str


class Task(Strict):
    V3_FIELDS: ClassVar[frozenset[str]] = frozenset({
        "schema_version", "use_case", "focus", "launch", "suite", "data_class", "inputs_kind", "deliverable",
        "source_mode", "packet", "matter_scale", "connector", "open_set", "ux_script"})

    version: int = 1
    id: str
    track: Literal["core", "pi"] = "core"
    persona: str
    type: TaskType
    work_shape: Optional[WorkShape] = None  # R/M/F/A only
    split: Literal["unassigned", "dev", "held_out"] = "unassigned"
    family: str = ""  # source bundle / question family; split by this, not prompt ID
    status: Literal["draft", "admitted", "pinned", "rubric_drafted", "expert_verified", "signed_off", "active", "retired"] = "draft"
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
    # --- eval v2 (CONTRACTS.md section 2) ---
    schema_version: int = SchemaVersion
    use_case: Optional[UseCase] = None  # the suite family; ``family`` keeps its split meaning
    focus: bool = False  # one of the four focus families
    launch: bool = False  # one of the 26 launch tasks: never dropped by budget scaling
    suite: Optional[str] = None
    data_class: Optional[DataClass] = None  # suite tasks: public or synthetic
    inputs_kind: list[InputKind] = Field(default_factory=list)
    deliverable: list[Deliverable] = Field(default_factory=list)
    source_mode: Optional[SourceMode] = None  # live: as_of = the campaign block's start date
    packet: Optional[Packet] = None
    matter_scale: Optional[MatterScale] = None
    connector: Optional[ConnectorSpec] = None
    open_set: Optional[OpenSet] = None
    ux_script: Optional[list[UxTurn]] = None  # UX scenarios only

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


class AnswerKeyEntry(Strict):
    claim: str
    locator: str  # URL, DOI, filing, or file and page
    passage: str  # the exact supporting text
    tolerance: Optional[str] = None
    as_of: Optional[str] = None


class SeedUnit(Strict):
    unit: str
    evidence: str


class HiddenTests(Strict):
    kind: Literal["html_cases", "ui_script", "notebook_values", "xlsx_values"]
    path: str


class Planted(Strict):
    what: str
    where: str


class Rubric(Strict):
    V3_FIELDS: ClassVar[frozenset[str]] = frozenset({
        "schema_version", "answer_key", "seed_list", "hidden_tests", "planted", "expert_time_min", "status"})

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
    # --- eval v2 (CONTRACTS.md section 3) ---
    schema_version: int = SchemaVersion
    answer_key: list[AnswerKeyEntry] = Field(default_factory=list)
    seed_list: list[SeedUnit] = Field(default_factory=list)  # open-set tasks, frozen before the block
    hidden_tests: list[HiddenTests] = Field(default_factory=list)
    planted: list[Planted] = Field(default_factory=list)  # synthetic bundles: facts planted on purpose
    expert_time_min: Optional[int] = None
    status: Literal["draft", "verified", "signed_off"] = "draft"


class SystemManifest(Strict):
    V3_FIELDS: ClassVar[frozenset[str]] = frozenset({
        "schema_version", "label", "target", "surface_kind", "data_classes_allowed", "settings_expected", "profiles"})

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
    # --- eval v2 (CONTRACTS.md section 4) ---
    schema_version: int = SchemaVersion
    label: Optional[Label] = None
    target: Optional[TargetKind] = None
    surface_kind: Optional[SurfaceKind] = None
    data_classes_allowed: list[DataClass] = Field(default_factory=list)
    settings_expected: dict[str, Any] = Field(default_factory=dict)  # preflight compares with settings_observed
    profiles: list[Profile] = Field(default_factory=list)

    @model_validator(mode="after")
    def _competitors_get_public_or_synthetic_only(self) -> "SystemManifest":
        if self.label is not None and self.label != "Decover" and "decover_only" in self.data_classes_allowed:
            raise ValueError(f"{self.id}: a non-Decover system may receive only public or synthetic data")
        return self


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


class TokenCounts(Strict):
    input: int = Field(0, ge=0)
    output: int = Field(0, ge=0)
    cached: int = Field(0, ge=0)
    reasoning: int = Field(0, ge=0)


class Cost(Strict):
    """What one run or call cost, and how we know (CONTRACTS.md section 5.2)."""
    usd: Optional[float] = Field(None, ge=0)
    basis: CostBasis
    source: str  # e.g. "openrouter usage.cost", "computer usage x prices.yaml@2026-11-23"
    tokens: TokenCounts = Field(default_factory=TokenCounts)
    credits: Optional[float] = Field(None, ge=0)  # basis "credits": the vendor's own units

    @model_validator(mode="after")
    def _basis_matches_amount(self) -> "Cost":
        if self.basis in ("measured", "estimated") and self.usd is None:
            raise ValueError(f"basis {self.basis!r} needs usd")
        if self.basis == "credits" and self.credits is None:
            raise ValueError("basis 'credits' needs credits")
        return self


class Pins(Strict):
    """Versions in force for one run (CONTRACTS.md section 5.1). Unknown or not applicable stays None."""
    origin: Optional[str] = None
    backend_commit: Optional[str] = None  # "unknown" on remote targets until R-3
    skills_catalog_version: Optional[str] = None  # GET /master/api/v1/skills -> version (chat skills)
    computer_skills_catalogue: Optional[str] = None  # Computer bootstrap skills catalogue
    index_type: Optional[str] = None
    effort: Optional[str] = None  # requested
    effort_observed: Optional[str] = None
    skill_used: Optional[str] = None
    client_features: list[str] = Field(default_factory=list)
    model_routing: list[str] = Field(default_factory=list)  # models that actually ran
    routing_as_expected: Optional[bool] = None  # False keeps the run out of comparisons
    adapter_version: Optional[str] = None
    app_version: Optional[str] = None
    cli_version: Optional[str] = None
    plan: Optional[str] = None


class RunRecord(Strict):
    V3_FIELDS: ClassVar[frozenset[str]] = frozenset({
        "schema_version", "campaign_id", "block_id", "target", "profile", "pins", "settings_observed", "cost",
        "ux_ref", "trace_ref"})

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
    # --- eval v2 (CONTRACTS.md section 5) ---
    schema_version: int = SchemaVersion
    campaign_id: Optional[str] = None
    block_id: Optional[str] = None
    target: Optional[TargetKind] = None
    profile: Optional[Profile] = None
    pins: Optional[Pins] = None
    settings_observed: dict[str, Any] = Field(default_factory=dict)
    cost: Optional[Cost] = None
    ux_ref: Optional[str] = None  # path to ux.json
    trace_ref: Optional[str] = None  # path to the raw event log the gap analyst reads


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
