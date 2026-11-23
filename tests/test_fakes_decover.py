"""The Decover fake (tests/fakes/decover.py) behaves as the real chat and Computer routes do, so adapter tests built on
it prove something. Driven with plain urllib: no adapter exists yet."""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from typing import Any, Iterator

import pytest

from fakes.decover import (API, CALL_TOKENS, CHAT_FAILED, CHAT_FINAL, COMPUTER, MODEL, NARRATION, RUN_ANSWER, RUN_ERROR,
                           SUGGESTIONS_MODEL, TRIAGE_MODEL, FakeDecover)

TOKEN = "SENTINEL-TOKEN-decover-eval"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
MATTER = "?matterId=SENTINEL-MATTER-eval-web"
#: The web client's features (decover-eval reference/SYSTEMS.md §1).
WEB_FEATURES = ["render.blocks@1", "evidence.web@1", "render.question@1", "render.suggestions@1"]
CHAT_OK = ["conversation_info", "search_scope", "turn_state", "thinking", "content_delta", "activity", "tool_call",
           "activity", "tool_result", "activity", "turn_sources", "content_delta", "content_delta", "content_delta",
           "context_usage", "sources", "turn_sources", "final_answer", "close"]
RUN_OK = ["run", "status", "effort", "answer_delta", "answer_delta", "effort", "tool", "tool", "usage", "answer_delta",
          "answer_delta", "citations", "answer", "artifact", "suggestions", "usage", "run", "close"]
RUN_USAGE_KEYS = {"tokens", "inputTokens", "cachedInputTokens", "cacheWriteTokens", "outputTokens", "reasoningTokens",
                  "runId", "source", "modelCalls", "searches", "pagesRead", "documentsRead", "ocrPages"}


@pytest.fixture
def fake() -> Iterator[FakeDecover]:
    with FakeDecover() as server:
        server.slow_gap_s = 0.03
        yield server


def request(fake: FakeDecover, method: str, path: str, body: Any = None, headers: dict | None = None):
    """(status, headers, parsed JSON or raw bytes) of one plain request; error statuses are returned, not raised."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(fake.base + path, data=data, method=method,
                                 headers={**(AUTH if headers is None else headers),
                                          **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            status, got, raw = r.status, r.headers, r.read()
    except urllib.error.HTTPError as error:
        status, got, raw = error.code, error.headers, error.read()
    is_json = (got.get("Content-Type") or "").startswith("application/json")
    return status, got, json.loads(raw) if is_json else raw


def open_stream(fake: FakeDecover, method: str, path: str, body: Any = None, headers: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(fake.base + path, data=data, method=method,
                                 headers={**(AUTH if headers is None else headers), "Accept": "text/event-stream",
                                          **({"Content-Type": "application/json"} if data else {})})
    resp = urllib.request.urlopen(req, timeout=5)
    assert resp.headers["Content-Type"] == "text/event-stream; charset=utf-8"
    return resp


def frames(lines) -> Iterator[dict]:
    """SSE frames as an EventSource splits them: ``id``/``event``/``data`` fields, ``comment`` lines and the raw text.
    ``lines`` is an open response (read as it arrives) or a finished body's lines."""
    frame: dict = {"raw": ""}
    for line in lines:
        assert line.endswith(b"\r\n"), line  # sse-starlette's separator
        text = line.decode()
        frame["raw"] += text
        text = text.rstrip("\r\n")
        if not text:
            if len(frame) > 1:
                yield frame
            frame = {"raw": ""}
        elif text.startswith(":"):
            frame["comment"] = text[1:].strip()
        else:
            key, _, value = text.partition(":")
            frame[key] = value[1:] if value.startswith(" ") else value


def read_all(resp) -> tuple[list[dict], bool]:
    """Every frame to the end of the body, and whether it was cut short. A drop is a chunked body with no last chunk:
    ``read()`` raises IncompleteRead (urllib's line iterator swallows it and just stops), and no ``close`` came."""
    with resp:
        try:
            body, dropped = resp.read(), False
        except http.client.IncompleteRead as cut:
            body, dropped = cut.partial, True
    got = list(frames(body.splitlines(keepends=True)))
    assert dropped == (not got or got[-1].get("event") != "close")
    return got, dropped


