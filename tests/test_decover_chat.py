"""M2.3: decover-chat against the Decover fake: matter, events, drops, the cap, errors and the usage gate."""
import json

import pytest

from fakes.decover import CHAT_FINAL, NARRATION, WEB_URL, FakeDecover
from harness.adapters import decover_chat
from harness.adapters.decover_api import Session
from harness.adapters.decover_chat import ChatTurn, DecoverChatAdapter
from harness.models import RunSpec, Scope, SystemManifest, Task

TOKEN = "SENTINEL-TOKEN-chat"


@pytest.fixture
def fake():
    with FakeDecover() as f:
        yield f


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(decover_chat, "REATTACH_PAUSE_S", 0.01)


def _task(query="What is the limitation period for a contract claim in New York?", **kw):
    base = dict(id="X1", persona="Legal", type="C", brief="b", prompt=query, data_class="public", schema_version=3,
                run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}))
    return Task(**{**base, **kw})


def _system(fake, **args):
    return SystemManifest(id="decover-chat", display_name="Decover chat", surface="chat", mode="adapter",
                          adapter="decover_chat", schema_version=3, label="Decover", target="local", surface_kind="chat",
                          adapter_args={"api_origin": fake.base, "matter_id": "m-eval-web", "effort": "high", **args})


def _run(fake, tmp_path, task, system=None, cap_s=60):
    a = DecoverChatAdapter()
    s = Session(fake.base)
    s.access, s.expires_at = TOKEN, float("inf")
    a.session = s
    return a.execute(task, system or _system(fake), tmp_path / "work", cap_s, tmp_path / "raw", task.prompt)


def _stream_posts(fake):
    return [r for r in fake.requests if r["method"] == "POST" and r["path"].endswith("/agent/stream")]


def test_a_turn_sends_the_web_composer_body_with_a_matter_and_returns_the_final_answer(fake, tmp_path):
    result = _run(fake, tmp_path, _task())
    assert result.state == "completed"
    [post] = _stream_posts(fake)
    assert post["query"]["matterId"] == "m-eval-web"
    assert post["body"] == {"query": _task().prompt, "effort": "high", "web_search": True}
    assert result.final_message.startswith(CHAT_FINAL.rstrip()) and NARRATION not in result.final_message
    assert f"— {WEB_URL}" in result.final_message  # sources listed with their links
    assert json.loads((tmp_path / "raw" / "messages.json").read_text())["messages"]
    # context_usage is the context window, never billing: the cost is the plan's per-turn estimate, labelled so.
    assert result.usage["cost_basis"] == "estimated" and result.usage["cost_usd"] == 1.0 and "R-2" in result.usage["basis"]
    assert result.usage["context_usage"]["limit"] == 200000


def test_a_task_matter_is_used_before_the_eval_matter(fake, tmp_path):
    _run(fake, tmp_path, _task(scope=Scope(matter_id="m-task")))
    assert _stream_posts(fake)[0]["query"]["matterId"] == "m-task"


def test_no_matter_is_an_evaluator_fault_not_a_product_failure(fake, tmp_path):
    system = _system(fake)
    system.adapter_args.pop("matter_id")
    system.adapter_args["target"] = "nowhere"
    result = _run(fake, tmp_path, _task(), system)
    assert result.state == "evaluator_invalid" and not _stream_posts(fake)


def test_a_dropped_stream_is_reattached_and_the_answer_is_complete(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:drop]] What is the rule?"))
    assert result.state == "completed" and result.usage["reattached"] == 1
    reattach = [r for r in fake.requests if "/agent/tasks/" in r["path"]]
    assert reattach and reattach[0]["headers"].get("last-event-id")
    assert result.final_message.startswith(CHAT_FINAL.rstrip())


def test_the_cap_captures_the_visible_draft_and_cancels(fake, tmp_path):
    fake.slow_gap_s = 0.6  # events at 0, 0.6, 1.2 s: the 1 s cap falls before any text streams
    result = _run(fake, tmp_path, _task("[[fake:slow]] What is the rule?"), cap_s=1)
    assert result.state == "timed_out"
    assert [r for r in fake.requests if r["path"].endswith("/cancel")]
    assert result.final_message is None


def test_an_error_event_is_a_product_error(fake, tmp_path):
    result = _run(fake, tmp_path, _task("[[fake:error]] What is the rule?"))
    assert result.state == "product_error" and result.reason


@pytest.mark.parametrize("mode", ["usage_gate", "usage_gate_429"])
def test_the_usage_gate_is_a_budget_stop(fake, tmp_path, mode):
    result = _run(fake, tmp_path, _task(f"[[fake:{mode}]] What is the rule?"))
    assert result.state == "budget_exhausted"


def test_a_local_folder_task_is_unsupported_in_chat(fake, tmp_path):
    result = _run(fake, tmp_path, _task(scope=Scope(fixture_folder="invoices")))
    assert result.state == "unsupported_capability" and not _stream_posts(fake)


def test_narration_superseded_by_a_note_is_not_part_of_the_draft():
    turn = ChatTurn(0.0)
    turn.apply("content_delta", json.dumps({"data": "Let me look. ", "segment": 0}), "1-0")
    turn.apply("activity", json.dumps({"data": json.dumps({"kind": "note", "supersedes_segment": 0})}), "2-0")
    turn.apply("content_delta", json.dumps({"data": "Six years.", "segment": 1}), "3-0")
    assert turn.visible_draft() == "Six years." and turn.cursor == "3-0"
    turn.apply("close", json.dumps({"status": "completed"}), None)
    assert turn.closed and turn.close_status == "completed"


def test_v2_turns_record_pins(fake, tmp_path):
    result = _run(fake, tmp_path, _task())
    assert result.pins.origin == fake.base and result.pins.skills_catalog_version
    assert result.pins.model_routing == ["anthropic/claude-opus-5.5"] and result.pins.effort == "high"
