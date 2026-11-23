"""Standalone eval v2 records (decover-eval/CONTRACTS.md sections 6-11).

Records that extend a legacy one (task, rubric, system, run) live in ``harness/models.py``.
The records here are new and are written only under ``CUEVAL_HOME``, never into the
legacy ``runs/ scores/ judgments/`` directories that V1 code reads.

Score v3 is its own record rather than an extension of the legacy ``ScoreRecord``: the
legacy record requires the DESIGN B.2 0-100 fields (``raw_quality``, ``final_quality``),
which have no meaning for Ravi's five dimensions.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from urllib.parse import urlparse

import yaml
from pydantic import Field, field_validator, model_validator

from .models import CostBasis, Profile, Strict

# --- Score v3 (section 6) --------------------------------------------------------------

DIMENSION_KEYS = ("bridge_accuracy", "verdicts_reasoning", "sourcing_locators", "verification_cutoff", "presentation")

Anchor = Field(ge=0, le=4)


class Dimensions(Strict):
    """Ravi's five dimensions, each on the 0-4 anchor scale (shown x2.5 as 0-10). Labels: config/dimensions.yaml."""
    bridge_accuracy: float = Anchor
    verdicts_reasoning: float = Anchor
    sourcing_locators: float = Anchor
    verification_cutoff: float = Anchor
    presentation: float = Anchor

    def mean10(self) -> float:
        return 2.5 * sum(getattr(self, k) for k in DIMENSION_KEYS) / len(DIMENSION_KEYS)


class CheckResult(Strict):
    passed: bool
    detail: str = ""


class ChecklistJudgment(Strict):
    item_id: str
    score: float = Field(ge=0, le=1)
    critical: bool = False
    evidence_quote: str = ""
    quote_verified: bool = False  # code found the quote verbatim (whitespace-normalised) in the deliverable
    judge_ids: list[str] = Field(default_factory=list)


class CitationStats(Strict):
    audited: int = Field(0, ge=0)
    supporting: int = Field(0, ge=0)
    partial: int = Field(0, ge=0)
    contradicting: int = Field(0, ge=0)
    unreadable: int = Field(0, ge=0)  # 401/403/429/bot wall: never counted as fabricated
    fabricated: int = Field(0, ge=0)
    primary_share: Optional[float] = Field(None, ge=0, le=1)
    precision: Optional[float] = Field(None, ge=0, le=1)  # supporting / audited; None when nothing was audited
    coverage: Optional[float] = Field(None, ge=0, le=1)

    @model_validator(mode="after")
    def _counts_fit(self) -> "CitationStats":
        if self.supporting + self.partial + self.contradicting + self.unreadable + self.fabricated > self.audited:
            raise ValueError("citation outcome counts exceed the number audited")
        return self


class OpenSetStats(Strict):
    claimed: int = Field(ge=0)
    verified: int = Field(ge=0)
    precision: Optional[float] = Field(None, ge=0, le=1)
    seed_recall: Optional[float] = Field(None, ge=0, le=1)
    coverage: float = Field(ge=0, le=1)


class CapApplied(Strict):
    rule: str
    cap: float = Field(ge=0, le=10)


class CriticalError(Strict):
    kind: str
    evidence: str


class JudgeRef(Strict):
    judge_id: str
    family: str
    model: str
    prompt_version: str


class ScoreV3(Strict):
    schema_version: Literal[3] = 3
    run_id: str
    task_id: str
    system_id: str
    rubric_version: int
    deterministic: dict[str, CheckResult] = Field(default_factory=dict)
    checklist: list[ChecklistJudgment] = Field(default_factory=list)
    checklist_coverage: float = Field(ge=0, le=1)
    citations: CitationStats = Field(default_factory=CitationStats)
    openset: Optional[OpenSetStats] = None
    dimensions: Dimensions
    overall10: float = Field(ge=0, le=10)  # mean of the five x2.5, after caps
    caps_applied: list[CapApplied] = Field(default_factory=list)
    critical_errors: list[CriticalError] = Field(default_factory=list)
    usable: bool
    trap_score: Optional[float] = Field(None, ge=0, le=100)
    control_score: Optional[float] = Field(None, ge=0, le=100)
    judges: list[JudgeRef] = Field(default_factory=list)
    needs_human: bool = False
    needs_human_reasons: list[str] = Field(default_factory=list)
    scorer_key: str  # hash of every scoring version; with the bundle hash, the cache key

    @model_validator(mode="after")
    def _consistent(self) -> "ScoreV3":
        ceiling = min([c.cap for c in self.caps_applied], default=10.0)
        if self.overall10 > min(self.dimensions.mean10(), ceiling) + 1e-9:
            raise ValueError("overall10 exceeds the mean of the five dimensions or an applied cap")
        if self.usable and self.critical_errors:
            raise ValueError("a run with a critical error cannot be usable")
        if self.needs_human and not self.needs_human_reasons:
            raise ValueError("needs_human requires reasons")
        return self


