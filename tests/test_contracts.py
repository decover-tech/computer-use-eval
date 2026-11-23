"""Eval v2 contracts (decover-eval/CONTRACTS.md): additive on legacy records, strict on new ones."""
import hashlib
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from harness import contracts_check as cc
from harness.contracts import (Block, Budgets, BudgetProfile, Campaign, CapabilityCheck, CitationStats, Dimensions, Gap,
                               GapCard, LedgerEntry, PerRunCaps, ScoreV3, Suite, TargetConfig, Targets, UxRating,
                               UxTelemetry)
from harness.home import Home
from harness.models import (Cost, Pins, RunRecord, SystemManifest, Task, load_rubric, load_system, load_task)
from harness.util import sha256_json

ROOT = Path(__file__).resolve().parents[1]
LEGACY = json.loads((Path(__file__).parent / "fixtures" / "legacy_hashes.json").read_text())


# --- legacy records stay byte-identical ---------------------------------------------------

@pytest.mark.parametrize("kind,loader", [("tasks", load_task), ("rubrics", load_rubric), ("systems", load_system)])
def test_every_legacy_record_hashes_exactly_as_at_the_branch_point(kind, loader):
    assert LEGACY[kind], "fixture is empty"
    for rel, digest in LEGACY[kind].items():
        rec = loader(ROOT / rel)
        assert sha256_json(rec.model_dump(mode="json", exclude=rec.v3_defaults())) == digest, rel


def test_a_legacy_run_record_serialises_without_v3_fields():
    run = RunRecord(run_id="r", blind_id="b", task_id="t", system_id="s", task_hash="h", system_hash="h", tier="long",
                    cap_min=30, submit_utc="2026-11-23T00:00:00Z", deadline_utc="2026-11-23T00:30:00Z",
                    end_utc="2026-11-23T00:10:00Z", terminal_state="completed")
    assert not set(json.loads(run.model_dump_json(exclude=run.v3_defaults()))) & RunRecord.V3_FIELDS
    run.campaign_id = "c1"
    dumped = json.loads(run.model_dump_json(exclude=run.v3_defaults()))
    assert dumped["campaign_id"] == "c1" and "pins" not in dumped


def _task(**kw) -> dict:
    base = load_task(ROOT / "tasks/catalog/L1.yaml").model_dump(mode="json")
    base.update(kw)
    return base


@pytest.mark.parametrize("version,ok", [(1, True), (2, True), (3, True), (0, False), (4, False)])
def test_readers_accept_schema_versions_one_to_three(version, ok):
    if ok:
        assert Task.model_validate(_task(schema_version=version)).schema_version == version
    else:
        with pytest.raises(ValidationError):
            Task.model_validate(_task(schema_version=version))


def test_task_v3_fields_and_new_literal_values():
    t = Task.model_validate(_task(
        schema_version=3, use_case="legal", focus=True, launch=True, suite="frontier-v1", data_class="synthetic",
        inputs_kind=["matter"], deliverable=["docx"], source_mode="frozen", status="signed_off",
        data_sources={"mode": "matter"}, packet={"files": [{"name": "a.pdf"}], "max_bytes": 1000},
        open_set={"n_requested": 15, "window_days": 60, "fit_criteria": ["US"]}))
    assert t.data_sources.mode == "matter" and t.status == "signed_off" and t.packet.max_bytes == 1000


@pytest.mark.parametrize("bad", [
    {"data_class": "client"}, {"inputs_kind": ["email"]}, {"deliverable": ["pdf"]}, {"source_mode": "cached"},
    {"status": "approved"}, {"packet": {"files": [], "max_bytes": 0}}, {"use_case": "finance"},
    {"open_set": {"n_requested": 5, "window_days": 30, "fit_criteria": []}}, {"unknown_field": 1},
])
def test_task_rejects_bad_values(bad):
    with pytest.raises(ValidationError):
        Task.model_validate(_task(**bad))


def test_competitor_systems_never_take_decover_only_data():
    base = load_system(ROOT / "systems/codex.yaml").model_dump(mode="json")
    with pytest.raises(ValidationError, match="public or synthetic"):
        SystemManifest.model_validate({**base, "label": "App (CLI)", "data_classes_allowed": ["public", "decover_only"]})
    ok = SystemManifest.model_validate({**base, "label": "Decover", "data_classes_allowed": ["public", "decover_only"]})
    assert ok.label == "Decover"
    with pytest.raises(ValidationError):
        SystemManifest.model_validate({**base, "label": "App"})


