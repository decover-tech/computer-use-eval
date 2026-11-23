"""Reference systems through their APIs, and the head-to-head report."""
from pathlib import Path

import pytest

from harness import meter
from harness.adapters import api_reference
from harness.analysis import compare
from harness.models import RunSpec, Scope, SystemManifest, Task


@pytest.fixture(autouse=True)
def _run_budget(fake_keys):
    """Reference systems call models with server-side tools, so they only run inside a run budget."""
    with meter.get_meter().run(15, system_id="ref"):
        yield


def _task(**kw):
    base = dict(id="X1", persona="Legal", type="C", brief="b", prompt="What is the rule?",
                run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}))
    base.update(kw)
    return Task(**base)


def _system(adapter, **args):
    return SystemManifest(id="ref", display_name="Ref", surface="api", mode="adapter", adapter=adapter, adapter_args=args)


def test_claude_resumes_a_paused_turn_and_lists_what_it_cited(tmp_path, monkeypatch):
    replies = [
        {"stop_reason": "pause_turn", "content": [{"type": "server_tool_use", "name": "web_search"}],
         "usage": {"input_tokens": 1000, "output_tokens": 10, "server_tool_use": {"web_search_requests": 2}}},
        {"stop_reason": "end_turn", "content": [
            {"type": "text", "text": "Six years.", "citations": [{"url": "https://law.example/213"}]},
            {"type": "text", "text": " Tolled for infancy.", "citations": [{"url": "https://law.example/208"}, {"url": "https://law.example/213"}]},
        ], "usage": {"input_tokens": 2000, "output_tokens": 100}},
    ]
    sent = []

    def post(url, headers, body, timeout, secret):
        sent.append(body)
        return replies[len(sent) - 1]

    monkeypatch.setattr(meter, "_post", post)
    result = api_reference.ClaudeApiAdapter().execute(_task(), _system("claude_api", model="claude-opus-5-5"), tmp_path, 60, tmp_path / "raw", "q")
    assert result.state == "completed"
    assert result.final_message.startswith("Six years. [1] Tolled for infancy. [2] [1]")
    assert "- [1] https://law.example/213" in result.final_message and "- [2] https://law.example/208" in result.final_message
    # The second call carries the paused turn's content back.
    assert sent[1]["messages"][1]["role"] == "assistant"
    assert result.usage["searches"] == 2 and result.usage["cost_usd"] == round((3000 * 4 + 110 * 20) / 1e6 + 0.02, 4)


def test_claude_lists_the_pages_it_read_when_its_text_carries_no_citations(tmp_path, monkeypatch):
    sent = []

    def post(url, headers, body, timeout, secret):
        sent.append(body)
        return {"stop_reason": "end_turn", "usage": {}, "content": [
            {"type": "web_fetch_tool_result", "content": {"type": "web_fetch_result", "url": "https://leg.example/1798"}},
            {"type": "text", "text": "The threshold is $26.6M."}]}

    monkeypatch.setattr(meter, "_post", post)
    result = api_reference.ClaudeApiAdapter().execute(_task(), _system("claude_api"), tmp_path, 60, tmp_path / "raw", "q")
    assert "- [1] https://leg.example/1798" in result.final_message
    assert "Cite the sources you rely on" in sent[0]["system"]
    assert sent[0]["context_management"]["edits"][0]["type"] == "compact_20260112"


def test_perplexity_drops_its_reasoning_and_numbers_its_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(meter, "_post", lambda *a, **k: {
        "choices": [{"message": {"content": "<think>plan</think>The rate is 4% [1]."}}],
        "citations": ["https://fed.example/a"], "usage": {"cost": 0.42, "prompt_tokens": 50, "completion_tokens": 900}})
    result = api_reference.OpenRouterResearchAdapter().execute(_task(), _system("openrouter_research"), tmp_path, 60, tmp_path / "raw", "q")
    assert result.final_message.startswith("The rate is 4% [1].") and "<think>" not in result.final_message
    assert "- [1] https://fed.example/a" in result.final_message and result.usage["cost_usd"] == 0.42