def read_until(it: Iterator[dict], stop) -> list[dict]:
    got = []
    for frame in it:
        got.append(frame)
        if stop(frame):
            return got
    raise AssertionError(f"stream ended before the expected frame: {[f.get('event') for f in got]}")


def events(got: list[dict]) -> list[str]:
    return [f["event"] for f in got if "event" in f]


def chat_payload(frame: dict) -> Any:
    """Chat: the envelope's ``data``, decoded once more when it is a JSON payload (the double encoding)."""
    inner = json.loads(frame["data"])["data"]
    return json.loads(inner) if frame["event"] not in ("thinking", "content_delta", "tool_call", "final_answer",
                                                       "error") else inner


def run_payload(frame: dict) -> dict:
    """Computer: the envelope's ``data`` is the payload object itself."""
    return json.loads(frame["data"])["data"]


def start_chat(fake: FakeDecover, query: str = "What is the NY limitation period for contract claims?", **extra):
    return open_stream(fake, "POST", f"{API}/agent/stream{MATTER}", {"query": query, "effort": "high",
                                                                    "web_search": True, **extra})


def create_run(fake: FakeDecover, goal: str = "What is the NY limitation period for contract claims?", **extra):
    return request(fake, "POST", f"{COMPUTER}/runs", {"goal": goal, "effort": "auto", "web": "auto",
                                                      "client_features": WEB_FEATURES, **extra})


# ---------------------------------------------------------------------------------------------------------- chat


def test_chat_refuses_without_auth_or_matter_and_validates_the_body(fake):
    body = {"query": "q"}
    assert request(fake, "POST", f"{API}/agent/stream{MATTER}", body, headers={})[::2] == (
        401, {"detail": "Authentication failed: No Auth Token found in headers"})
    assert request(fake, "POST", f"{API}/agent/stream{MATTER}", body, headers={"Authorization": "Token x"})[0] == 401
    fake.revoked_tokens.add(TOKEN)
    assert request(fake, "POST", f"{API}/agent/stream{MATTER}", body)[::2] == (
        401, {"detail": "Authentication failed: Authentication Failed"})
    fake.revoked_tokens.clear()
    assert request(fake, "POST", f"{API}/agent/stream", body)[::2] == (
        400, {"detail": "productionId is required as query parameter (?productionId=xxx)"})
    status, _, detail = request(fake, "POST", f"{API}/agent/stream{MATTER}", {"effort": "ultra"})
    assert status == 422 and [(e["type"], e["loc"]) for e in detail["detail"]] == [("missing", ["body", "query"]),
                                                                                   ("enum", ["body", "effort"])]
    assert request(fake, "POST", f"{API}/agent/stream{MATTER}", {"query": "q", "effort": "max"})[::2] == (
        422, {"detail": "Max runs as Deep Research; send it to the Deep Research endpoint."})
    assert request(fake, "POST", f"{API}/agent/stream{MATTER}", {"query": "q [[fake:nonsense]]"})[0] == 500
    got, dropped = read_all(open_stream(fake, "POST", f"{API}/agent/stream?productionId=m", body,
                                        headers={"X-DECOVER-ID": "SENTINEL-DECOVER-ID"}))  # the local dev header
    assert not dropped and events(got)[-1] == "close"