def test_cost_basis_must_match_the_amount():
    assert Cost(usd=1.2, basis="measured", source="openrouter usage.cost").usd == 1.2
    assert Cost(basis="unknown", source="chat stream has no usage").usd is None
    for bad in ({"basis": "measured"}, {"basis": "credits"}, {"basis": "estimated", "usd": -1}):
        with pytest.raises(ValidationError):
            Cost(source="x", **bad)


def test_pins_reject_unknown_fields():
    assert Pins(model_routing=["anthropic/claude-opus-5.5"], routing_as_expected=True).model_routing
    with pytest.raises(ValidationError):
        Pins(model="x")


# --- score v3 -----------------------------------------------------------------------------

def _score(**kw) -> dict:
    s = {"run_id": "r", "task_id": "REG-1", "system_id": "decover-computer-web", "rubric_version": 1,
         "checklist_coverage": 0.8, "dimensions": {"bridge_accuracy": 3, "verdicts_reasoning": 3, "sourcing_locators": 3,
                                                   "verification_cutoff": 3, "presentation": 3},
         "overall10": 7.5, "usable": True, "scorer_key": "k"}
    s.update(kw)
    return s


def test_score_v3_valid_and_mean():
    s = ScoreV3.model_validate(_score())
    assert s.dimensions.mean10() == 7.5 and s.schema_version == 3


@pytest.mark.parametrize("bad", [
    {"overall10": 8.0},  # above the mean of the five
    {"overall10": 5.0, "caps_applied": [{"rule": "fabricated source", "cap": 4.0}]},  # above the cap
    {"critical_errors": [{"kind": "fabricated_source", "evidence": "q"}]},  # usable with a critical error
    {"dimensions": {"bridge_accuracy": 5, "verdicts_reasoning": 3, "sourcing_locators": 3, "verification_cutoff": 3,
                    "presentation": 3}},
    {"needs_human": True},  # without reasons
    {"checklist_coverage": 1.2}, {"schema_version": 2},
])
def test_score_v3_rejects_inconsistent_records(bad):
    with pytest.raises(ValidationError):
        ScoreV3.model_validate(_score(**bad))


def test_capped_score_is_valid():
    s = ScoreV3.model_validate(_score(overall10=4.0, usable=False, caps_applied=[{"rule": "fabricated source", "cap": 4.0}],
                                      critical_errors=[{"kind": "fabricated_source", "evidence": "q"}]))
    assert s.overall10 == 4.0


def test_citation_counts_cannot_exceed_audited():
    with pytest.raises(ValidationError):
        CitationStats(audited=2, supporting=2, fabricated=1)


# --- UX, gaps, suite, campaign ----------------------------------------------------------------

def test_ux_records():
    UxTelemetry(source="api", precision_s=0.1, t_first_progress_s=2.0)
    with pytest.raises(ValidationError):
        UxTelemetry(source="screen", precision_s=1)
    dims = {k: 2 for k in ("speed", "visibility", "control", "artifact_experience", "conversation", "design")}
    UxRating(run_ref="r", rater="human:leshani", dims=dims, capabilities={"stop": {"value": "yes", "evidence": "s.png"}})
    with pytest.raises(ValidationError):
        UxRating(run_ref="r", rater="leshani", dims=dims)
    with pytest.raises(ValidationError):
        CapabilityCheck(value="yes")


def _gap(**kw) -> dict:
    g = {"gap_id": "g1", "campaign_id": "c", "task_id": "REG-1", "decover_system_id": "decover-computer-web",
         "trigger": {"overall_delta": -1.5}, "type": "skill", "subtype": "not_selected",
         "suggestion": ["Select the regulatory-review skill when contracts and a rule are supplied."],
         "confidence": 0.7, "analyst": {"model": "m", "prompt_version": "v1"}}
    g.update(kw)
    return g


@pytest.mark.parametrize("bad", [
    {"suggestion": ["a", "b", "c", "d"]}, {"suggestion": ["x" * 201]}, {"suggestion": ["  "]}, {"suggestion": []},
    {"task_id": "H-1a2b3c4d"}, {"confidence": 1.5}, {"type": "model"},
])
def test_gap_rejects_bad_values(bad):
    Gap.model_validate(_gap())
    with pytest.raises(ValidationError):
        Gap.model_validate(_gap(**bad))


