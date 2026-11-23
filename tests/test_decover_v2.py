"""M2.2: decover-computer-web / -desktop against the Decover fake: surfaces, busy retries, the per-run cap,
measured cost and pins. Offline and free."""
import json

import pytest

from fakes.decover import CALL_USAGE, MODEL, FakeDecover
from harness.adapters import decover_api
from harness.adapters.decover_api import DecoverApiAdapter, RemoteSession, Session
from harness.meter import get_meter
from harness.models import Clarification, RunSpec, Scope, SystemManifest, Task
from harness.targets import WEB_FEATURES

TOKEN = "SENTINEL-TOKEN-decover"


@pytest.fixture
def fake():
    with FakeDecover() as f:
        yield f


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(decover_api, "USAGE_POLL_S", 0.05)
    monkeypatch.setattr(decover_api, "BUSY_WAIT_MAX_S", 0.01)
    monkeypatch.setattr(decover_api, "RECONNECT_PAUSE_S", 0.01)


def _task(goal="What is the limitation period for a contract claim in New York?", **kw):
    base = dict(id="X1", persona="Legal", type="C", brief="b", prompt=goal, data_class="public", schema_version=3,
                run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}))
    return Task(**{**base, **kw})


def _system(fake, surface="web", **kw):
    base = dict(id=f"decover-computer-{surface}", display_name="Decover", surface="computer", mode="adapter",
                adapter="decover_api", schema_version=3, label="Decover", target="local",
                surface_kind="computer_web" if surface == "web" else "computer_desktop",
                settings_expected={"models": [MODEL, "anthropic/claude-haiku-5.5", "openai/gpt-4.1-mini"]},
                adapter_args={"api_origin": fake.base, "effort": "auto"})
    return SystemManifest(**{**base, **kw})


def _adapter(fake) -> DecoverApiAdapter:
    a = DecoverApiAdapter()
    s = Session(fake.base)
    s.access, s.expires_at = TOKEN, float("inf")  # signed in (sign-in itself is tested in test_targets.py)
    a.session = s
    return a


def _run(fake, tmp_path, task, system, cap=20.0):
    with get_meter().run(cap, system_id=system.id):
        return _adapter(fake).execute(task, system, tmp_path / "work", 60, tmp_path / "raw", task.prompt)


def _posts(fake, path="/runs"):
    return [r for r in fake.requests if r["method"] == "POST" and r["path"].endswith(path)]


def test_a_web_run_sends_exactly_the_web_features_and_no_local_sources(fake, tmp_path):
    result = _run(fake, tmp_path, _task(scope=Scope(matter_id="m-eval")), _system(fake))
    assert result.state == "completed" and "[W1]" in result.final_message
    [create] = _posts(fake)
    assert create["body"]["client_features"] == list(WEB_FEATURES)
    assert create["body"]["sources"] == [] and create["body"]["matter_id"] == "m-eval"


def test_a_web_run_refuses_a_local_folder_without_calling_decover(fake, tmp_path):
    result = _run(fake, tmp_path, _task(scope=Scope(fixture_folder="invoices")), _system(fake))
    assert result.state == "unsupported_capability" and not _posts(fake)


def test_a_desktop_run_keeps_the_device_features(fake, tmp_path):
    _run(fake, tmp_path, _task(), _system(fake, surface="desktop"))
    features = _posts(fake)[0]["body"]["client_features"]
    assert "device.local.read_many@1" in features and "device.compute@1" not in features


def test_a_busy_server_is_retried_with_its_retry_after(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:busy_503]] What is the rule?"), _system(fake))
    assert result.state == "completed" and len(_posts(fake)) == fake.busy_attempts + 1


def test_too_many_active_runs_is_retried_then_reported(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:too_many_runs]] What is the rule?"), _system(fake))
    assert result.state == "product_error" and "429" in result.reason
    assert len(_posts(fake)) == decover_api.BUSY_RETRIES + 1


def test_a_run_that_crosses_its_cap_is_cancelled_and_ends_budget_exhausted(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:over_budget]] Research everything."), _system(fake), cap=2.0)
    assert result.state == "budget_exhausted" and "per-run cap ($2.00)" in result.reason
    assert _posts(fake, "/cancel"), "the run was not cancelled"
    # The only text streamed before the cap was narration the run reset, so nothing was visible to capture.
    assert result.final_message is None


