"""M2.5 / M2.5b: the Replit and Perplexity Computer MCP adapters end to end against tests/fakes/mcp.py.

Each system is loaded from its real manifest, pointed at the fake and made fast (short poll interval, small
caps). The sign-in is a sentinel token written to the isolated CUEVAL_HOME, as ``cueval mcp login`` would leave it.
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from fakes.mcp import SENTINEL_TOKEN, FakeMCPServer
from harness.adapters.perplexity_mcp import PerplexityComputerMcpAdapter
from harness.adapters.replit_mcp import STATUS_QUESTION, ReplitMcpAdapter, choose_stack
from harness.mcp_oauth import McpAuth
from harness.models import DataSources, InputFile, RequiredArtifact, RunSpec, SystemManifest, Task, load_system

ROOT = Path(__file__).resolve().parents[1]
FAST = {"poll_interval_s": 0.01, "max_polls": 20, "call_timeout_s": 5, "capture_timeout_s": 5, "page_timeout_s": 5,
        "download_timeout_s": 5}
PROMPT = "Build a tip calculator for restaurant bills"


def system(name: str, fake: FakeMCPServer, *, signed_in: bool = True, **args: object) -> SystemManifest:
    s = load_system(ROOT / "systems" / f"{name}.yaml")
    s = s.model_copy(update={"adapter_args": {**s.adapter_args, **FAST, "server_url": fake.url, **args}})
    if signed_in:
        McpAuth(s.id, fake.url).store.write({"access_token": SENTINEL_TOKEN, "refresh_token": "SENTINEL-REFRESH-unused",
                                             "expires_at": time.time() + 3600, "token_endpoint": "http://127.0.0.1:9/token",
                                             "resource": fake.url, "client_id": "SENTINEL-CLIENT-1"})
    return s


def task(**kw: object) -> Task:
    base = dict(id="X1", persona="Builder", type="C", brief="b", prompt=PROMPT, data_class="public", schema_version=3,
                run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}))
    return Task(**{**base, **kw})


def run(adapter, t: Task, s: SystemManifest, tmp_path: Path, cap_s: float = 30):
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    return adapter.execute(t, s, work, cap_s, tmp_path / "raw", t.prompt)


def calls(tmp_path: Path) -> list[dict]:
    return [json.loads(line) for line in (tmp_path / "raw" / "calls.jsonl").read_text().splitlines()]


def tool_calls(fake: FakeMCPServer) -> list[dict]:
    return [r for r in fake.requests if r["rpc_method"] == "tools/call"]


def assert_token_kept_out(tmp_path: Path, result) -> None:
    files = [p for p in (tmp_path / "raw").rglob("*") if p.is_file()]
    texts = [p.read_bytes().decode("utf-8", "replace") for p in files] + [json.dumps(result.usage, default=str), result.reason,
                                                                          result.final_message or ""]
    assert files and not any(SENTINEL_TOKEN in t or "SENTINEL-REFRESH" in t for t in texts)


# --- Replit ---

def test_replit_builds_publishes_and_captures_the_published_page(tmp_path):
    with FakeMCPServer("replit") as fake:
        s = system("replit-agent", fake)
        assert ReplitMcpAdapter().preflight(s) == []
        result = run(ReplitMcpAdapter(), task(deliverable=["site"]), s, tmp_path)
    assert result.state == "completed" and result.reason == ""
    log = calls(tmp_path)
    assert [c["tool"] for c in log] == ["create_app_from_prompt", *["ask_question"] * 3, "publish_app", *["get_publish_status"] * 3]
    assert log[0]["arguments"] == {"appDescription": PROMPT, "app_stack": "react_website"}
    assert log[1]["arguments"]["question"] == STATUS_QUESTION
    url = result.usage["published_url"]
    assert url.startswith(fake.base + "/apps/") and result.final_message == f"Published app: {url}\n"
    ((page, available),) = result.artifacts
    assert page.name == "site.html" and page.parent == tmp_path / "work" / "exports" and available is not None
    assert b"<title>Build a tip calculator for</title>" in page.read_bytes()
    assert (tmp_path / "raw" / "published.html").read_bytes() == page.read_bytes()
    assert json.loads((tmp_path / "raw" / "published.json").read_text())["status"] == 200
    assert (tmp_path / "raw" / "prompt.txt").read_text() == PROMPT
    u = result.usage
    assert (u["cost_basis"], u["credits"], u["completion_method"], u["build_polls"], u["publish_polls"]) == ("credits", None, "ask_question", 3, 3)
    assert (u["app_stack"], u["app_stack_from"], u["protocol"]) == ("react_website", "deliverable site", "modern 2026-07-28")
    assert (result.pins.app_version, result.pins.plan, result.pins.model_routing) == ("replit-mcp", "Replit Pro (account credits)", [])
    assert [e["tool"] for e in result.events][:2] == ["create_app_from_prompt", "ask_question"]
    assert_token_kept_out(tmp_path, result)


def test_replit_completion_read_from_publish_status_on_a_legacy_streaming_server(tmp_path):
    with FakeMCPServer("replit", eras=("legacy",), stream=True) as fake:
        result = run(ReplitMcpAdapter(), task(deliverable=["app"]), system("replit-agent", fake, completion_method="get_publish_status"), tmp_path)
    assert result.state == "completed" and result.usage["completion_method"] == "get_publish_status"
    assert "ask_question" not in [c["tool"] for c in calls(tmp_path)] and result.usage["protocol"] == "legacy 2025-11-25"
    assert any(r["method"] == "DELETE" for r in fake.requests) and fake.sessions == {}  # the legacy session was ended


@pytest.mark.parametrize("kw,stack", [
    ({"deliverable": ["site"]}, "react_website"), ({"deliverable": ["html"]}, "react_website"),
    ({"deliverable": ["docx"]}, "document"), ({"deliverable": ["text"]}, "document"), ({"deliverable": ["pptx", "text"]}, "slides"),
    ({"deliverable": ["xlsx"]}, "spreadsheet"), ({"deliverable": ["notebook"]}, "data_visualization"),
    ({"required_artifacts": [RequiredArtifact(kind="pptx")]}, "slides"), ({"required_artifacts": [RequiredArtifact(kind="csv")]}, "spreadsheet"),
    ({}, "document"),
])
def test_the_app_stack_follows_the_deliverable(kw, stack):
    assert choose_stack(task(**kw))[0] == stack


def test_a_file_deliverable_is_built_and_captured_then_left_to_the_operator(tmp_path):
    with FakeMCPServer("replit") as fake:
        result = run(ReplitMcpAdapter(), task(deliverable=["docx"]), system("replit-agent", fake), tmp_path)
    assert result.state == "unsupported_capability"
    assert result.reason.startswith(f"operator step needed: export docx from Replit app {result.usage['repl_id']}")
    assert calls(tmp_path)[0]["arguments"]["app_stack"] == "document" and [p.name for p, _ in result.artifacts] == ["site.html"]


def test_inputs_stop_the_run_before_any_credit_is_spent(tmp_path):
    with FakeMCPServer("replit") as fake:
        t = task(deliverable=["site"], data_sources=DataSources(mode="files", files=[InputFile(name="menu.csv")]))
        result = run(ReplitMcpAdapter(), t, system("replit-agent", fake), tmp_path)
    assert result.state == "unsupported_capability" and result.reason.startswith("operator step needed:") and "menu.csv" in result.reason
    assert fake.requests == []


def test_agent_still_building_at_the_poll_budget_is_timed_out(tmp_path):
    with FakeMCPServer("replit", polls=50) as fake:
        result = run(ReplitMcpAdapter(), task(), system("replit-agent", fake, max_polls=3), tmp_path)
    assert result.state == "timed_out" and "still building" in result.reason and result.usage["build_polls"] == 3
    assert "publish_app" not in [c["tool"] for c in calls(tmp_path)] and result.final_message is None and result.artifacts == []


def test_a_slow_server_is_cut_at_the_cap(tmp_path):
    with FakeMCPServer("replit", mode="slow", slow_s=3.0) as fake:
        t0 = time.monotonic()
        result = run(ReplitMcpAdapter(), task(), system("replit-agent", fake), tmp_path, cap_s=0.5)
        assert time.monotonic() - t0 < 2.5
    assert result.state == "timed_out" and "cap" in result.reason


@pytest.mark.parametrize("mode,state,text", [("error", "product_error", "failed to run create_app_from_prompt"),
                                             ("drop", "product_error", "create_app_from_prompt"),
                                             ("unauthorized", "evaluator_invalid", "cueval mcp login --system replit-agent")])
def test_replit_failures_map_to_terminal_states(tmp_path, mode, state, text):
    with FakeMCPServer("replit", mode=mode) as fake:
        result = run(ReplitMcpAdapter(), task(), system("replit-agent", fake), tmp_path)
    assert result.state == state and text in result.reason and result.final_message is None
    assert_token_kept_out(tmp_path, result)


def test_no_sign_in_is_an_evaluator_fault_found_by_preflight(tmp_path):
    with FakeMCPServer("replit") as fake:
        s = system("replit-agent", fake, signed_in=False)
        assert ReplitMcpAdapter().preflight(s) == [f"not signed in to {fake.url}: a person signs in once (`cueval mcp login --system replit-agent`)"]
        result = run(ReplitMcpAdapter(), task(), s, tmp_path)
    assert result.state == "evaluator_invalid" and "not signed in" in result.reason and tool_calls(fake) == []


# --- Perplexity Computer probe ---

def test_computer_times_out_then_is_polled_to_completion_with_sources_and_assets(tmp_path):
    with FakeMCPServer("perplexity", polls=2) as fake:
        s = system("perplexity-computer-mcp", fake)
        assert PerplexityComputerMcpAdapter().preflight(s) == []
        result = run(PerplexityComputerMcpAdapter(), task(prompt="Who regulates X?"), s, tmp_path)
    assert result.state == "completed" and result.reason == ""
    log = calls(tmp_path)
    assert [c["tool"] for c in log] == ["models_list", "call_perplexity_computer", *["read_thread"] * 3, "list_thread_assets",
                                        "create_asset_download"]
    assert log[1]["arguments"] == {"message": "Who regulates X?", "mode": "standard"}  # a mode, never with a model
    assert log[1]["payload"]["event"] == "timeout"
    answer, sources = result.final_message.split("\n\n## Sources\n")
    assert answer.startswith("Answer to: Who regulates X?") and "[1]" in answer
    assert sources == f"1. [Fake source 1]({fake.base}/sources/1)\n2. [Fake source 2]({fake.base}/sources/2)\n"
    ((report, available),) = result.artifacts
    assert report.name == "report.md" and report.read_text().startswith("Answer to: Who regulates X?") and available.year == 2026
    (asset,) = json.loads((tmp_path / "raw" / "assets.json").read_text())
    assert asset["saved_as"] == "report.md" and asset["bytes"] == report.stat().st_size
    raw = [f.read_text() for f in (tmp_path / "raw").iterdir()]
    assert not any("/downloads/" in text for text in raw)  # the short-lived signed link is never kept
    u = result.usage
    assert (u["cost_basis"], u["credits"], u["mode"], u["reads"], u["task_status"], u["sources"], u["assets"]) == (
        "credits", None, "standard", 3, "completed", 2, 1)
    assert u["mode_routes_to"] == {"mode": "standard", "model": "fake-fast-1", "effort": "low"}
    p = result.pins
    assert (p.app_version, p.model_routing, p.effort, p.plan) == ("perplexity-computer-mcp", ["fake-fast-1"], "mode standard",
                                                                   "Perplexity plan with Computer (account credits)")
    downloads = [r for r in fake.requests if r["path"].startswith("/downloads/")]
    assert downloads and "authorization" not in downloads[0]["headers"]  # the MCP token never goes to a download link
    assert_token_kept_out(tmp_path, result)


def test_a_quick_task_completes_inside_the_call_in_the_chosen_mode(tmp_path):
    with FakeMCPServer("perplexity", polls=0, eras=("legacy",)) as fake:
        result = run(PerplexityComputerMcpAdapter(), task(), system("perplexity-computer-mcp", fake, mode="high"), tmp_path)
    assert result.state == "completed" and "read_thread" not in [c["tool"] for c in calls(tmp_path)]
    assert calls(tmp_path)[1]["arguments"] == {"message": PROMPT, "mode": "high"}
    assert result.pins.model_routing == ["fake-frontier-1"] and "## Sources\n1. [Fake source 1]" in result.final_message


def test_computer_still_working_at_the_cap_is_captured_and_cancelled(tmp_path):
    with FakeMCPServer("perplexity", polls=1000) as fake:
        result = run(PerplexityComputerMcpAdapter(), task(), system("perplexity-computer-mcp", fake, max_polls=3), tmp_path)
        (thread,) = fake.personality.threads.values()
    assert result.state == "timed_out" and "cancelled" in result.reason and thread.task_status == "cancelled"
    log = calls(tmp_path)
    assert [c["tool"] for c in log][1:] == ["call_perplexity_computer", *["read_thread"] * 3, "cancel_task", "list_thread_assets"]
    # the last read before the cap is the visible draft, stamped when it was seen (before the cancel)
    assert result.final_message.startswith("Working…\n\n## Sources\n1. ") and result.final_message_utc < result.end_utc
    assert result.usage["cancelled_at_cap"] is True and result.usage["reads"] == 3
    assert result.artifacts == [] and json.loads((tmp_path / "raw" / "assets.json").read_text()) == []


@pytest.mark.parametrize("mode,state,text", [("error", "product_error", "failed to run call_perplexity_computer"),
                                             ("unauthorized", "evaluator_invalid", "cueval mcp login --system perplexity-computer-mcp")])
def test_computer_failures_map_to_terminal_states(tmp_path, mode, state, text):
    with FakeMCPServer("perplexity", mode=mode) as fake:
        result = run(PerplexityComputerMcpAdapter(), task(), system("perplexity-computer-mcp", fake), tmp_path)
    assert result.state == state and text in result.reason and result.final_message is None
    assert_token_kept_out(tmp_path, result)


def test_computer_preflight_refuses_an_unknown_mode_or_a_model():
    with FakeMCPServer("perplexity") as fake:
        problems = PerplexityComputerMcpAdapter().preflight(system("perplexity-computer-mcp", fake, mode="turbo", model="fake-fast-1"))
    assert problems == ["mode 'turbo' is not one of light, standard, high, ultra",
                        "adapter_args.model is not sent: Computer takes a mode or a model, and this probe sends the mode"]


def test_a_published_page_that_answers_an_error_is_not_saved_as_the_app(tmp_path):
    from harness.adapters.replit_mcp import capture_page

    class NotFound(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(404)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Not found</h1>")

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), NotFound)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (tmp_path / "raw").mkdir()
    try:
        page, note = capture_page(f"http://127.0.0.1:{server.server_address[1]}/app", tmp_path / "work", tmp_path / "raw", {})
    finally:
        server.shutdown()
    assert page is None and "HTTP 404" in note
    assert not (tmp_path / "raw" / "published.html").exists() and not (tmp_path / "work" / "exports").exists()
    assert json.loads((tmp_path / "raw" / "published.json").read_text())["status"] == 404
