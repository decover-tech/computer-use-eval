"""The offline fakes for M2's external systems behave like the documented originals.

Covers the fake MCP servers (Replit, Perplexity Computer) over plain urllib and the fake ``codex`` executable
over subprocess, so the adapters built later are tested against fakes that are themselves pinned to the docs.
"""
from __future__ import annotations

import base64
import http.client
import itertools
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from fakes.codex_cli import APP_FILES, MODE_ENV, THREAD_ID, USAGE, VERSION, write_fake_codex
from fakes.mcp import (ACCEPT, HEADER_MISMATCH, INVALID_PARAMS, INVALID_REQUEST, LEGACY_VERSIONS, META_VERSION, METHOD_NOT_FOUND,
                       MODERN_VERSIONS, PARSE_ERROR, SENTINEL_TOKEN, UNSUPPORTED_VERSION, FakeMCPServer)

LEGACY, MODERN = LEGACY_VERSIONS[0], MODERN_VERSIONS[0]
_ids = itertools.count(1)


# --- MCP client helpers (plain urllib: no adapter exists yet) ---

def fetch(method: str, url: str, data: bytes | None = None, headers: dict[str, str] | None = None,
         timeout: float = 5.0) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        with e:
            return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def post(fake: FakeMCPServer, msg: object, *, session: str | None = None, version: str | None = None,
         token: str | None = SENTINEL_TOKEN, extra: dict[str, str | None] | None = None, timeout: float = 5.0,
         raw: bytes | None = None) -> tuple[int, dict[str, str], bytes]:
    """POST one message; ``extra`` adds headers (a None value removes one)."""
    h: dict[str, str | None] = {"Content-Type": "application/json", "Accept": ACCEPT, "Authorization": token and f"Bearer {token}",
                                "Mcp-Session-Id": session, "MCP-Protocol-Version": version, **(extra or {})}
    return fetch("POST", fake.url, raw if raw is not None else json.dumps(msg).encode(),
                {k: v for k, v in h.items() if v is not None}, timeout)


def sse_events(raw: bytes) -> list[dict[str, str]]:
    events = []
    for block in raw.decode().split("\n\n"):
        fields: dict[str, str] = {}
        for line in filter(None, block.split("\n")):
            name, _, value = line.partition(":")
            fields[name] = fields.get(name, "") + value.removeprefix(" ")
        if fields:
            events.append(fields)
    return events


def decode(headers: dict[str, str], raw: bytes) -> dict:
    """The JSON-RPC message in a response, whether it came as JSON or as the last SSE event."""
    if headers["content-type"].startswith("text/event-stream"):
        return json.loads([e for e in sse_events(raw) if e.get("data")][-1]["data"])
    return json.loads(raw)


def request(method: str, params: dict | None = None) -> dict:
    return {"jsonrpc": "2.0", "id": next(_ids), "method": method, **({"params": params} if params is not None else {})}


def initialize(fake: FakeMCPServer, version: str = LEGACY, **kw: object) -> tuple[int, dict[str, str], bytes]:
    return post(fake, request("initialize", {"protocolVersion": version, "capabilities": {},
                                             "clientInfo": {"name": "cueval-test", "version": "0"}}), **kw)


def open_session(fake: FakeMCPServer) -> str:
    _, h, _ = initialize(fake)
    status, _, _ = post(fake, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session=h["mcp-session-id"], version=LEGACY)
    assert status == 202
    return h["mcp-session-id"]


def legacy(fake: FakeMCPServer, sid: str, method: str, params: dict | None = None, **kw: object) -> tuple[int, dict]:
    status, h, raw = post(fake, request(method, params), session=sid, version=LEGACY, **kw)
    return status, decode(h, raw)


def tool(fake: FakeMCPServer, sid: str, name: str, /, **args: object) -> dict:
    """The tools/call result object (content, isError, structuredContent)."""
    status, msg = legacy(fake, sid, "tools/call", {"name": name, "arguments": args})
    assert status == 200, msg
    return msg["result"]


def ok(result: dict) -> dict:
    """The JSON payload of a successful call; the text block and structuredContent must agree (spec SHOULD)."""
    assert result["isError"] is False, result
    data = json.loads(result["content"][0]["text"])
    assert data == result["structuredContent"]
    return data


def failed(result: dict) -> str:
    assert result["isError"] is True and "structuredContent" not in result, result
    return result["content"][0]["text"]