def test_a_v2_run_records_billed_cost_and_pins(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:no_search]] What is the rule?"), _system(fake))
    run = json.loads((tmp_path / "raw" / "run.json").read_text())["run"]
    billed = run["checkpoint"]["usageTotals"]["costUsd"]
    assert result.usage["cost_basis"] == "measured" and result.usage["cost_usd"] == round(billed, 4)
    assert result.usage["estimated_usd"] is not None and (tmp_path / "raw" / "usage.json").exists()
    pins = result.pins
    assert pins.origin == fake.base and pins.client_features == list(WEB_FEATURES)
    assert MODEL in pins.model_routing and pins.skills_catalog_version and pins.computer_skills_catalogue
    assert pins.index_type == "opensearch" and pins.effort == "auto" and pins.effort_observed


def test_a_question_is_answered_from_the_task_script(fake, tmp_path):
    task = _task("[[fake:question]] Draft the clause.", clarifications=[Clarification(trigger="", reply="Use New York law.")])
    result = _run(fake, tmp_path, task, _system(fake))
    assert result.state == "completed" and [i.kind for i in result.interventions] == ["scripted_reply"]
    assert _posts(fake, "/answer")[0]["body"]["text"] == "Use New York law."


def test_a_dropped_stream_is_resumed_without_losing_the_answer(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:drop]] What is the rule?"), _system(fake))
    assert result.state == "completed" and "[W1]" in result.final_message
    resumed = [r for r in fake.requests if r["path"].endswith("/events") and r["headers"].get("last-event-id")]
    assert resumed


def test_remote_desktop_is_local_only_and_remote_needs_a_sign_in(fake):
    system = _system(fake, surface="desktop", target="stage")
    problems = DecoverApiAdapter().preflight(system)
    assert any("local only until R-8" in p for p in problems) and any("cueval decover login --target stage" in p for p in problems)


class _Auth:
    origin = "http://127.0.0.1:1"

    def access_token(self):
        return TOKEN


def test_a_remote_session_sends_the_eval_token_and_never_retries_a_401():
    s = RemoteSession(_Auth())
    assert s.headers() == {"Authorization": f"Bearer {TOKEN}", "X-Decover-Client": "decover-computer/eval"}
    assert s.api.endswith("/master/api/v1/plugins/computer") and s.refresh_token == ""


def test_billed_cost_per_call_matches_the_fake_ledger(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:no_search]] What is the rule?"), _system(fake))
    calls = result.usage["usage_route"]["modelCalls"]
    assert result.usage["cost_usd"] == round(CALL_USAGE["costUsd"] * calls, 4)


def test_searches_are_added_to_the_billed_cost_because_parallel_bills_outside_openrouter(fake, tmp_path):
    result = _run(fake, tmp_path, _task(), _system(fake))
    searches, per_search = result.usage["usage_route"]["searches"], get_meter().prices.external["parallel_search"]
    assert searches == 1 and result.usage["cost_basis"] == "estimated"
    assert result.usage["cost_usd"] == round(result.usage["billed_usd"] + searches * per_search, 4)
    assert "1 Parallel searches" in result.usage["basis"]


def test_the_skills_catalogue_pin_is_compact():
    pin = decover_api.catalogue_pin({"version": "2026.11.22", "options": [{"id": "draft_memo", "version": 1},
                                                                          {"id": "compare", "version": 3}]})
    assert pin == "2026.11.22: compare@3,draft_memo@1"


def test_a_run_whose_following_fails_is_cancelled_before_the_error_propagates(fake, tmp_path):
    adapter = _adapter(fake)

    def broken(*a, **kw):
        raise RuntimeError("parser bug")

    adapter.session.events = broken
    with pytest.raises(RuntimeError, match="parser bug"):
        with get_meter().run(20, system_id="decover-computer-web"):
            adapter.execute(_task(), _system(fake), tmp_path / "work", 60, tmp_path / "raw", _task().prompt)
    assert _posts(fake, "/cancel"), "the paid run was left running"