def test_chat_ok_turn_has_the_real_events_envelope_and_final_answer(fake):
    got, dropped = read_all(start_chat(fake))
    assert not dropped and events(got) == CHAT_OK and "iteration_limit" not in events(got)
    assert got[0]["raw"].startswith("id: 1763856000000-0\r\nevent: conversation_info\r\ndata: {")  # id before event
    ids = [f["id"] for f in got]
    assert len(set(ids)) == len(ids) and ids == sorted(ids, key=lambda i: int(i.split("-")[0]))
    by = {}
    for frame in got[:-1]:
        envelope = json.loads(frame["data"])
        assert set(envelope) <= {"data", "message", "name", "segment"} and "truncated" not in envelope
        by.setdefault(frame["event"], []).append(frame)
    info = json.loads(by["conversation_info"][0]["data"])["data"]
    assert isinstance(info, str), "JSON payloads are double-encoded"
    info = json.loads(info)
    assert set(info) == {"id", "title", "task_id"} and info["title"] == "What is the NY limitation period for contract clai"
    assert chat_payload(by["context_usage"][0]) == {"iteration": 1, "tokens": 18342, "limit": 200000, "percentage": 9.2}
    sources = chat_payload(by["sources"][0])
    assert [set(s) for s in sources] == [{"cid", "url", "title", "document_id", "source_type"}]
    assert sources[0]["source_type"] == "web" and sources[0]["cid"].startswith("SRC-")
    live, final = (chat_payload(f) for f in by["turn_sources"])
    assert live["live"] is True and "found_search_id" not in live
    assert {"turn_id", "counts", "sources", "sources_truncated", "listing_total", "population_complete"} <= set(final)
    assert set(final["counts"]) == {"found", "read", "cited"} and final["sources"][0]["cited"] is True
    tool_result = json.loads(by["tool_result"][0]["data"])
    assert tool_result["name"] == "web_search" and json.loads(tool_result["data"])["source"] == "web"
    deltas = [json.loads(f["data"]) for f in by["content_delta"]]
    streamed = "".join(d["data"] for d in deltas)
    answer = json.loads(by["final_answer"][0]["data"])
    assert answer == {"data": CHAT_FINAL, "message": "Completed in 1 iterations"}
    assert streamed == NARRATION + CHAT_FINAL != answer["data"], "final_answer replaces what streamed"
    assert "".join(d["data"] for d in deltas if d["segment"] == 1) == answer["data"]
    note = [chat_payload(f) for f in by["activity"] if chat_payload(f)["kind"] == "note"]
    assert note[0]["supersedes_segment"] == 0
    assert got[-1]["data"] == '{"status": "completed"}', "close is bare JSON, not enveloped"


def test_chat_messages_carry_turn_and_model_and_delete_removes_the_conversation(fake):
    got, _ = read_all(start_chat(fake))
    info = chat_payload(got[0])
    conversation = info["id"]
    status, _, page = request(fake, "GET", f"{API}/agent/conversations/{conversation}/messages{MATTER}&limit=2&offset=1")
    assert status == 200 and page["pagination"] == {"limit": 2, "offset": 1, "count": 2}
    _, _, every = request(fake, "GET", f"{API}/agent/conversations/{conversation}/messages{MATTER}")
    roles = [(m["role"], m["model"]) for m in every["messages"]]
    assert roles == [("user", None), ("assistant", MODEL), ("tool", None), ("assistant", MODEL)]
    turn_ids = {m["turn_id"] for m in every["messages"]}
    turn_id = turn_ids.pop()
    assert not turn_ids and len(turn_id) == 32 and turn_id != info["task_id"].replace("-", "")
    assert every["messages"][-1]["content"] == CHAT_FINAL
    assert request(fake, "GET", f"{API}/agent/conversations/{conversation}/messages{MATTER}&limit=0")[0] == 422
    assert request(fake, "DELETE", f"{API}/agent/conversations/{conversation}")[::2] == (
        200, {"deleted": True, "id": conversation})
    assert request(fake, "GET", f"{API}/agent/conversations/{conversation}/messages{MATTER}")[::2] == (
        404, {"detail": "Conversation not found"})
    assert request(fake, "DELETE", f"{API}/agent/conversations/{conversation}")[0] == 404


def test_chat_drop_then_reattach_with_last_event_id_gives_the_whole_turn_once(fake):
    first, dropped = read_all(start_chat(fake, "Limitation period? [[fake:drop]]"))
    assert dropped and events(first)[-1] == "content_delta" and json.loads(first[-1]["data"])["segment"] == 1
    task = chat_payload(first[0])["task_id"]
    rest, dropped = read_all(open_stream(fake, "GET", f"{API}/agent/tasks/{task}/stream{MATTER}",
                                         headers={**AUTH, "Last-Event-Id": first[-1]["id"]}))
    assert not dropped and events(first + rest) == CHAT_OK
    ids = [f["id"] for f in first + rest]
    assert len(ids) == len(set(ids))
    replay, _ = read_all(open_stream(fake, "GET", f"{API}/agent/tasks/{task}/stream{MATTER}"))
    assert [f["id"] for f in replay] == ids, "without Last-Event-Id the whole turn replays"
    assert request(fake, "GET", f"{API}/agent/tasks/no-such-task/stream")[::2] == (404, {"detail": "Task not found"})