def test_gap_none_needs_no_suggestion_and_cards_need_gaps():
    Gap.model_validate(_gap(type="none", suggestion=[]))
    GapCard(card_id="k", gap_ids=["g1"], type="skill", title="t", impact=2.5, mean_confidence=0.7)
    with pytest.raises(ValidationError):
        GapCard(card_id="k", gap_ids=[], type="skill", title="t", impact=2.5, mean_confidence=0.7)
    with pytest.raises(ValidationError):
        GapCard(card_id="k", gap_ids=["g"], type="skill", title="t", impact=1, mean_confidence=0.5, status="done")


def test_suite_comparisons_must_use_suite_systems():
    Suite(id="pilot-v1", tasks=["REG-1"], systems=["decover-computer-web", "codex-cli"],
          primary_comparisons=[("decover-computer-web", "codex-cli")])
    with pytest.raises(ValidationError):
        Suite(id="p", tasks=["REG-1"], systems=["decover-computer-web"], primary_comparisons=[("decover-computer-web", "x")])


def test_blocks_are_at_most_48_hours():
    t0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    Block(block_id="b1", task_ids=["REG-1"], window_start_utc=t0, window_end_utc=t0 + timedelta(hours=48))
    for end in (t0 + timedelta(hours=49), t0 - timedelta(hours=1)):
        with pytest.raises(ValidationError):
            Block(block_id="b1", task_ids=["REG-1"], window_start_utc=t0, window_end_utc=end)
    with pytest.raises(ValidationError):
        Campaign(campaign_id="c", suite="s", profile="lean", target="stage", month="2026-12-01", created_utc=t0,
                 estimate_usd=1, cap_usd=2)


# --- budgets, ledger, targets ------------------------------------------------------------------

def _profile() -> BudgetProfile:
    return BudgetProfile(phase1=1200, phase2=3500, month=1500, day=1000, judging_per_output=3,
                         per_run=PerRunCaps(decover_computer=20, decover_chat=5, codex=15, api_reference=15))


def test_budgets_need_both_profiles_and_positive_key_caps():
    Budgets(profiles={"lean": _profile(), "standard": _profile()}, key_week={"openrouter-dev": 150})
    with pytest.raises(ValidationError, match="both profiles"):
        Budgets(profiles={"lean": _profile()})
    with pytest.raises(ValidationError):
        Budgets(profiles={"lean": _profile(), "standard": _profile()}, key_week={"k": -1})


def test_ledger_entry_rejects_negative_spend_and_unknown_purpose():
    e = {"utc": "2026-11-23T00:00:00Z", "entry_id": "e", "phase": "phase1", "profile": "lean", "purpose": "judge",
         "provider": "openrouter", "model": "x-ai/grok-4.7", "usd": 0.01, "basis": "measured"}
    LedgerEntry.model_validate(e)
    for bad in ({"usd": -0.01}, {"purpose": "fun"}, {"basis": "guess"}):
        with pytest.raises(ValidationError):
            LedgerEntry.model_validate({**e, **bad})


def test_targets_never_send_the_dev_identity_to_a_remote_origin():
    local = TargetConfig(origin="http://localhost:9080", auth="dev_identity")
    stage = TargetConfig(origin="https://staging.decover.ai", auth="device_login", matters={"web": "m1"})
    prod = TargetConfig(origin="https://app.example.org", auth="device_login", enabled=False)
    Targets(local=local, stage=stage, prod=prod)
    with pytest.raises(ValidationError, match="local origin"):
        TargetConfig(origin="https://staging.decover.ai", auth="dev_identity")
    with pytest.raises(ValidationError, match="https"):
        TargetConfig(origin="http://staging.decover.ai", auth="device_login")
    with pytest.raises(ValidationError):
        Targets(local=local, stage=local, prod=prod)


# --- contracts check --------------------------------------------------------------------------