# --- UX (section 7) ---------------------------------------------------------------------

UX_DIMS = ("speed", "visibility", "control", "artifact_experience", "conversation", "design")


class UxTelemetry(Strict):
    t_first_progress_s: Optional[float] = Field(None, ge=0)
    t_first_content_s: Optional[float] = Field(None, ge=0)
    t_deliverable_s: Optional[float] = Field(None, ge=0)
    turns: int = Field(1, ge=1)
    clarifications: int = Field(0, ge=0)
    interventions: int = Field(0, ge=0)
    errors: int = Field(0, ge=0)
    retries: int = Field(0, ge=0)
    source: Literal["api", "ui_driver", "operator"]
    precision_s: float = Field(ge=0)  # timing resolution of the source (operator recordings ~2 s)


class UxDims(Strict):
    speed: int = Field(ge=0, le=4)
    visibility: int = Field(ge=0, le=4)
    control: int = Field(ge=0, le=4)
    artifact_experience: int = Field(ge=0, le=4)
    conversation: int = Field(ge=0, le=4)
    design: int = Field(ge=0, le=4)


#: Where a matrix answer comes from. "fake" is a test against a fake server: it shows the harness handles the
#: capability, not that the product has it, so it is marked in the table and never counted as coverage.
EvidenceKind = Literal["live", "operator", "vendor_docs", "code", "fake"]


class CapabilityCheck(Strict):
    value: Literal["yes", "no", "n/a"]
    evidence: str = ""  # screenshot path or timestamp; required for yes/no
    evidence_kind: Optional[EvidenceKind] = None

    @model_validator(mode="after")
    def _evidence_for_a_finding(self) -> "CapabilityCheck":
        if self.value != "n/a" and not self.evidence:
            raise ValueError("a yes/no capability needs evidence")
        return self


class UxRating(Strict):
    run_ref: str  # run_id or scenario_run_id
    rater: str = Field(pattern=r"^(human|judge):.+")
    dims: UxDims
    evidence: list[str] = Field(default_factory=list)
    notes: str = ""
    capabilities: dict[str, CapabilityCheck] = Field(default_factory=dict)


class CatalogItem(Strict):
    id: str
    label: str


class CapabilityCatalog(Strict):
    """config/ux_capabilities.yaml: the preflight facts and the 12 UX capability checks."""
    version: int = Field(ge=1)
    facts: list[CatalogItem] = Field(min_length=1)
    ux: list[CatalogItem] = Field(min_length=1)


class Fact(Strict):
    value: str
    evidence: str = Field(min_length=1)
    evidence_kind: Optional[EvidenceKind] = None


class SystemCapabilities(Strict):
    """One system's row of the capability matrix (``~/.cueval/data/matrix/<system>.yaml``). Every catalog
    item is answered with evidence, or listed in ``unknown`` with the reason it is not known yet."""
    system_id: str
    checked_utc: datetime
    checked_by: str
    facts: dict[str, Fact] = Field(default_factory=dict)
    ux: dict[str, CapabilityCheck] = Field(default_factory=dict)
    unknown: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _reasons(self) -> "SystemCapabilities":
        if any(not r.strip() for r in self.unknown.values()):
            raise ValueError("every unknown item needs a reason")
        overlap = set(self.unknown) & (set(self.facts) | set(self.ux))
        if overlap:
            raise ValueError(f"items both answered and unknown: {sorted(overlap)}")
        return self


# --- Gaps (section 8) -------------------------------------------------------------------

GapType = Literal["skill", "harness", "connector", "ux", "eval_defect", "none"]


class GapTrigger(Strict):
    overall_delta: Optional[float] = None
    dims_delta: dict[str, float] = Field(default_factory=dict)
    usable_flip: bool = False
    ux_delta: Optional[float] = None


class GapEvidence(Strict):
    kind: Literal["event", "quote", "metric"]
    ref: str
    verified: bool = False  # code confirmed the event id or quote exists


class Analyst(Strict):
    model: str
    prompt_version: str


class SecondOpinion(Strict):
    type: GapType
    agrees: bool