def test_chat_slow_turn_pings_and_stops_on_cancel(fake):
    fake.ping_s = 0.01
    resp = start_chat(fake, "Limitation period? [[fake:slow]]")
    it = frames(resp)
    seen = read_until(it, lambda f: f.get("event") == "tool_call")
    conversation = chat_payload(seen[0])["id"]
    assert any("comment" in f and f["comment"].startswith("ping - ") for f in seen)
    status, _, body = request(fake, "POST", f"{API}/agent/conversations/{conversation}/cancel{MATTER}")
    assert status == 200 and body == {"cancelled": True, "task_id": chat_payload(seen[0])["task_id"]}
    rest = list(it)
    resp.close()
    assert rest[-1]["event"] == "close" and rest[-1]["data"] == "Stream closed."
    assert "final_answer" not in events(rest)
    assert request(fake, "POST", f"{API}/agent/conversations/{conversation}/cancel")[2] == {"cancelled": False}


def test_chat_error_ends_on_the_real_error_event_and_a_failed_close(fake):
    got, dropped = read_all(start_chat(fake, "Limitation period? [[fake:error]]"))
    assert not dropped and events(got)[-2:] == ["error", "close"] and "final_answer" not in events(got)
    assert json.loads(got[-2]["data"]) == {"data": CHAT_FAILED}
    assert got[-1]["data"] == '{"status": "failed"}'


def test_chat_usage_gate_refuses_with_the_gates_shapes(fake):
    status, _, body = request(fake, "POST", f"{API}/agent/stream{MATTER}", {"query": "q [[fake:usage_gate]]"})
    assert status == 402 and {"code", "message", "scope", "resets_at", "can_raise_self", "is_admin", "mode",
                              "view_usage", "admin_names"} <= set(body["detail"])
    fake.chat_mode = "usage_gate_429"
    status, _, body = request(fake, "POST", f"{API}/agent/stream{MATTER}", {"query": "q"})
    assert status == 429 and body["detail"]["limit_type"] == "query" and {"used", "limit"} <= set(body["detail"])


# ---------------------------------------------------------------------------------------------------------- Computer


def test_bootstrap_and_skills_have_the_real_shapes(fake):
    assert request(fake, "GET", f"{COMPUTER}/bootstrap", headers={})[0] == 401
    status, _, boot = request(fake, "GET", f"{COMPUTER}/bootstrap?protocol=1&features=" + ",".join(WEB_FEATURES))
    assert status == 200 and set(boot) == {"protocol", "capabilities", "effort", "web", "skills", "fileops"}
    assert boot["protocol"]["negotiated"] == 1 and boot["web"]["available"] is True
    assert [o["effort"] for o in boot["effort"]["options"]] == ["auto", "low", "medium", "high", "max"]
    assert [o["id"] for o in boot["skills"]["options"]] == ["draft_report"]
    assert all({"id", "label", "state", "reason", "since_protocol"} == set(c) for c in boot["capabilities"])
    _, _, old = request(fake, "GET", f"{COMPUTER}/bootstrap")
    assert old["skills"]["options"] == [] and old["web"]["available"] is False  # an app that says it can do neither
    assert request(fake, "GET", f"{COMPUTER}/bootstrap?protocol=0")[0] == 422
    status, _, skills = request(fake, "GET", f"{API}/skills")
    assert status == 200 and set(skills) == {"version", "maxSelected", "categories", "skills"}
    assert skills["maxSelected"] == 5 and len(skills["version"]) == 16
    assert all(set(s) == {"name", "title", "description", "category", "integration"} for s in skills["skills"])


