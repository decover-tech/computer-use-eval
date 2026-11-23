"""Eval v2 dispatch rules: data classes gate what competitors receive; v2 runs record their pins."""
import json
import subprocess

import pytest

from harness import pins as pinning
from harness.adapters.mock import MockAdapter
from harness.models import Pins, SystemManifest, load_system, load_task
from harness.runner import find_rubric, run_live

ROOT = pinning.Path(__file__).resolve().parents[1]
DIRS = [ROOT / "tasks/catalog"]


def _task(**kw):
    t = load_task(ROOT / "tasks/catalog/C1.yaml")
    return t.model_copy(update=kw)


def _system(**kw):
    base = dict(id="mock", display_name="Mock", surface="offline", mode="adapter", adapter="mock", model_family=["mockA"],
                verified=True)
    return SystemManifest(**{**base, **kw})


def _run(task, system, tmp_path):
    return run_live(task, find_rubric(task, DIRS), system, MockAdapter(), task.run.eligible_tiers[0], 1, tmp_path / "runs",
                    ROOT / "tasks", allow_draft=True)


@pytest.mark.parametrize("data_class,label,allowed,ok", [
    ("public", "App (CLI)", [], True), ("synthetic", "App (operator)", [], True),
    ("decover_only", "App (CLI)", [], False),  # never to a competitor
    (None, "App (CLI)", [], False),  # unknown class: refuse
    ("decover_only", "Decover", [], True), ("decover_only", "Decover", ["public"], False),
])
def test_competitors_receive_only_public_or_synthetic_tasks(tmp_path, data_class, label, allowed, ok):
    decover = dict(adapter="decover_api", adapter_args={"api_origin": "http://localhost:9080"}) if label == "Decover" else {}
    task = _task(schema_version=3, data_class=data_class)
    system = _system(schema_version=3, label=label, data_classes_allowed=allowed, **decover)
    if ok:
        assert _run(task, system, tmp_path).terminal_state
    else:
        with pytest.raises(RuntimeError, match="not ready to run"):
            _run(task, system, tmp_path)
        assert not (tmp_path / "runs").exists()  # refused before anything was created


def test_legacy_runs_are_not_gated_and_carry_no_pins(tmp_path):
    rec = _run(_task(), _system(), tmp_path)
    run_json = json.loads((tmp_path / "runs" / rec.run_id / "run.json").read_text())
    assert "pins" not in run_json and "schema_version" not in run_json
    assert not (tmp_path / "runs" / rec.run_id / "bundle" / "pins.json").exists()


def test_v2_runs_record_pins_in_run_json_and_the_bundle(tmp_path):
    system = _system(schema_version=3, label="App (CLI)", target="vendor", tier_plan="Pro",
                     settings_expected={"models": ["mock-1"]})
    rec = _run(_task(schema_version=3, data_class="public"), system, tmp_path)
    run_dir = tmp_path / "runs" / rec.run_id
    run_json = json.loads((run_dir / "run.json").read_text())
    assert run_json["schema_version"] == 3 and run_json["target"] == "vendor"
    assert run_json["pins"]["adapter_version"] == "0.1.0" and run_json["pins"]["plan"] == "Pro"
    assert json.loads((run_dir / "bundle" / "pins.json").read_text()) == run_json["pins"]


def test_routing_verdict():
    s = _system(settings_expected={"models": ["anthropic/claude-opus-5.5", "openai/gpt-4.1-mini"]})
    assert pinning.routing_as_expected(["anthropic/claude-opus-5.5"], s) is True
    assert pinning.routing_as_expected(["anthropic/claude-haiku-5.5"], s) is False  # e.g. a slot left on a cheap model
    assert pinning.routing_as_expected([], s) is None and pinning.routing_as_expected(["x"], _system()) is None
    assert pinning.complete(Pins(model_routing=["anthropic/claude-haiku-5.5"]), s).routing_as_expected is False


def test_local_backend_commit_reads_git_and_flags_uncommitted_changes(tmp_path):
    run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    run("init", "-q")
    (tmp_path / "f.txt").write_text("1")
    run("add", "f.txt")
    run("-c", "user.email=t@example.org", "-c", "user.name=t", "commit", "-q", "-m", "c")
    sha = pinning.local_backend_commit(tmp_path)
    assert len(sha) >= 7 and not sha.endswith("-dirty")
    (tmp_path / "f.txt").write_text("2")
    assert pinning.local_backend_commit(tmp_path) == sha + "-dirty"
    assert pinning.local_backend_commit(tmp_path / "missing") == "unknown"


@pytest.mark.parametrize("observed,expected", [
    (["anthropic/claude-haiku-5.5", "anthropic/claude-opus-5.5", "openai/gpt-4.1-mini"], True),  # the live M2.2 runs
    (["anthropic/claude-haiku-5.5", "openai/gpt-4.1-mini"], False),  # a slot left on Haiku: triage model only
    (["anthropic/claude-opus-4.6", "anthropic/claude-haiku-5.5"], False),  # fact-check model as the writer
    (["anthropic/claude-opus-5.5", "openai/gpt-6.2-astra"], False),  # a model nobody expects
])
def test_routing_against_the_real_decover_manifests(observed, expected):
    for name in ("decover-computer-web", "decover-computer-desktop"):
        assert pinning.routing_as_expected(observed, load_system(ROOT / f"systems/{name}.yaml")) is expected, name


@pytest.mark.parametrize("adapter,origin,decover", [
    ("decover_api", "http://localhost:9080", True), ("decover_chat", "https://staging.decover.ai", True),
    ("decover_api", "http://[::1]:9080", True), ("decover_api", "https://decover.ai.evil.example", False),
    ("decover_api", "https://staging-decover.ai", False), ("codex", None, False), ("mock", "http://localhost:9080", False),
])
def test_decover_is_decided_by_adapter_and_host_never_by_label(adapter, origin, decover):
    system = _system(schema_version=3, label="Decover", adapter=adapter,
                     adapter_args={"api_origin": origin} if origin else {})
    assert pinning.is_decover(system) is decover
    assert bool(pinning.label_problems(system)) is (not decover)  # a "Decover" label on anything else is flagged
    if not decover:
        assert pinning.data_class_problems(_task(schema_version=3, data_class="decover_only"), system)


def test_every_shipped_manifest_labels_decover_consistently():
    for path in sorted((ROOT / "systems").glob("*.yaml")):
        assert not pinning.label_problems(load_system(path)), path.name


def test_a_v2_run_records_its_cost_profile_and_run_id_in_the_ledger(tmp_path):
    from harness.meter import get_meter

    class PaidMock(MockAdapter):
        spend, external_cost = "codex", True

        def execute(self, *a, **kw):
            raw = super().execute(*a, **kw)
            raw.usage = {"cost_usd": 0.42, "cost_basis": "measured", "basis": "vendor usage"}
            return raw

    task = _task(schema_version=3, data_class="public")
    system = _system(schema_version=3, label="App (CLI)", target="vendor")
    rec = run_live(task, find_rubric(task, DIRS), system, PaidMock(), task.run.eligible_tiers[0], 1, tmp_path / "runs",
                   ROOT / "tasks", allow_draft=True)
    assert rec.cost.basis == "measured" and rec.cost.usd == pytest.approx(0.42) and rec.profile == "lean"
    [entry] = get_meter().ledger.entries()
    assert entry.run_id == rec.run_id
    stored = json.loads((tmp_path / "runs" / rec.run_id / "run.json").read_text())
    assert stored["cost"]["usd"] == pytest.approx(0.42) and stored["profile"] == "lean"
