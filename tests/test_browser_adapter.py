import functools
import http.server
import json
import threading
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")

from harness import runner
from harness.adapters.browser import BrowserAdapter, storage_path
from harness.models import Clarification, InputFile, SystemManifest
from cueval_helpers import research_rubric

FIX = Path(__file__).parent / "fixtures" / "fake_chat"

SELECTORS = {
    "prompt_input": "#prompt", "submit": "#send", "file_input": "#file", "upload_done": "#uploaded", "busy": ".busy", "stop": "#stop",
    "final_message": "#thread .msg.assistant", "awaiting_input": ".awaiting", "sources_toggle": "#sources-toggle",
    "sources_panel": "#sources", "download_links": ["a.dl"],
}


@pytest.fixture(scope="module")
def server():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(FIX))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _find_channel():
    """Bundled Chromium if its build matches this Playwright, else the installed Chrome app."""
    errors = []
    for channel in (None, "chrome"):
        try:
            with pw.sync_playwright() as p:
                p.chromium.launch(headless=True, channel=channel).close()
            return channel, None
        except Exception as e:
            errors.append(str(e).splitlines()[0])
    return None, "; ".join(errors)


CHANNEL, CHANNEL_ERROR = _find_channel()
pytestmark = [pytest.mark.browser, pytest.mark.skipif(CHANNEL_ERROR is not None, reason=f"no launchable browser: {CHANNEL_ERROR}")]


def login_state(tmp_path, authed=True):
    p = tmp_path / "state.json"
    cookies = [{"name": "session", "value": "ok", "domain": "127.0.0.1", "path": "/", "expires": -1, "httpOnly": False, "secure": False, "sameSite": "Lax"}] if authed else []
    p.write_text(json.dumps({"cookies": cookies, "origins": []}))
    return str(p)


def system(server, tmp_path, query="", authed=True, **browser):
    cfg = {"start_url": f"{server}/chat.html?{query}", "storage_state": login_state(tmp_path, authed), "headless": True,
           "channel": CHANNEL, "poll_s": 0.2, "settle_s": 0.6, "setup_timeout_s": 5, "cancel_wait_s": 3, "selectors": dict(SELECTORS),
           "limit_patterns": ["usage limit"], **browser}
    return SystemManifest(id="fake", display_name="Fake", surface="fake", mode="adapter", adapter="browser", model_routing="fake-1",
                          verified=True, adapter_args={"browser": cfg})


def run(task, s, tmp_path, cap_s=20, prompt="Line one\n\nLine two with ünïcode"):
    w = tmp_path / "w"
    w.mkdir(exist_ok=True)
    return BrowserAdapter().execute(task, s, w, cap_s, tmp_path / "raw", prompt)


def test_completed_run_captures_message_sources_artifact_and_exact_prompt(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, "total=1200&files=1"), tmp_path)
    assert r.state == "completed" and not r.deviations
    assert "Answer to: Line one" in r.final_message and r.final_message.rstrip().endswith("[1]")
    assert "https://example.org/panel-only" in r.extra_sources_text and "https://example.org/inline-cite" in r.extra_sources_text
    assert [p.name for p, _ in r.artifacts] == ["report.md"] and r.artifacts[0][0].read_text().startswith("# report")
    assert r.artifacts[0][1] <= r.end_utc and r.submit_utc < r.end_utc and r.setup_seconds > 0
    assert (tmp_path / "raw/cutoff.png").exists() and (tmp_path / "raw/trace.zip").exists() and (tmp_path / "raw/final_message.html").exists()
    assert r.events and r.usage["ui"] == "playwright"


def test_cap_captures_partial_message_before_requesting_cancellation(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, "total=20000"), tmp_path, cap_s=3)
    assert r.state == "timed_out" and 0 < len(r.final_message) < 150
    assert any(i.kind == "cancel_requested" for i in r.interventions) and r.usage["cancel_effective"] is True
    assert "Done ." not in r.final_message


def test_artifact_first_seen_after_cutoff_is_not_graded(tasks, tmp_path, server):
    s = system(server, tmp_path, "total=6000&files=1")  # link appears at ~3s, cap is 2s
    r = run(tasks["L1"], s, tmp_path, cap_s=2)
    assert r.state == "timed_out" and r.artifacts == []