def test_create_run_validates_like_create_run_body(fake):
    assert create_run(fake)[0] == 200  # sanity: what the adapter will send is accepted
    assert request(fake, "POST", f"{COMPUTER}/runs", {"goal": "g"}, headers={})[0] == 401
    cases = [({}, "missing", ["body", "goal"]), ({"goal": ""}, "string_too_short", ["body", "goal"]),
             ({"goal": "x" * 8001}, "string_too_long", ["body", "goal"]),
             ({"goal": "g", "effort": "x" * 17}, "string_too_long", ["body", "effort"]),
             ({"goal": "g", "sources": [{"kind": "disk", "ref": "a"}]}, "string_pattern_mismatch",
              ["body", "sources", 0, "kind"]),
             ({"goal": "g", "sources": [{"kind": "matter", "ref": "m"}] * 65}, "too_long", ["body", "sources"]),
             ({"goal": "g", "client_features": ["f"] * 33}, "too_long", ["body", "client_features"])]
    for body, kind, loc in cases:
        status, _, detail = request(fake, "POST", f"{COMPUTER}/runs", body)
        assert status == 422 and [(e["type"], e["loc"]) for e in detail["detail"]] == [(kind, loc)], body
    assert request(fake, "POST", f"{COMPUTER}/runs", {"goal": "   "})[::2] == (
        400, {"detail": "Describe what you would like done."})
    status, _, made = create_run(fake, effort="ultra", web="sometimes")  # unknown preferences run as Auto
    assert status == 200 and made["resolved"]["requestedEffort"] == "auto" and made["resolved"]["web"] == "auto"
    assert request(fake, "GET", f"{COMPUTER}/runs/no-such-run")[::2] == (404, {"detail": "Run not found"})


def test_ok_run_streams_single_encoded_events_and_reads_back(fake):
    status, _, made = create_run(fake, sources=[{"kind": "matter", "ref": "SENTINEL-MATTER"}], matter_id="SENTINEL-MATTER")
    assert status == 200 and made["run"]["status"] == "queued" and made["run"]["resolvedEffort"] is None
    assert made["resolved"]["restriction"] == "matter_only" and made["resolved"]["effortPending"] is True
    sent = next(r for r in fake.requests if r["method"] == "POST" and r["path"].endswith("/runs"))
    assert sent["body"]["client_features"] == WEB_FEATURES and sent["headers"]["authorization"] == f"Bearer {TOKEN}"
    assert all(s["kind"] == "matter" for s in sent["body"]["sources"])
    run_id = made["run"]["id"]
    got, dropped = read_all(open_stream(fake, "GET", f"{COMPUTER}/runs/{run_id}/events"))
    assert not dropped and events(got) == RUN_OK
    payloads = [(f["event"], run_payload(f)) for f in got]
    assert all(isinstance(p, dict) for _, p in payloads), "Computer payloads are encoded once"
    first_effort, model_effort = [p for e, p in payloads if e == "effort"]
    assert "model" not in first_effort and model_effort["model"] == MODEL and model_effort["modelEffortSent"] == "medium"
    usage = [p for e, p in payloads if e == "usage"]
    assert all(set(u) == {"tokens", "modelCalls", "searches", "pagesRead", "documentsRead", "final"} for u in usage)
    assert usage[-1]["final"] is True and usage[-1]["modelCalls"] == 4
    assert dict(payloads)["answer"] == {"text": RUN_ANSWER} and payloads[-1] == ("close", {"reason": "completed"})
    assert dict(payloads)["citations"]["citations"][0]["id"] == "W1"
    artifact = dict(payloads)["artifact"]
    _, _, shown = request(fake, "GET", f"{COMPUTER}/runs/{run_id}")
    run = shown["run"]
    assert run["status"] == "completed" and run["checkpoint"]["answer"] == RUN_ANSWER
    assert [a["model_used"] for a in run["checkpoint"]["modelAudit"]] == [TRIAGE_MODEL, MODEL, MODEL, SUGGESTIONS_MODEL]
    assert run["checkpoint"]["usageTotals"]["calls"] == 4 and "costUsd" in run["checkpoint"]["usageTotals"]
    assert shown["sources"][0]["kind"] == "matter"
    status, _, counted = request(fake, "GET", f"{COMPUTER}/runs/{run_id}/usage")
    assert status == 200 and set(counted) == RUN_USAGE_KEYS and counted["tokens"] == 4 * CALL_TOKENS
    assert not [k for k in counted if "usd" in k.lower() or "cost" in k.lower()], "the usage route has no money"
    status, headers, content = request(fake, "GET", f"{COMPUTER}/artifacts/{artifact['id']}/export?ordinal=1&format=docx")
    assert status == 200 and content.startswith(b"fake docx")
    assert headers["Content-Disposition"] == ("attachment; filename=\"Limitation periods _ New York (rev 1).docx\"; "
                                              "filename*=UTF-8''Limitation%20periods%20%E2%80%94%20New%20York%20%28rev"
                                              "%201%29.docx")
    assert headers["X-Decover-Revision"] == "1" and len(headers["X-Decover-Content-Hash"]) == 64
    export = f"{COMPUTER}/artifacts/{artifact['id']}/export"
    assert request(fake, "GET", f"{export}?format=docx")[0] == 422  # ordinal is required
    assert request(fake, "GET", f"{export}?ordinal=2")[::2] == (404, {"detail": "Revision 2 not found"})
    assert request(fake, "GET", f"{export}?ordinal=1&format=xlsx")[0] == 400
    assert request(fake, "GET", f"{export}?ordinal=1&format=rtf")[0] == 422
    assert request(fake, "GET", f"{COMPUTER}/artifacts/nope/export?ordinal=1")[0] == 404