def test_gpt_counts_its_searches_and_lists_the_pages_it_cited(tmp_path, monkeypatch):
    monkeypatch.setattr(meter, "_post", lambda *a, **k: {
        "output": [{"type": "web_search_call"}, {"type": "web_search_call"},
                   {"type": "message", "content": [{"type": "output_text", "text": "Rate held.",
                    "annotations": [{"type": "url_citation", "url": "https://fed.example/s"}]}]}],
        "usage": {"input_tokens": 1000, "output_tokens": 100}})
    result = api_reference.OpenAIResponsesAdapter().execute(_task(), _system("openai_responses", model="gpt-5.6-sol"), tmp_path, 60, tmp_path / "raw", "q")
    assert result.final_message.startswith("Rate held.") and "- [1] https://fed.example/s" in result.final_message
    assert result.usage["searches"] == 2 and result.usage["cost_usd"] == round((1000 * 4 + 100 * 20) / 1e6 + 0.02, 4)


def test_private_tasks_are_never_sent_to_other_tools(tmp_path, monkeypatch):
    monkeypatch.setattr(meter, "_post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("sent")))
    for task in (_task(scope=Scope(matter_id="m-1")), _task(scope=Scope(fixture_folder="invoices"))):
        for adapter in (api_reference.ClaudeApiAdapter(), api_reference.OpenRouterResearchAdapter(), api_reference.OpenAIResponsesAdapter()):
            assert adapter.execute(task, _system("x"), tmp_path, 60, tmp_path / "raw", "q").state == "unsupported_capability"


def test_tasks_are_grouped_by_use_case():
    assert compare.use_case(_task(scope=Scope(matter_id="m"))) == "Matter documents"
    assert compare.use_case(_task(scope=Scope(fixture_folder="f"))) == "Local folders"
    assert compare.use_case(_task(persona="Sales")) == "Public research"
    assert compare.use_case(_task()) == "Legal research"


def test_the_report_marks_the_best_and_never_scores_a_task_not_run(tmp_path):
    data = {
        "generated": "2026-11-01T00:00:00Z", "systems": ["a", "b"],
        "rows": [{"task": "T1", "use_case": "Legal research", "persona": "Legal", "scores": {"a": 9.1, "b": None},
                  "best": [], "usable": {"a": True, "b": None}, "secs": {"a": 300, "b": None},
                  "cost": {"a": 1.5, "b": None}, "support": {"a": 0.95, "b": None}},
                 {"task": "T2", "use_case": "Public research", "persona": "Sales", "scores": {"a": 8.0, "b": 8.5},
                  "best": ["b"], "usable": {"a": True, "b": False}, "secs": {"a": 200, "b": 100},
                  "cost": {"a": 1.0, "b": 0.5}, "support": {"a": None, "b": None}}],
        "summary": {"Overall": {"a": {"mean": 8.6, "tasks": 2, "usable": 2, "wins": 0, "median_secs": 250, "cost": 2.5},
                                "b": {"mean": 8.5, "tasks": 1, "usable": 0, "wins": 1, "median_secs": 100, "cost": 0.5}}},
        "before": {"system": "a", "cutoff": "2026-10-31T19:00:00+00:00", "scores": {"T1": 6.0}},
    }
    out = compare.write(tmp_path / "c", data, {"a": "Decover", "b": "Claude"})
    md = (out / "compare.md").read_text()
    assert "| T1 | Legal research | 9.1 | — |" in md and "| T2 | Public research | 8.0 | 8.5 ★ |" in md
    assert "| T1 | 6.0 | 9.1 | +3.1 |" in md
    page = (out / "compare.html").read_text()
    assert page.startswith("<!doctype html>") and "<svg" in page and "Decover" in page


def test_one_judge_view_is_its_own_table_when_asked(tmp_path):
    data = {
        "generated": "2026-11-01T00:00:00Z", "systems": ["a", "b"], "common_judge": "google-judge",
        "rows": [{"task": "T1", "use_case": "Legal research", "persona": "Legal", "scores": {"a": 8.0, "b": 7.0},
                  "common": {"a": 7.5, "b": 6.0}, "best": ["a"], "usable": {"a": True, "b": False},
                  "secs": {"a": 300, "b": 60}, "cost": {"a": 1.0, "b": 0.1}, "support": {"a": None, "b": None}}],
        "summary": {"Overall": {"a": {"mean": 8.0, "tasks": 1, "usable": 1, "wins": 1, "median_secs": 300, "cost": 1.0, "common_mean": 7.5},
                                "b": {"mean": 7.0, "tasks": 1, "usable": 0, "wins": 0, "median_secs": 60, "cost": 0.1, "common_mean": 6.0}}},
    }
    md = (compare.write(tmp_path / "c", data, {"a": "Decover", "b": "GPT"}) / "compare.md").read_text()
    assert "## Same judge for every system: google-judge (mean /10)" in md and "| Overall | 7.5 | 6.0 |" in md