def modern(fake: FakeMCPServer, method: str, params: dict | None = None, *, version: str = MODERN,
           extra: dict[str, str | None] | None = None) -> tuple[int, dict[str, str], dict]:
    meta = {META_VERSION: version, "io.modelcontextprotocol/clientInfo": {"name": "cueval-test", "version": "0"},
            "io.modelcontextprotocol/clientCapabilities": {}}
    params = {**(params or {}), "_meta": meta}
    headers = {"MCP-Protocol-Version": version, "Mcp-Method": method,
               **({"Mcp-Name": params["name"]} if method == "tools/call" else {}), **(extra or {})}
    status, h, raw = post(fake, request(method, params), extra=headers)
    return status, h, decode(h, raw)


@pytest.fixture
def replit():
    with FakeMCPServer("replit", polls=2) as fake:
        yield fake


@pytest.fixture
def computer():
    with FakeMCPServer("perplexity", polls=2) as fake:
        yield fake


# --- transport and auth ---

def test_missing_or_wrong_token_gets_401_pointing_at_the_resource_metadata(replit):
    assert replit.metadata_url == f"{replit.base}/.well-known/oauth-protected-resource/server/mcp"
    status, h, _ = initialize(replit, token=None)
    assert status == 401 and h["www-authenticate"] == f'Bearer resource_metadata="{replit.metadata_url}"'
    status, h, _ = initialize(replit, token="SENTINEL-wrong")
    assert status == 401 and 'error="invalid_token"' in h["www-authenticate"]
    status, _, raw = fetch("GET", replit.metadata_url)  # public: a client reads it before it has a token
    assert status == 200 and json.loads(raw) == {
        "resource": replit.url, "resource_name": "fake-replit-mcp", "authorization_servers": ["https://replit.com/oidc"],
        "bearer_methods_supported": ["header"], "scopes_supported": ["apps:read", "apps:write", "offline_access"]}


def test_legacy_initialize_mints_a_session_that_every_later_request_must_carry(replit):
    status, h, raw = initialize(replit)
    result = decode(h, raw)["result"]
    assert status == 200 and h["content-type"] == "application/json"
    assert result == {"protocolVersion": LEGACY, "capabilities": {"tools": {"listChanged": False}},
                      "serverInfo": {"name": "fake-replit-mcp", "version": "0.0.0"}}
    sid = h["mcp-session-id"]
    assert all(0x21 <= ord(c) <= 0x7E for c in sid)
    assert decode(*initialize(replit, "2025-06-18")[1:])["result"]["protocolVersion"] == "2025-06-18"
    assert decode(*initialize(replit, "2024-11-05")[1:])["result"]["protocolVersion"] == LEGACY  # unknown: offer the newest

    assert post(replit, request("tools/list"), version=LEGACY)[0] == 400  # no session
    assert post(replit, request("tools/list"), session="no-such-session", version=LEGACY)[0] == 404
    assert legacy(replit, sid, "tools/list")[1]["error"]["code"] == INVALID_REQUEST  # before notifications/initialized
    assert legacy(replit, sid, "ping")[1]["result"] == {}  # pings are allowed early
    status, _, raw = post(replit, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session=sid, version=LEGACY)
    assert (status, raw) == (202, b"")
    assert len(legacy(replit, sid, "tools/list")[1]["result"]["tools"]) == 8
    assert post(replit, request("tools/list"), session=sid, version="1999-01-01")[0] == 400
    assert legacy(replit, sid, "resources/list")[1]["error"]["code"] == METHOD_NOT_FOUND

    status, h, _ = fetch("GET", replit.url, headers={"Accept": "text/event-stream"})
    assert status == 405 and h["allow"] == "POST, DELETE"
    auth = {"Authorization": f"Bearer {SENTINEL_TOKEN}"}
    assert fetch("DELETE", replit.url, headers=auth)[0] == 400
    assert fetch("DELETE", replit.url, headers={**auth, "Mcp-Session-Id": sid})[0] == 200
    assert legacy(replit, sid, "tools/list")[0] == 404  # a deleted session is gone


def test_accept_origin_and_body_are_checked(replit):
    assert initialize(replit, extra={"Accept": "application/json"})[0] == 406
    assert initialize(replit, extra={"Origin": "http://evil.example"})[0] == 403
    assert initialize(replit, extra={"Origin": replit.base})[0] == 200
    status, h, raw = post(replit, None, raw=b"{not json")
    assert status == 400 and decode(h, raw)["error"]["code"] == PARSE_ERROR
    status, h, raw = post(replit, [request("tools/list")])  # batches were removed in 2025-06-18
    assert status == 400 and decode(h, raw)["error"]["code"] == INVALID_REQUEST