def test_dropped_run_stream_resumes_from_last_event_id_without_duplicates(fake):
    _, _, made = create_run(fake, "Limitation period? [[fake:drop]]")
    path = f"{COMPUTER}/runs/{made['run']['id']}/events"
    first, dropped = read_all(open_stream(fake, "GET", path))
    assert dropped and first[-1]["event"] == "answer_delta" and run_payload(first[-1])["turn"] == 1
    rest, dropped = read_all(open_stream(fake, "GET", path, headers={**AUTH, "Last-Event-Id": first[-1]["id"]}))
    assert not dropped and events(first + rest) == RUN_OK
    ids = [f["id"] for f in first + rest]
    assert len(ids) == len(set(ids))


def test_busy_pod_answers_503_with_retry_after_then_admits(fake):
    fake.busy_attempts = 2
    for _ in range(2):
        status, headers, body = create_run(fake, "Limitation period? [[fake:busy_503]]")
        assert status == 503 and headers["Retry-After"] == "30"
        assert body == {"detail": {"message": "Computer is busy right now. Try again in a minute.",
                                   "limit_type": "computer_capacity"}}
    assert create_run(fake, "Limitation period? [[fake:busy_503]]")[0] == 200


def test_too_many_working_runs_is_429(fake):
    status, _, body = create_run(fake, "q [[fake:too_many_runs]]")
    assert status == 429 and body["detail"]["limit_type"] == "concurrent_tasks" and body["detail"]["limit"] == 5
    fake.max_active_runs = 1  # counted for real: a run still working holds its place
    _, _, made = create_run(fake, "q [[fake:over_budget]]")
    status, _, body = create_run(fake)
    assert status == 429 and body["detail"]["used"] == 1
    request(fake, "POST", f"{COMPUTER}/runs/{made['run']['id']}/cancel")
    read_all(open_stream(fake, "GET", f"{COMPUTER}/runs/{made['run']['id']}/events"))  # ends once it has stopped
    assert create_run(fake)[0] == 200


def test_over_budget_usage_grows_per_poll_until_cancelled(fake):
    fake.over_budget_step_calls = 10
    _, _, made = create_run(fake, "q [[fake:over_budget]]")
    run_id = made["run"]["id"]
    resp = open_stream(fake, "GET", f"{COMPUTER}/runs/{run_id}/events")
    it = frames(resp)
    read_until(it, lambda f: f.get("event") == "usage")  # working, its own calls made: only polls add more
    cap_tokens, polls = 400_000, []
    while not polls or polls[-1] < cap_tokens:
        polls.append(request(fake, "GET", f"{COMPUTER}/runs/{run_id}/usage")[2]["tokens"])
    assert [b - a for a, b in zip(polls, polls[1:])] == [10 * CALL_TOKENS] * (len(polls) - 1) and len(polls) == 3
    assert request(fake, "POST", f"{COMPUTER}/runs/{run_id}/cancel")[2] == {"accepted": True, "status": "running"}
    got = [f for f in it if "event" in f]
    resp.close()
    assert set(events(got[:-3])) <= {"usage"}, "it reports usage, and nothing else, until stopped"
    assert [run_payload(f) for f in got[-2:]] == [{"status": "cancelled"}, {"reason": "cancelled"}]
    assert run_payload(got[-3])["final"] is True
    assert request(fake, "POST", f"{COMPUTER}/runs/{run_id}/cancel")[2] == {"accepted": False, "status": "cancelled"}
    after = request(fake, "GET", f"{COMPUTER}/runs/{run_id}/usage")[2]["tokens"]
    assert after == request(fake, "GET", f"{COMPUTER}/runs/{run_id}/usage")[2]["tokens"], "a stopped run stops growing"