def test_usage_limit_text_is_budget_exhausted(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, "limit=1"), tmp_path)
    assert r.state == "budget_exhausted" and "usage limit" in r.reason


def test_expired_login_is_evaluator_invalid_with_screenshot(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, authed=False), tmp_path)
    assert r.state == "evaluator_invalid" and "session expired" in r.reason and (tmp_path / "raw/setup_failure.png").exists()
    assert r.final_message is None


def test_stale_selector_is_evaluator_invalid_not_a_product_failure(tasks, tmp_path, server):
    s = system(server, tmp_path)
    s.adapter_args["browser"]["selectors"]["prompt_input"] = "#renamed-input"
    assert run(tasks["L1"], s, tmp_path).state == "evaluator_invalid"


def test_prompt_that_does_not_read_back_exactly_is_refused(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, "mod=collapse"), tmp_path)
    assert r.state == "evaluator_invalid" and "byte-exact" in r.reason and (tmp_path / "raw/prompt_readback.txt").exists()
    lenient = run(tasks["L1"], system(server, tmp_path, "mod=collapse", strict_prompt=False), tmp_path)
    assert lenient.state == "completed" and any("byte-exact" in d for d in lenient.deviations)


def test_optional_clarification_gets_the_single_scripted_reply_and_is_logged(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, "ask=1&total=800"), tmp_path)
    assert r.state == "completed" and [i.kind for i in r.interventions] == ["clarification_reply"]
    assert r.interventions[0].text.startswith("Use the assumptions stated in the task") and r.interventions[0].delay_s < 60
    assert r.final_message.startswith("Answer to: Use the assumptions")  # the reply was what got answered


def test_essential_fact_reply_comes_only_from_the_sealed_script(tasks, tmp_path, server):
    t = tasks["L1"].model_copy(update={"clarifications": [Clarification(trigger="which region", reply="Use the EU region.")]})
    r = run(t, system(server, tmp_path, "ask=1&total=800"), tmp_path)
    assert r.interventions[0].text == "Use the EU region."


def test_input_files_are_uploaded_before_the_clock(tasks, tmp_path, server):
    t = tasks["F3"].model_copy(deep=True)
    t.data_sources.files = [InputFile(name="a.csv")]
    (tmp_path / "w").mkdir()
    (tmp_path / "w" / "a.csv").write_text("x,y\n1,2\n")
    r = run(t, system(server, tmp_path, "total=600"), tmp_path)
    assert r.state == "completed" and "Files: a.csv" in r.final_message  # the product received the upload
    assert r.setup_seconds > 0 and not any(e["t"] < 0 for e in r.events)  # upload happened before the clock started
    t2 = t.model_copy(deep=True)
    s = system(server, tmp_path, "total=600")
    s.adapter_args["browser"]["selectors"].pop("file_input")
    assert run(t2, s, tmp_path).state == "evaluator_invalid"


def test_preflight_lists_what_is_missing(tmp_path):
    s = SystemManifest(id="p", display_name="P", surface="s", mode="adapter", adapter="browser",
                       adapter_args={"browser": {"start_url": "SET_ME", "selectors": {"prompt_input": "SET_ME"}}})
    msgs = " | ".join(BrowserAdapter().preflight(s))
    assert "start_url" in msgs and "selectors.prompt_input" in msgs and "selectors.submit" in msgs and "browser-login" in msgs


def test_check_live_flags_selectors_that_match_nothing(tmp_path, server):
    s = system(server, tmp_path)
    s.adapter_args["browser"]["selectors"]["submit"] = "#nope"
    assert any("submit" in p for p in BrowserAdapter().check_live(s))
    assert BrowserAdapter().check_live(system(server, tmp_path)) == []


def test_through_the_run_protocol_builds_a_bundle_with_downloaded_artifact(tasks, tmp_path, server):
    s = system(server, tmp_path, "total=1000&files=1")
    rec = runner.run_live(tasks["L1"], research_rubric(), s, BrowserAdapter(), "standard", 1, tmp_path / "runs", tmp_path,
                          allow_draft=True)
    d = tmp_path / "runs" / rec.run_id
    assert rec.terminal_state == "completed" and rec.final_message_available
    assert [a.path for a in rec.artifacts] == ["bundle/artifacts/report.md"] and rec.artifacts[0].graded
    ids = {x["identifier"] for x in json.loads((d / "bundle/sources.json").read_text())}
    assert {"https://example.org/s1", "https://example.org/panel-only", "https://example.org/inline-cite"} <= ids
    assert (d / "raw/prompt.txt").read_text() == tasks["L1"].prompt