def test_modern_requests_are_stateless_and_their_mirrored_headers_must_match(replit):
    status, h, msg = modern(replit, "server/discover")
    assert status == 200 and "mcp-session-id" not in h
    assert msg["result"]["resultType"] == "complete" and msg["result"]["supportedVersions"] == [MODERN, *LEGACY_VERSIONS]
    assert msg["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] == "fake-replit-mcp"
    assert len(modern(replit, "tools/list")[2]["result"]["tools"]) == 8
    result = modern(replit, "tools/call", {"name": "list_apps", "arguments": {}})[2]["result"]
    assert result["resultType"] == "complete" and ok({k: v for k, v in result.items() if k != "resultType"}) == {"apps": []}
    encoded = "=?base64?" + base64.b64encode(b"list_apps").decode() + "?="
    assert modern(replit, "tools/call", {"name": "list_apps", "arguments": {}}, extra={"Mcp-Name": encoded})[0] == 200

    for extra in ({"MCP-Protocol-Version": LEGACY}, {"Mcp-Method": "tools/list"}, {"Mcp-Name": None}, {"Mcp-Name": "ask_question"}):
        status, _, msg = modern(replit, "tools/call", {"name": "list_apps", "arguments": {}}, extra=extra)
        assert (status, msg["error"]["code"]) == (400, HEADER_MISMATCH), extra
    status, _, msg = modern(replit, "tools/list", version="2099-01-01")
    assert (status, msg["error"]["code"]) == (400, UNSUPPORTED_VERSION)
    assert msg["error"]["data"] == {"supported": [MODERN, *LEGACY_VERSIONS], "requested": "2099-01-01"}
    status, _, msg = modern(replit, "resources/list")
    assert (status, msg["error"]["code"]) == (404, METHOD_NOT_FOUND)


def test_single_era_servers_answer_the_other_era_so_a_client_can_fall_back():
    with FakeMCPServer("replit", eras=("legacy",)) as fake:  # a modern probe gets a 400 that is not a modern error
        status, _, msg = modern(fake, "server/discover")
        assert status == 400 and msg["error"]["code"] not in (HEADER_MISMATCH, UNSUPPORTED_VERSION)
    with FakeMCPServer("replit", eras=("modern",)) as fake:  # a legacy client is told which versions exist
        status, h, raw = initialize(fake)
        assert status == 400 and decode(h, raw)["error"]["code"] == HEADER_MISMATCH and MODERN in decode(h, raw)["error"]["message"]
        assert fetch("DELETE", fake.url, headers={"Authorization": f"Bearer {SENTINEL_TOKEN}"})[0] == 405
        assert fetch("GET", fake.url)[1]["allow"] == "POST"


def test_streaming_server_answers_in_sse_with_a_legacy_priming_event():
    with FakeMCPServer("replit", stream=True) as fake:
        status, h, raw = initialize(fake)
        assert status == 200 and h["content-type"] == "text/event-stream" and "mcp-session-id" in h
        prime, message = sse_events(raw)
        assert prime["id"] and prime["data"] == "" and "event" not in prime
        assert message["event"] == "message" and json.loads(message["data"])["result"]["protocolVersion"] == LEGACY
        sid = h["mcp-session-id"]
        post(fake, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session=sid, version=LEGACY)
        assert ok(tool(fake, sid, "list_apps")) == {"apps": []}
        status, h, raw = post(fake, request("server/discover", {"_meta": {META_VERSION: MODERN}}),
                              extra={"MCP-Protocol-Version": MODERN, "Mcp-Method": "server/discover"})
        assert h["x-accel-buffering"] == "no" and [e["event"] for e in sse_events(raw)] == ["message"]  # modern: no priming


# --- Replit personality ---

def test_replit_lists_the_documented_tools_and_parameters(replit):
    sid = open_session(replit)
    tools = {t["name"]: t["inputSchema"] for t in legacy(replit, sid, "tools/list")[1]["result"]["tools"]}
    assert set(tools) == {"create_app_from_prompt", "update_app_using_prompt", "ask_question", "list_apps", "search_apps",
                          "resolve_app_by_name", "publish_app", "get_publish_status"}
    params = {name: (s["required"], set(s["properties"])) for name, s in tools.items()}
    assert params == {
        "create_app_from_prompt": (["appDescription", "app_stack"], {"appDescription", "app_stack", "userSpecifiedAppName", "userQuotes",
                                                                    "attachmentSummary", "sourceReplId"}),
        "update_app_using_prompt": (["replId", "changeDescription"], {"replId", "changeDescription", "userQuotes", "attachmentSummary"}),
        "ask_question": (["replId", "question"], {"replId", "question"}),
        "list_apps": ([], {"query", "limit"}),
        "search_apps": ([], {"query", "url", "updatedAfter", "updatedBefore", "limit"}),
        "resolve_app_by_name": (["name"], {"name"}),
        "publish_app": (["replId"], {"replId"}),
        "get_publish_status": (["replId"], {"replId"})}
    assert tools["create_app_from_prompt"]["properties"]["app_stack"]["enum"] == [
        "react_website", "mobile_app", "design", "slides", "animation", "data_visualization", "3d_game", "document", "spreadsheet"]
    assert tools["list_apps"]["properties"]["limit"] == {"type": "integer", "minimum": 1, "maximum": 50, "default": 25,
                                                             "description": "Maximum number of apps (1-50)."}
    assert tools["search_apps"]["properties"]["limit"]["maximum"] == 50


def test_replit_app_builds_then_publishes_to_a_page_the_fake_serves(replit):
    sid = open_session(replit)
    created = ok(tool(replit, sid, "create_app_from_prompt", appDescription="A tip calculator for restaurant bills",
                      app_stack="react_website", userSpecifiedAppName="Tip Calc"))
    rid = created["replId"]
    assert created == {"replId": rid, "title": "Tip Calc", "app_stack": "react_website", "status": "building"}
    assert "still being built" in failed(tool(replit, sid, "publish_app", replId=rid))
    assert [ok(tool(replit, sid, "ask_question", replId=rid, question="Done?"))["status"] for _ in range(3)] == ["building", "building", "ready"]
    assert ok(tool(replit, sid, "get_publish_status", replId=rid)) == {
        "replId": rid, "appStatus": "ready", "status": "not_published", "published": False, "url": None}

    assert ok(tool(replit, sid, "publish_app", replId=rid))["status"] == "publishing"
    statuses = [ok(tool(replit, sid, "get_publish_status", replId=rid)) for _ in range(3)]
    assert [s["status"] for s in statuses] == ["publishing", "publishing", "published"]
    url = statuses[-1]["url"]
    assert url == f"{replit.base}/apps/{rid}/" and statuses[-1]["published"] is True
    status, h, page = fetch("GET", url)
    assert status == 200 and h["content-type"].startswith("text/html") and b"<title>Tip Calc</title>" in page
    assert b'href="about.html"' in page and fetch("GET", url + "about.html")[0] == 200
    assert fetch("GET", f"{replit.base}/apps/{rid}/missing.html")[0] == 404

    assert [a["replId"] for a in ok(tool(replit, sid, "list_apps", query="tip"))["apps"]] == [rid]
    assert ok(tool(replit, sid, "list_apps", query="nothing-like-it"))["apps"] == []
    assert [a["replId"] for a in ok(tool(replit, sid, "search_apps", url=url.rstrip("/")))["apps"]] == [rid]
    assert ok(tool(replit, sid, "search_apps", updatedAfter="2026-11-24T00:00:00Z"))["apps"] == []
    assert ok(tool(replit, sid, "resolve_app_by_name", name="Tip Calc"))["replId"] == rid

    assert ok(tool(replit, sid, "update_app_using_prompt", replId=rid, changeDescription="Add a split-the-bill field"))["status"] == "building"
    assert b"split-the-bill" not in fetch("GET", url)[2]  # the live page changes only when republished
    for _ in range(3):
        tool(replit, sid, "ask_question", replId=rid, question="Done?")
    tool(replit, sid, "publish_app", replId=rid)
    for _ in range(3):
        tool(replit, sid, "get_publish_status", replId=rid)
    assert b"split-the-bill" in fetch("GET", url)[2]


@pytest.mark.parametrize("name,args,expected", [
    ("create_app_from_prompt", {"appDescription": "x", "app_stack": "website"}, "must be one of"),
    ("create_app_from_prompt", {"app_stack": "slides"}, "Missing required argument(s): appDescription"),
    ("create_app_from_prompt", {"appDescription": "x", "app_stack": "slides", "sourceReplId": "nope"}, "App not found"),
    ("list_apps", {"limit": 51}, "between 1 and 50"),
    ("list_apps", {"limit": True}, "type integer"),
    ("ask_question", {"replId": "r", "question": "q", "extra": 1}, "Unknown argument(s): extra"),
    ("ask_question", {"replId": "nope", "question": "q"}, "App not found"),
    ("search_apps", {"updatedAfter": "yesterday"}, "ISO 8601"),
    ("resolve_app_by_name", {"name": "Nope"}, "No app titled"),
])
def test_replit_bad_arguments_are_tool_errors_the_model_can_fix(replit, name, args, expected):
    assert expected in failed(tool(replit, open_session(replit), name, **args))


def test_unknown_tool_is_a_protocol_error(replit):
    status, msg = legacy(replit, open_session(replit), "tools/call", {"name": "delete_everything", "arguments": {}})
    assert status == 200 and msg["error"]["code"] == INVALID_PARAMS


# --- Perplexity Computer personality ---

def test_computer_thread_runs_then_completes_with_citations_and_a_downloadable_asset(computer):
    assert computer.metadata_url.endswith("/.well-known/oauth-protected-resource/rest/computer/mcp")
    assert "scopes_supported" not in json.loads(fetch("GET", computer.metadata_url)[2])  # Perplexity documents none
    sid = open_session(computer)
    tools = {t["name"]: t["inputSchema"] for t in legacy(computer, sid, "tools/list")[1]["result"]["tools"]}
    assert set(tools) == {"call_perplexity_computer", "read_thread", "list_thread_assets", "create_asset_download", "models_list", "cancel_task"}
    call = tools["call_perplexity_computer"]["properties"]
    assert call["mode"]["enum"] == ["light", "standard", "high", "ultra"]
    assert call["effort"]["enum"] == ["none", "minimal", "low", "medium", "high", "xhigh", "max"]
    assert {"message", "thread_id", "model", "attachment_urls", "incognito"} <= set(call)

    model = next(m for m in ok(tool(computer, sid, "models_list"))["models"] if not m["fast"])
    started = ok(tool(computer, sid, "call_perplexity_computer", message="Who regulates X?", model=model["id"], effort=model["efforts"][-1]))
    tid = started["thread_id"]
    assert (started["event"], started["task_status"], started["text"]) == ("timeout", "working", "")
    assert ok(tool(computer, sid, "list_thread_assets", thread_id=tid)) == {"assets": [], "next_cursor": None}
    reads = [ok(tool(computer, sid, "read_thread", thread_id=tid)) for _ in range(3)]
    assert [(r["status"], r["web_state"]["task_status"]) for r in reads] == [("running", "working"), ("running", "working"), ("idle", "completed")]
    done = reads[-1]
    assert done["event"] == "transcript" and "Who regulates X?" in done["text"]
    assert "[1]" in done["text"] and "[2]" in done["text"] and "Sources:" in done["text"]
    sources = done["web_state"]["steps"][0]["sources"]
    assert [s["url"] for s in sources] == [f"{computer.base}/sources/1", f"{computer.base}/sources/2"]
    assert all(s["url"] in done["text"] and fetch("GET", s["url"])[0] == 200 for s in sources)

    assets = ok(tool(computer, sid, "list_thread_assets", thread_id=tid))
    (asset,) = assets["assets"]
    assert assets["next_cursor"] is None and asset["filename"] == "report.md" and asset["is_primary_asset"] is True
    assert set(asset) == {"asset_id", "entry_id", "filename", "mime_type", "size_bytes", "asset_type", "created_at", "is_primary_asset",
                          "root_asset_id", "parent_asset_id", "published_url"}
    assert ok(tool(computer, sid, "list_thread_assets", thread_id=tid, entry_id="entry-9"))["assets"] == []
    download = ok(tool(computer, sid, "create_asset_download", thread_id=tid, asset_id=asset["asset_id"]))
    assert download["expires_in_seconds"] == 3600 and download["url"].startswith(computer.base)
    status, h, body = fetch("GET", download["url"])
    assert status == 200 and h["content-type"].startswith("text/markdown") and len(body) == asset["size_bytes"] and b"[1]" in body
    assert "Asset not found" in failed(tool(computer, sid, "create_asset_download", thread_id=tid, asset_id="asset-nope"))

    follow_up = ok(tool(computer, sid, "call_perplexity_computer", message="And Y?", thread_id=tid))
    assert (follow_up["thread_id"], follow_up["event"]) == (tid, "timeout")
    assert ok(tool(computer, sid, "cancel_task", thread_id=tid)) == {"thread_id": tid, "event": "cancelled", "task_status": "cancelled"}
    after = ok(tool(computer, sid, "read_thread", thread_id=tid))
    assert (after["status"], after["web_state"]["task_status"]) == ("idle", "cancelled")


@pytest.mark.parametrize("args,expected", [
    ({"message": "x", "mode": "high", "model": "fake-frontier-1"}, "cannot be combined with model"),
    ({"message": "x", "effort": "high"}, "effort requires model"),
    ({"message": "x", "model": "fake-fast-1", "effort": "max"}, "supports efforts"),
    ({"message": "x", "model": "gpt-unknown"}, "Unknown model"),
    ({"message": "x", "mode": "turbo"}, "must be one of"),
    ({"mode": "light"}, "message is required"),
    ({"message": "x", "thread_id": "nope"}, "Thread not found"),
])
def test_computer_validates_message_mode_model_and_effort(computer, args, expected):
    assert expected in failed(tool(computer, open_session(computer), "call_perplexity_computer", **args))


def test_computer_answers_inside_the_call_when_the_work_is_quick():
    with FakeMCPServer("perplexity", polls=0) as fake:
        done = ok(tool(fake, open_session(fake), "call_perplexity_computer", message="Quick one", mode="light"))
        assert (done["event"], done["task_status"]) == ("complete", "completed")
        assert "[1]" in done["text"] and len(done["sources"]) == 2 and done["files"] == ["report.md"]


# --- modes and recording ---

def test_error_mode_returns_is_error_and_unauthorized_mode_refuses_a_good_token(replit):
    sid = open_session(replit)
    replit.mode = "error"
    assert "failed to run list_apps" in failed(tool(replit, sid, "list_apps"))
    assert legacy(replit, sid, "tools/list")[0] == 200  # only tool calls fail
    replit.mode = "unauthorized"
    status, h, _ = post(replit, request("tools/list"), session=sid, version=LEGACY)
    assert status == 401 and h["www-authenticate"].startswith("Bearer resource_metadata=")


def test_drop_mode_closes_the_connection_mid_json_response(replit):
    sid = open_session(replit)
    replit.mode = "drop"
    with pytest.raises(http.client.IncompleteRead):
        legacy(replit, sid, "tools/call", {"name": "list_apps", "arguments": {}})


def test_drop_mode_ends_an_sse_stream_before_the_response():
    with FakeMCPServer("replit", stream=True) as fake:
        sid = open_session(fake)
        fake.mode = "drop"
        status, _, raw = post(fake, request("tools/call", {"name": "list_apps", "arguments": {}}), session=sid, version=LEGACY)
        assert status == 200 and [e for e in sse_events(raw) if e.get("data")] == []  # primed, then cut: no message arrives


def test_slow_mode_outlasts_a_short_client_timeout_but_stays_bounded():
    with FakeMCPServer("replit", slow_s=0.4) as fake:
        sid = open_session(fake)
        fake.mode = "slow"
        with pytest.raises((TimeoutError, urllib.error.URLError)):
            legacy(fake, sid, "tools/call", {"name": "list_apps", "arguments": {}}, timeout=0.1)
        t0 = time.monotonic()
        assert ok(tool(fake, sid, "list_apps")) == {"apps": []}
        assert 0.35 <= time.monotonic() - t0 < 2
        fake.mode = "ok"
        t0 = time.monotonic()
        tool(fake, sid, "list_apps")
        assert time.monotonic() - t0 < 0.3


def test_every_request_is_recorded_with_lowercased_headers(replit):
    sid = open_session(replit)
    tool(replit, sid, "list_apps", limit=5)
    fetch("GET", replit.metadata_url)
    assert [(r["method"], r["path"], r["rpc_method"]) for r in replit.requests] == [
        ("POST", "/server/mcp", "initialize"), ("POST", "/server/mcp", "notifications/initialized"),
        ("POST", "/server/mcp", "tools/call"), ("GET", "/.well-known/oauth-protected-resource/server/mcp", None)]
    call = replit.requests[2]
    assert call["params"] == {"name": "list_apps", "arguments": {"limit": 5}}
    assert call["headers"]["authorization"] == f"Bearer {SENTINEL_TOKEN}" and call["headers"]["mcp-session-id"] == sid
    assert all(k == k.lower() for r in replit.requests for k in r["headers"])


# --- fake codex CLI ---

def clean_env(**extra: str) -> dict[str, str]:
    """The test process's environment without any key or mode a developer may have exported."""
    env = {k: v for k, v in os.environ.items() if k not in ("CODEX_API_KEY", "OPENAI_API_KEY", MODE_ENV)}
    return env | extra


def run_codex(fake, workdir: Path, last: Path, *, prompt: str = "Research the thing\nmore detail", env: dict[str, str] | None = None,
              flags: tuple[str, ...] = ()) -> subprocess.CompletedProcess[str]:
    cmd = [str(fake.path), "exec", "--json", "--skip-git-repo-check", "--sandbox", "workspace-write", "--ephemeral",
           "--ignore-user-config", "-m", "gpt-test", "-c", 'web_search="live"', "-C", str(workdir), "-o", str(last), *flags, "-"]
    return subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=10, env=env or clean_env())