class Gap(Strict):
    """One diagnosed gap on one development task. Held-out tasks never produce gaps."""
    gap_id: str
    campaign_id: str
    task_id: str
    decover_system_id: str
    trigger: GapTrigger
    best_competitor_id: Optional[str] = None
    type: GapType
    subtype: str = ""
    evidence: list[GapEvidence] = Field(default_factory=list)
    competitor_behaviour: str = ""
    suggestion: list[str] = Field(default_factory=list, max_length=3)
    confidence: float = Field(ge=0, le=1)
    target_tasks: list[str] = Field(default_factory=list)
    analyst: Analyst
    second_opinion: Optional[SecondOpinion] = None

    @field_validator("suggestion")
    @classmethod
    def _short_concrete(cls, v: list[str]) -> list[str]:
        for s in v:
            if not s.strip() or len(s) > 200:
                raise ValueError("each suggestion is 1-200 characters")
        return v

    @field_validator("task_id")
    @classmethod
    def _never_held_out(cls, v: str) -> str:
        if v.startswith("H-"):
            raise ValueError("held-out tasks never produce gaps")
        return v

    @model_validator(mode="after")
    def _real_gaps_say_what_to_do(self) -> "Gap":
        if self.type != "none" and not self.suggestion:
            raise ValueError("a gap needs 1-3 suggestions")
        return self


class Triage(Strict):
    by: str
    date: str
    note: str = ""


class Verification(Strict):
    baseline_ref: str
    candidate_ref: str
    repeats: int = Field(ge=1)
    delta: float
    noise_sd: float = Field(ge=0)
    failure_gone_share: float = Field(ge=0, le=1)
    guard_regressions: list[str] = Field(default_factory=list)
    verdict: Literal["verified", "not_verified"]


class GapCard(Strict):
    card_id: str
    gap_ids: list[str] = Field(min_length=1)
    type: GapType
    subtype: str = ""
    title: str
    impact: float = Field(ge=0)
    mean_confidence: float = Field(ge=0, le=1)
    suggestion: list[str] = Field(default_factory=list, max_length=3)
    target_tasks: list[str] = Field(default_factory=list)
    guard_set: list[str] = Field(default_factory=list)
    status: Literal["open", "accepted", "rejected", "fix_landed", "verified", "not_verified", "reopened"] = "open"
    triage: Optional[Triage] = None
    ticket_draft_path: Optional[str] = None
    verification: Optional[Verification] = None


# --- Suite and campaign (section 9) -----------------------------------------------------

class Repeats(Strict):
    decover_launch: int = Field(1, ge=1)
    decover_other: int = Field(1, ge=1)
    competitors: int = Field(1, ge=1)


class HeldOutPlan(Strict):
    count: int = Field(ge=0)
    rotation: str = ""


class Suite(Strict):
    id: str
    version: int = Field(1, ge=1)
    tasks: list[str] = Field(min_length=1)  # task ids or selectors
    systems: list[str] = Field(min_length=1)
    repeats: Repeats = Field(default_factory=Repeats)
    primary_comparisons: list[tuple[str, str]] = Field(default_factory=list)
    heldout: Optional[HeldOutPlan] = None

    @model_validator(mode="after")
    def _comparisons_use_suite_systems(self) -> "Suite":
        for a, b in self.primary_comparisons:
            if a not in self.systems or b not in self.systems:
                raise ValueError(f"primary comparison {a} vs {b} uses a system outside the suite")
        return self


MAX_BLOCK_HOURS = 48  # live-web tasks run on every system within 48 hours


class Block(Strict):
    block_id: str
    task_ids: list[str] = Field(min_length=1)
    window_start_utc: datetime
    window_end_utc: datetime

    @model_validator(mode="after")
    def _window(self) -> "Block":
        hours = (self.window_end_utc - self.window_start_utc).total_seconds() / 3600
        if not 0 < hours <= MAX_BLOCK_HOURS:
            raise ValueError(f"block {self.block_id}: window must be 0-{MAX_BLOCK_HOURS} hours, got {hours:.1f}")
        return self


class Campaign(Strict):
    campaign_id: str
    suite: str
    profile: Profile
    target: Literal["local", "stage", "prod"]
    month: str = Field(pattern=r"^\d{4}-\d{2}$")
    created_utc: datetime
    blocks: list[Block] = Field(default_factory=list)
    estimate_usd: float = Field(ge=0)
    cap_usd: float = Field(gt=0)
    status: Literal["planned", "running", "stopped", "done"] = "planned"


# --- Budget and ledger (section 10) -----------------------------------------------------

ScaleDown = Literal["api_references", "second_repeats", "rotate_catalog"]
NeverDrop = Literal["calibration", "verification", "heldout_min_15", "launch_tasks"]


class PerRunCaps(Strict):
    decover_computer: float = Field(gt=0)
    decover_chat: float = Field(gt=0)
    codex: float = Field(gt=0)
    api_reference: float = Field(gt=0)