def test_secret_scan_finds_key_shapes_without_printing_them():
    fake = {"anthropic key": "sk-ant-" + "a1" * 15, "google key": "AIza" + "B" * 35, "age identity": "AGE-SECRET-KEY-1" + "Q" * 30}
    for kind, value in fake.items():
        assert cc.scan_secrets(f"x = '{value}'") == [kind]
    assert cc.scan_secrets("token = 'SENTINEL-TOKEN-not-a-secret'") == []


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def test_staged_check_blocks_results_and_secrets(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "ok.py").write_text("x = 1\n")
    (tmp_path / "a brief with spaces.docx").write_text("fine")
    _git(tmp_path, "add", "ok.py", "a brief with spaces.docx")
    assert cc.check_staged(tmp_path) == (True, ["staged: 2 files, clean"])
    (tmp_path / "runs").mkdir()
    (tmp_path / "runs" / "r.json").write_text("{}")
    (tmp_path / "leak.py").write_text("k = '" + "sk-or-v1-" + "c" * 40 + "'\n")
    _git(tmp_path, "add", "-f", "runs/r.json", "leak.py")
    ok, lines = cc.check_staged(tmp_path)
    assert not ok
    assert any("forbidden path staged: runs/r.json" in x for x in lines)
    assert any("leak.py: looks like a openrouter key" in x for x in lines)
    assert not any("c" * 40 in x for x in lines)


def test_config_without_a_schema_fails(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "mystery.yaml").write_text("a: 1\n")
    ok, lines = cc.check_config(tmp_path)
    assert not ok and "no schema registered" in lines[0]


def test_gitignore_must_keep_results_out(tmp_path):
    (tmp_path / ".gitignore").write_text("runs/\n")
    ok, lines = cc.check_gitignore(tmp_path)
    assert not ok and "scores/" in lines[0]


def test_legacy_check_skips_without_a_snapshot_and_catches_a_changed_scoreboard(tmp_path):
    h = Home(tmp_path)
    assert cc.check_legacy(h) == (True, [cc.check_legacy(h)[1][0]])
    for d in ("runs", "scores", "judgments/pairwise"):
        (h.legacy / d).mkdir(parents=True)
    (h.legacy / "MANIFEST.json").write_text("{}")
    h.legacy_golden.mkdir(parents=True)
    right = hashlib.sha256(cc._render_scoreboard(h, "mock", None).encode()).hexdigest()
    (h.legacy_golden / "SHA256SUMS").write_text(f"{right}  scoreboard-mock.txt\n")
    assert cc.check_legacy(h)[0]
    (h.legacy_golden / "SHA256SUMS").write_text(f"{'0' * 64}  scoreboard-mock.txt\n")
    ok, lines = cc.check_legacy(h)
    assert not ok and any("differs: scoreboard-mock.txt" in x for x in lines)


def test_unmetered_scan_catches_a_planted_direct_call(tmp_path):
    (tmp_path / "harness" / "adapters").mkdir(parents=True)
    (tmp_path / "harness" / "rogue.py").write_text(
        "import subprocess\nimport urllib.request\nimport anthropic\nURL = 'https://' + 'x'\nHOST = 'https://api.openai.com/v1/responses'\n")
    (tmp_path / "harness" / "sources.py").write_text("import urllib.request\n")  # allow-listed page fetch
    (tmp_path / "harness" / "meter.py").write_text("URL = 'https://openrouter.ai/api/v1'\nimport urllib.request\n")
    problems = cc.scan_unmetered(tmp_path)
    assert problems == sorted([
        "harness/rogue.py:1: starts processes (subprocess) outside the allow-list",
        "harness/rogue.py:2: opens network connections (urllib.request) outside the allow-list",
        "harness/rogue.py:3: imports the vendor SDK anthropic",
        "harness/rogue.py:5: names the model host api.openai.com outside harness/meter.py",
    ])


def test_the_real_harness_has_no_unmetered_call():
    assert cc.scan_unmetered() == []


def test_unmetered_scan_catches_bare_packages_and_dynamic_imports(tmp_path):
    (tmp_path / "harness").mkdir()
    (tmp_path / "harness" / "sneaky.py").write_text(
        "import urllib\nimport http\nimport importlib\nimport urllib.parse\nfrom http.server import HTTPServer\n"
        "m = importlib.import_module('requests')\nn = __import__('socket')\n")
    assert cc.scan_unmetered(tmp_path) == sorted([
        "harness/sneaky.py:1: opens network connections (urllib) outside the allow-list",
        "harness/sneaky.py:2: opens network connections (http) outside the allow-list",
        "harness/sneaky.py:6: opens network connections (requests) outside the allow-list",
        "harness/sneaky.py:7: opens network connections (socket) outside the allow-list",
    ])  # urllib.parse and http.server open no outgoing connection