def test_question_parks_the_run_until_answered_on_the_same_stream(fake):
    _, _, made = create_run(fake, "Limitation period? [[fake:question]]")
    run_id = made["run"]["id"]
    resp = open_stream(fake, "GET", f"{COMPUTER}/runs/{run_id}/events")
    it = frames(resp)
    seen = read_until(it, lambda f: f.get("event") == "run" and run_payload(f)["status"] == "waiting_input")
    question = next(run_payload(f) for f in seen if f["event"] == "question")
    assert set(question) == {"id", "question", "detail", "options"} and question["id"].startswith("q_")
    assert run_payload(seen[-1])["questionId"] == question["id"] and "close" not in events(seen)
    answer = f"{COMPUTER}/runs/{run_id}/answer"
    assert request(fake, "POST", answer, {"question_id": "q_other", "option_id": "general"})[0] == 409
    assert request(fake, "POST", answer, {"question_id": question["id"], "option_id": "general", "text": "x"})[0] == 422
    assert request(fake, "POST", answer, {"question_id": question["id"], "option_id": "nope"})[0] == 422
    assert request(fake, "POST", answer, {"option_id": "general"})[0] == 422
    assert request(fake, "POST", answer, {"question_id": question["id"], "option_id": "goods"})[::2] == (
        200, {"accepted": True, "status": "running", "questionId": question["id"]})
    rest = list(it)
    resp.close()
    assert events(rest)[:2] == ["run", "status"] and run_payload(rest[-1]) == {"reason": "completed"}
    assert request(fake, "POST", answer, {"question_id": question["id"], "option_id": "goods"})[::2] == (
        409, {"detail": "This task is not waiting for an answer."})
    _, _, shown = request(fake, "GET", f"{COMPUTER}/runs/{run_id}")
    assert shown["run"]["question"]["answer"] == {"optionId": "goods", "label": "A sale of goods (UCC)",
                                                  "text": "A sale of goods (UCC)"}
    _, _, plain = create_run(fake, "Limitation period? [[fake:question]]", client_features=["render.blocks@1"])
    got, _ = read_all(open_stream(fake, "GET", f"{COMPUTER}/runs/{plain['run']['id']}/events"))
    assert "question" not in events(got) and run_payload(got[-1]) == {"reason": "completed"}  # not offered: no ask


def test_cancelling_a_parked_run_ends_it_at_once(fake):
    _, _, made = create_run(fake, "Limitation period? [[fake:question]]")
    run_id = made["run"]["id"]
    resp = open_stream(fake, "GET", f"{COMPUTER}/runs/{run_id}/events")
    it = frames(resp)
    read_until(it, lambda f: f.get("event") == "run" and run_payload(f)["status"] == "waiting_input")
    assert request(fake, "POST", f"{COMPUTER}/runs/{run_id}/cancel")[2] == {"accepted": True, "status": "cancelled"}
    rest = list(it)
    resp.close()
    assert [run_payload(f) for f in rest] == [{"status": "cancelled"}, {"reason": "cancelled"}]


def test_error_run_ends_failed_with_its_error(fake):
    _, _, made = create_run(fake, "Limitation period? [[fake:error]]")
    got, _ = read_all(open_stream(fake, "GET", f"{COMPUTER}/runs/{made['run']['id']}/events"))
    assert [run_payload(f) for f in got[-2:]] == [{"status": "failed", "error": RUN_ERROR}, {"reason": "failed"}]
    assert "answer" not in events(got)
    run = request(fake, "GET", f"{COMPUTER}/runs/{made['run']['id']}")[2]["run"]
    assert run["status"] == "failed" and run["errorMessage"] == RUN_ERROR and run["checkpoint"]["answer"] == ""


def test_slow_run_spaces_its_events_and_pings_while_quiet(fake):
    fake.ping_s = 0.01
    _, _, made = create_run(fake, "Limitation period? [[fake:slow]]")
    got, dropped = read_all(open_stream(fake, "GET", f"{COMPUTER}/runs/{made['run']['id']}/events"))
    assert not dropped and events(got) == RUN_OK
    assert any(f.get("comment", "").startswith("ping - ") for f in got)