# ---------- sign-in before the first run ----------
def signin_system(server, tmp_path, **kw):
    s = system(server, tmp_path, login_headless=True, login_timeout_s=kw.pop("login_timeout_s", 8), **kw)
    s.adapter_args["browser"]["storage_state"] = str(tmp_path / "auth" / "fake.json")  # nothing saved yet
    return s


def test_prepare_opens_a_browser_when_there_is_no_saved_session_then_saves_it(tasks, tmp_path, server):
    s = signin_system(server, tmp_path)
    ad = BrowserAdapter()
    assert not storage_path(s).exists()
    calls = []
    ad.prepare(s, interactive=True, login_hook=lambda page: (calls.append(page.url), page.click("#login-btn")))
    sp = storage_path(s)
    assert len(calls) == 1 and sp.exists() and (sp.stat().st_mode & 0o777) == 0o600
    state = json.loads(sp.read_text())
    assert [c["name"] for c in state["cookies"]] == ["session"] and "password" not in sp.read_text().lower()
    assert ad.session_valid(s)
    r = run(tasks["L1"], s, tmp_path, cap_s=20)  # the saved session is good enough to run
    assert r.state == "completed"


def test_prepare_reuses_a_valid_session_without_opening_a_login(tmp_path, server):
    s = system(server, tmp_path)
    BrowserAdapter().prepare(s, interactive=True, login_hook=lambda page: pytest.fail("login must not open when the session is valid"))


def test_prepare_re_logs_in_when_the_saved_session_has_expired(tmp_path, server):
    s = system(server, tmp_path, authed=False)  # a state file exists but holds no session cookie
    called = []
    BrowserAdapter().prepare(s, interactive=True, login_hook=lambda page: (called.append(1), page.click("#login-btn")))
    assert called == [1] and BrowserAdapter().session_valid(s)


def test_unattended_mode_fails_instead_of_opening_a_browser(tmp_path, server):
    s = signin_system(server, tmp_path)
    with pytest.raises(RuntimeError, match="no valid saved login"):
        BrowserAdapter().prepare(s, interactive=False, login_hook=lambda page: pytest.fail("must not open"))


def test_login_times_out_if_nobody_signs_in(tmp_path, server):
    s = signin_system(server, tmp_path, login_timeout_s=2)
    with pytest.raises(RuntimeError, match="timed out"):
        BrowserAdapter().prepare(s, interactive=True, login_hook=lambda page: None)
    assert not storage_path(s).exists()  # nothing is saved for a failed sign-in


def test_prepare_refuses_an_unconfigured_system(tmp_path):
    s = SystemManifest(id="p", display_name="P", surface="s", mode="adapter", adapter="browser",
                       adapter_args={"browser": {"start_url": "SET_ME", "selectors": {}}})
    with pytest.raises(RuntimeError, match="not configured"):
        BrowserAdapter().prepare(s)


def test_markdown_capture_keeps_citation_links_and_mode_steps_are_clicked_first(tasks, tmp_path, server):
    r = run(tasks["L1"], system(server, tmp_path, "total=600", final_message_mode="markdown", pre_steps=["#mode"]), tmp_path)
    assert r.state == "completed" and "Mode: research" in r.final_message
    assert "](https://example.org/inline-cite)" in r.final_message and r.usage["pre_steps"] == ["#mode"]
    bad = run(tasks["L1"], system(server, tmp_path, "total=600", pre_steps=["#no-such-mode"], setup_timeout_s=1), tmp_path)
    assert bad.state == "evaluator_invalid" and "mode step" in bad.reason


def test_short_first_answer_without_a_waiting_marker_gets_the_scripted_reply_once(tasks, tmp_path, server):
    s = system(server, tmp_path, "ask=1&total=600", short_reply_words=8)
    s.adapter_args["browser"]["selectors"]["awaiting_input"] = "SET_ME"  # placeholder: same as not configured
    r = run(tasks["L1"], s, tmp_path)
    assert r.state == "completed" and "Answer to:" in r.final_message
    assert [i.kind for i in r.interventions] == ["clarification_reply"]