def stream(stdout: str) -> list[dict]:
    return [json.loads(line) for line in stdout.splitlines()]


def shape(events: list[dict]) -> list[str]:
    return [e["type"] + (f":{e['item']['type']}" if "item" in e else "") for e in events]


@pytest.fixture
def codex_dirs(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "input.csv").write_text("a,b\n1,2\n")
    return tmp_path / "bin", work, tmp_path / "last_message.txt"


def test_codex_version_is_printed_and_recorded(tmp_path):
    fake = write_fake_codex(tmp_path / "bin")
    out = subprocess.run([str(fake.path), "--version"], capture_output=True, text=True, timeout=10, env=clean_env())
    assert (out.returncode, out.stdout) == (0, f"{VERSION}\n")
    assert [c["argv"] for c in fake.calls()] == [["--version"]]


def test_codex_ok_mode_streams_the_documented_events_usage_and_last_message(codex_dirs):
    bindir, work, last = codex_dirs
    out = run_codex(write_fake_codex(bindir), work, last)
    events = stream(out.stdout)
    assert out.returncode == 0 and shape(events) == [
        "thread.started", "turn.started", "item.completed:reasoning", "item.started:web_search", "item.completed:web_search",
        "item.completed:web_search", "item.started:command_execution", "item.completed:command_execution",
        "item.completed:agent_message", "turn.completed"]
    assert events[0] == {"type": "thread.started", "thread_id": THREAD_ID}
    assert events[5]["item"]["action"] == {"type": "open_page", "url": "https://example.org/fake-codex-source"}
    assert (events[6]["item"]["status"], events[7]["item"]["status"], events[7]["item"]["exit_code"]) == ("in_progress", "completed", 0)
    assert events[7]["item"]["aggregated_output"] == "input.csv\n"  # the command ran in the -C directory
    usage = events[-1]["usage"]
    assert usage == USAGE and {"input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"} <= set(usage)
    final = events[-2]["item"]["text"]
    assert last.read_text() == final and "Prompt received: Research the thing" in final
    assert sorted(p.name for p in work.iterdir()) == ["input.csv"]  # research mode writes nothing into the workspace