class BudgetProfile(Strict):
    phase1: float = Field(gt=0)
    phase2: float = Field(gt=0)
    month: float = Field(gt=0)
    day: float = Field(gt=0)
    per_run: PerRunCaps
    judging_per_output: float = Field(gt=0)


Phase = Literal["phase1", "phase2", "monthly"]


class Budgets(Strict):
    profiles: dict[Profile, BudgetProfile]
    default_profile: Profile = "lean"
    #: phase1/phase2: the phase cap applies; monthly (after Phase 2): the month cap applies.
    current_phase: Phase = "phase1"
    scale_down_order: list[ScaleDown] = Field(default_factory=list)
    never_drop: list[NeverDrop] = Field(default_factory=list)
    key_week: dict[str, float] = Field(default_factory=dict)  # weekly cap per shared API key (USD)

    @model_validator(mode="after")
    def _both_profiles(self) -> "Budgets":
        missing = {"lean", "standard"} - set(self.profiles)
        if missing:
            raise ValueError(f"budgets.yaml must define both profiles; missing {sorted(missing)}")
        if any(v <= 0 for v in self.key_week.values()):
            raise ValueError("key_week caps must be positive")
        return self


Purpose = Literal["system_run", "judge", "analyst", "memory_screen", "calibration", "test"]


class LedgerEntry(Strict):
    """One line of the append-only spend ledger (``~/.cueval/ledger/``)."""
    utc: datetime
    entry_id: str
    campaign_id: Optional[str] = None
    phase: Phase
    profile: Profile
    purpose: Purpose
    system_id: Optional[str] = None
    provider: str
    model: str
    key: Optional[str] = None  # which shared API key paid (for the weekly per-key cap); never the key itself
    tokens_in: int = Field(0, ge=0)
    tokens_out: int = Field(0, ge=0)
    tokens_cached: int = Field(0, ge=0)
    usd: float = Field(ge=0)
    basis: CostBasis
    source: str = ""  # how usd was obtained, e.g. "openrouter usage.cost"
    credits: Optional[float] = Field(None, ge=0)  # basis "credits": the vendor's own units
    hold_id: Optional[str] = None  # the run budget this spend belongs to
    run_id: Optional[str] = None  # the eval run this spend belongs to
    corrects: Optional[str] = None  # entry_id this entry supersedes (the ledger is append-only; amounts never negative)
    request_hash: str = ""


# --- Prices (config/prices.yaml) -----------------------------------------------------------

class ModelPrice(Strict):
    """USD per million tokens, and per call for web search. Unlisted rates are not charged."""
    input: float = Field(ge=0)
    output: float = Field(ge=0)
    cache_read: Optional[float] = Field(None, ge=0)
    cache_write: Optional[float] = Field(None, ge=0)
    web_search: Optional[float] = Field(None, ge=0)


class ProviderPrices(Strict):
    source: str  # where and when the prices were read
    models: dict[str, ModelPrice]


class Prices(Strict):
    checked: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    providers: dict[str, ProviderPrices]
    external: dict[str, float] = Field(default_factory=dict)  # e.g. parallel_search: USD per search

    def lookup(self, provider: str, model: str) -> Optional[ModelPrice]:
        p = self.providers.get(provider)
        return p.models.get(model) if p else None


# --- Targets (section 11) ---------------------------------------------------------------

LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


class TargetConfig(Strict):
    origin: str
    auth: Literal["dev_identity", "device_login"]
    org: Optional[str] = None
    matters: dict[str, str] = Field(default_factory=dict)  # bundle name (and "web") -> matter id
    index_type: Optional[str] = None  # the search index the target runs (pinned on every run)
    enabled: bool = True

    @model_validator(mode="after")
    def _dev_identity_only_locally(self) -> "TargetConfig":
        url = urlparse(self.origin)
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError(f"origin {self.origin!r} is not an http(s) URL")
        if self.auth == "dev_identity" and url.hostname not in LOCAL_HOSTS:
            raise ValueError("the dev identity header is only ever sent to a local origin")
        if url.hostname not in LOCAL_HOSTS and url.scheme != "https":
            raise ValueError("a remote origin must use https")
        return self


class Targets(Strict):
    local: TargetConfig
    stage: TargetConfig
    prod: TargetConfig

    @model_validator(mode="after")
    def _roles(self) -> "Targets":
        if self.local.auth != "dev_identity":
            raise ValueError("local uses the dev identity")
        for name in ("stage", "prod"):
            if getattr(self, name).auth != "device_login":
                raise ValueError(f"{name} uses device login")
        return self


# --- Loading -----------------------------------------------------------------------------

def load_model(model: type[Strict], path) -> Any:
    with open(path) as f:
        return model.model_validate(yaml.safe_load(f))