def test_codex_app_mode_creates_files_in_the_cd_directory(codex_dirs):
    bindir, work, last = codex_dirs
    events = stream(run_codex(write_fake_codex(bindir, mode="app"), work, last).stdout)
    assert {p.name: p.read_text() for p in work.iterdir() if p.name != "input.csv"} == APP_FILES
    change = next(e["item"] for e in events if e.get("item", {}).get("type") == "file_change")
    assert change["status"] == "completed"
    assert change["changes"] == [{"path": str((work / name).resolve()), "kind": "add"} for name in APP_FILES]
    assert "item.completed:todo_list" in shape(events) and shape(events)[-1] == "turn.completed"
    assert last.read_text().startswith("Built the app")


def test_codex_error_mode_fails_the_turn_and_exits_non_zero(codex_dirs):
    bindir, work, last = codex_dirs
    message = "stream error: quota exceeded, insufficient credits"
    out = run_codex(write_fake_codex(bindir, mode="error", error_message=message), work, last)
    events = stream(out.stdout)
    assert out.returncode == 1 and message in out.stderr
    assert events[-2:] == [{"type": "error", "message": message}, {"type": "turn.failed", "error": {"message": message}}]
    assert "turn.completed" not in shape(events) and not last.exists()


def test_codex_slow_mode_is_killed_at_the_callers_timeout(codex_dirs):
    bindir, work, last = codex_dirs
    fake = write_fake_codex(bindir, mode="slow", slow_s=10)
    t0 = time.monotonic()
    with subprocess.Popen([str(fake.path), "exec", "--json", "-C", str(work), "-o", str(last), "-"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=clean_env()) as proc:
        proc.stdin.write("slow prompt")
        proc.stdin.close()
        # Wait for the events rather than a fixed delay: macOS vets a new executable on first run (~0.4 s).
        assert [json.loads(proc.stdout.readline())["type"] for _ in range(2)] == ["thread.started", "turn.started"]
        with pytest.raises(subprocess.TimeoutExpired):
            proc.wait(timeout=0.3)  # the caller's cap
        proc.kill()
        rest = proc.stdout.read()
        proc.wait(timeout=5)
    assert time.monotonic() - t0 < 5 and proc.returncode != 0 and rest == "" and not last.exists()
    assert fake.calls()[0]["prompt"] == "slow prompt"  # recorded before the work, so a killed run leaves evidence


def test_codex_no_usage_mode_completes_without_a_usage_block(codex_dirs):
    bindir, work, last = codex_dirs
    out = run_codex(write_fake_codex(bindir, mode="no_usage"), work, last)
    assert out.returncode == 0 and stream(out.stdout)[-1] == {"type": "turn.completed"} and last.read_text()


def test_codex_records_flags_and_key_presence_but_never_the_key(codex_dirs, tmp_path):
    bindir, work, last = codex_dirs
    fake = write_fake_codex(bindir)
    key = "SENTINEL-KEY-codex-never-logged"
    out = run_codex(fake, work, last, env=clean_env(CODEX_API_KEY=key, CODEX_HOME=str(tmp_path / "codex-home")))
    run_codex(fake, work, last, env=clean_env(OPENAI_API_KEY=key))
    first, second = fake.calls()
    assert first["key_set"] == {"CODEX_API_KEY": True, "OPENAI_API_KEY": False}
    assert second["key_set"] == {"CODEX_API_KEY": False, "OPENAI_API_KEY": True}
    assert first["codex_home"] == str(tmp_path / "codex-home") and second["codex_home"] is None
    opts = first["options"]
    assert (opts["config"], opts["sandbox"], opts["model"], opts["cd"], opts["output_last_message"], opts["prompt"]) == (
        ['web_search="live"'], "workspace-write", "gpt-test", str(work), str(last), "-")
    assert opts["json"] and opts["ephemeral"] and opts["ignore_user_config"] and opts["skip_git_repo_check"]
    assert first["prompt"] == "Research the thing\nmore detail"
    for text in (fake.calls_path.read_text(), out.stdout, out.stderr, last.read_text()):
        assert key not in text


def test_codex_rejects_unknown_exec_flags_and_takes_its_mode_from_env_then_file(codex_dirs):
    bindir, work, last = codex_dirs
    fake = write_fake_codex(bindir)
    out = run_codex(fake, work, last, flags=("--search",))  # `exec` has no --search: LC-4
    assert out.returncode == 2 and "unexpected argument '--search' found" in out.stderr and out.stdout == ""
    no_json = subprocess.run([str(fake.path), "exec", "-"], input="p", capture_output=True, text=True, timeout=10, env=clean_env())
    assert no_json.returncode == 2 and "--json" in no_json.stderr
    top = subprocess.run([str(fake.path), "-c", 'web_search="live"', "exec", "--json", "-C", str(work), "-"], input="p",
                         capture_output=True, text=True, timeout=10, env=clean_env())
    assert top.returncode == 0 and fake.calls()[-1]["options"]["config"] == ['web_search="live"']
    assert run_codex(fake, work, last, env=clean_env(**{MODE_ENV: "no_usage"})).stdout.splitlines()[-1] == '{"type": "turn.completed"}'
    fake.set_mode("error")
    assert run_codex(fake, work, last).returncode == 1
    assert run_codex(fake, work, last, env=clean_env(**{MODE_ENV: "ok"})).returncode == 0  # the env var wins over the file
    with pytest.raises(ValueError):
        fake.set_mode("flaky")
