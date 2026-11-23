"""M2.5: the MCP client (both protocol eras, JSON and SSE, 401, failures) and the OAuth sign-in (PKCE, state, refresh).

The MCP side runs against tests/fakes/mcp.py. That fake serves only the 401 challenge and the protected-resource
metadata, so a minimal authorization server lives here (``FakeAuthServer``), and a thread plays the person's
browser. Nothing leaves 127.0.0.1 and every token is a sentinel.
"""
from __future__ import annotations

import base64
import hashlib
import json
import stat
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest

from fakes.mcp import LEGACY_VERSIONS, MODERN_VERSIONS, SENTINEL_TOKEN, FakeMCPServer
from harness import mcp_client
from harness.home import home
from harness.mcp_client import (AuthRequired, CapReached, McpClient, McpError, McpRun, McpTimeout, ToolFailed, ToolResult,
                                http_request, parse_challenge)
from harness.mcp_oauth import McpAuth
from harness.targets import AuthError

LEGACY, MODERN = LEGACY_VERSIONS[0], MODERN_VERSIONS[0]
SECRETS = ("SENTINEL-MCP-TOKEN", "SENTINEL-REFRESH", "SENTINEL-CODE", "SENTINEL-ACCESS")


def client(fake: FakeMCPServer, token: str | None = SENTINEL_TOKEN, timeout: float = 5.0) -> McpClient:
    return McpClient(fake.url, lambda: token, timeout=timeout)


def posts(fake: FakeMCPServer) -> list[dict[str, Any]]:
    return [r for r in fake.requests if r["method"] == "POST"]


def assert_no_secret(*texts: str) -> None:
    for text in texts:
        assert not any(s in text for s in SECRETS), text


# --- protocol eras ---

def test_a_dual_era_server_is_spoken_to_in_the_stateless_protocol():
    with FakeMCPServer("replit") as fake, client(fake) as c:
        tools = c.tools_list()
        result = c.tools_call("list_apps", {"limit": 5})
    assert (c.era, c.version, c.server_info["name"]) == ("modern", MODERN, "fake-replit-mcp")
    assert len(tools) == 8 and result == ToolResult([{"type": "text", "text": '{"apps": []}'}], False, {"apps": []})
    discover, listing, call = posts(fake)
    assert [r["rpc_method"] for r in (discover, listing, call)] == ["server/discover", "tools/list", "tools/call"]
    assert call["headers"]["mcp-protocol-version"] == MODERN and call["headers"]["mcp-method"] == "tools/call"
    assert call["headers"]["mcp-name"] == "list_apps" and call["params"]["_meta"]["io.modelcontextprotocol/protocolVersion"] == MODERN
    assert all("mcp-session-id" not in r["headers"] and r["headers"]["authorization"] == f"Bearer {SENTINEL_TOKEN}" for r in posts(fake))
    assert not [r for r in fake.requests if r["method"] == "DELETE"]  # nothing to end in the stateless protocol


def test_a_legacy_server_gets_the_handshake_and_the_session_on_every_later_request():
    with FakeMCPServer("replit", eras=("legacy",)) as fake:
        with client(fake) as c:
            assert len(c.tools_list()) == 8
            assert c.tools_call("list_apps", {}).payload() == {"apps": []}
            sid = c._session
        assert (c.era, c.version, c.server_info["name"]) == ("legacy", LEGACY, "fake-replit-mcp")
        methods = [r["rpc_method"] for r in posts(fake)]
        assert methods == ["server/discover", "initialize", "notifications/initialized", "tools/list", "tools/call"]
        later = posts(fake)[3:]
        assert all(r["headers"]["mcp-session-id"] == sid and r["headers"]["mcp-protocol-version"] == LEGACY for r in later)
        assert fake.requests[-1]["method"] == "DELETE" and fake.sessions == {}  # close() ended the session


def test_a_modern_only_server_needs_no_handshake():
    with FakeMCPServer("perplexity", eras=("modern",)) as fake, client(fake) as c:
        assert {t["name"] for t in c.tools_list()} >= {"call_perplexity_computer", "read_thread"}
    assert [r["rpc_method"] for r in posts(fake)] == ["server/discover", "tools/list"]


def test_an_unsupported_version_falls_back_to_a_legacy_version_the_server_names(monkeypatch):
    monkeypatch.setattr(mcp_client, "MODERN_VERSIONS", ("2099-01-01",))  # a future client meeting today's server
    with FakeMCPServer("replit") as fake, client(fake) as c:
        c.connect()
        assert (c.era, c.version) == ("legacy", LEGACY)


@pytest.mark.parametrize("eras", [("modern",), ("legacy",)])
def test_sse_answers_are_read_in_both_eras(eras):
    with FakeMCPServer("replit", eras=eras, stream=True) as fake, client(fake) as c:
        assert c.tools_call("list_apps", {}).payload() == {"apps": []}
        assert len(c.tools_list()) == 8


def test_a_forgotten_session_is_renewed_once():
    with FakeMCPServer("replit", eras=("legacy",)) as fake, client(fake) as c:
        c.connect()
        fake.sessions.clear()  # the server restarted
        assert len(c.tools_list()) == 8
        assert [r["rpc_method"] for r in posts(fake)].count("initialize") == 2


# --- failures ---

def test_401_raises_auth_required_with_the_metadata_url():
    with FakeMCPServer("replit") as fake:
        with pytest.raises(AuthRequired) as none:
            client(fake, token=None).connect()
        with pytest.raises(AuthRequired) as wrong:
            client(fake, token="SENTINEL-MCP-TOKEN-wrong").tools_list()
        c = client(fake)
        c.connect()
        fake.mode = "unauthorized"
        with pytest.raises(AuthRequired) as lapsed:
            c.tools_call("list_apps", {})
    assert none.value.resource_metadata == fake.metadata_url and none.value.challenge.get("error") is None
    assert wrong.value.resource_metadata == fake.metadata_url and wrong.value.challenge["error"] == "invalid_token"
    assert lapsed.value.status == 401 and "invalid_token" in str(lapsed.value)
    assert_no_secret(str(none.value), str(wrong.value), str(lapsed.value))


def test_a_failing_tool_is_is_error_and_an_unknown_tool_a_protocol_error():
    with FakeMCPServer("replit") as fake, client(fake) as c:
        fake.mode = "error"
        failed = c.tools_call("list_apps", {})
        assert failed.is_error and failed.structured is None and "failed to run list_apps" in failed.text()
        fake.mode = "ok"
        assert c.tools_call("list_apps", {"limit": 99}).is_error  # bad arguments: a tool error the caller can fix
        with pytest.raises(McpError) as unknown:
            c.tools_call("delete_everything", {})
    assert unknown.value.code == -32602 and unknown.value.status == 200


@pytest.mark.parametrize("stream,why", [(False, "the connection closed after"), (True, "the stream ended before the response")])
def test_a_dropped_answer_is_an_mcp_error(stream, why):
    with FakeMCPServer("replit", stream=stream) as fake, client(fake) as c:
        c.connect()
        fake.mode = "drop"
        with pytest.raises(McpError) as dropped:
            c.tools_call("list_apps", {})
    assert not isinstance(dropped.value, McpTimeout) and str(dropped.value).startswith(f"tools/call list_apps: {why}")
    assert_no_secret(str(dropped.value))


def test_a_slow_answer_times_out_within_the_bound():
    with FakeMCPServer("replit", mode="slow", slow_s=3.0) as fake, client(fake) as c:
        t0 = time.monotonic()
        with pytest.raises(McpTimeout):
            c.tools_call("list_apps", {}, timeout=0.3)
        assert time.monotonic() - t0 < 1.5


def test_http_request_bounds_the_body_and_keeps_signed_links_out_of_errors():
    with FakeMCPServer("perplexity") as fake:
        reply = http_request("GET", f"{fake.base}/sources/1", max_bytes=10)
        assert reply.status == 200 and reply.truncated and len(reply.body) == 10
        assert http_request("GET", f"{fake.base}/nowhere").status == 404
    with pytest.raises(McpError) as gone:
        http_request("GET", f"{fake.base}/downloads/x?signature=SENTINEL-ACCESS-sig", timeout=1)
    assert "signature" not in str(gone.value)


def test_parse_challenge_reads_quoted_and_bare_parameters():
    header = 'Bearer resource_metadata="https://h/.well-known/oauth-protected-resource/mcp", error=insufficient_scope, scope="a b"'
    assert parse_challenge(header) == {"resource_metadata": "https://h/.well-known/oauth-protected-resource/mcp",
                                       "error": "insufficient_scope", "scope": "a b"}
    assert parse_challenge("Basic realm=x") == {} and parse_challenge(None) == {}


# --- a capped run ---

class _Scripted:
    """A client stand-in that answers each call from a script (a result or an exception)."""
    era = None

    def __init__(self, *script: Any):
        self.script = list(script)

    def tools_call(self, name: str, arguments: dict, timeout: float | None = None) -> ToolResult:
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def _ok(payload: dict) -> ToolResult:
    return ToolResult([{"type": "text", "text": json.dumps(payload)}], False, None)


def test_a_poll_lost_in_transport_is_retried_and_a_tool_error_is_not(tmp_path):
    run = McpRun(_Scripted(McpError("dropped"), _ok({"status": "building"}), _ok({"status": "ready"})), 10, tmp_path,
                 call_timeout_s=1, sleep=lambda s: None)
    payload, polls, done = run.poll("ask_question", {}, lambda p: p.get("status") == "ready", interval_s=0, max_polls=5)
    assert (payload, polls, done) == ({"status": "ready"}, 3, True)
    assert [json.loads(line)["outcome"] for line in (tmp_path / "calls.jsonl").read_text().splitlines()] == ["failed", "ok", "ok"]
    failing = McpRun(_Scripted(ToolResult([{"type": "text", "text": "no such app"}], True, None)), 10, tmp_path, call_timeout_s=1)
    with pytest.raises(ToolFailed, match="no such app"):
        failing.poll("ask_question", {}, lambda p: True, interval_s=0, max_polls=5)


def test_a_call_cut_by_the_cap_is_cap_reached_and_a_capture_call_is_not(tmp_path):
    with FakeMCPServer("replit", mode="slow", slow_s=3.0) as fake:
        run = McpRun(client(fake), 0.3, tmp_path, call_timeout_s=5, capture_timeout_s=0.2)
        with pytest.raises(CapReached):
            run.call("list_apps", {})
        with pytest.raises(McpTimeout):  # after the cap only capture calls run, each within its own bound
            run.call("list_apps", {}, capture=True)
        with pytest.raises(CapReached):
            run.call("list_apps", {})


# --- OAuth: a minimal authorization server ---

def _s256(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


class FakeAuthServer:
    """Metadata (RFC 8414 or OpenID), registration (RFC 7591), authorize (302 back), token (code+PKCE, rotating refresh)."""

    def __init__(self, *, metadata: str = "oauth", pkce: bool = True, refresh_delay_s: float = 0.0):
        self.metadata_kind, self.pkce, self.refresh_delay_s = metadata, pkce, refresh_delay_s
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _AuthHandler)
        self.server.fake = self  # type: ignore[attr-defined]
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.issuer = f"{self.base}/oidc"
        self.registered: list[dict] = []
        self.authorized: list[dict] = []
        self.codes: dict[str, dict] = {}
        self.grants: list[dict] = []
        self.refresh_token: str | None = None
        self.refreshes = 0
        self.lock = threading.Lock()
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    def metadata(self) -> dict:
        p = self.issuer
        return {"issuer": p, "authorization_endpoint": f"{p}/authorize", "token_endpoint": f"{p}/token",
                "registration_endpoint": f"{p}/register", "response_types_supported": ["code"],
                "grant_types_supported": ["authorization_code", "refresh_token"],
                "code_challenge_methods_supported": ["S256"] if self.pkce else []}

    def token(self, form: dict[str, str]) -> tuple[int, dict]:
        with self.lock:
            self.grants.append(form)
            if form.get("grant_type") == "authorization_code":
                asked = self.codes.pop(form.get("code", ""), None)
                if (asked is None or form.get("redirect_uri") != asked["redirect_uri"] or form.get("client_id") != asked["client_id"]
                        or _s256(form.get("code_verifier", "")) != asked["code_challenge"] or form.get("resource") != asked["resource"]):
                    return 400, {"error": "invalid_grant"}
                return 200, self._issue(SENTINEL_TOKEN, asked.get("scope"))
            if form.get("grant_type") == "refresh_token":
                if form.get("refresh_token") != self.refresh_token:  # rotation: a spent token is refused (and echoed, to test redaction)
                    return 400, {"error": "invalid_grant", "error_description": f"refresh token {form.get('refresh_token')} was already used"}
                time.sleep(self.refresh_delay_s)  # widens the window two callers could race in
                self.refreshes += 1
                return 200, self._issue(f"SENTINEL-ACCESS-{self.refreshes}", None)
            return 400, {"error": "unsupported_grant_type"}

    def _issue(self, access: str, scope: str | None) -> dict:
        self.refresh_token = f"SENTINEL-REFRESH-{self.refreshes + 1}"
        return {"access_token": access, "token_type": "Bearer", "expires_in": 3600, "refresh_token": self.refresh_token,
                **({"scope": scope} if scope else {})}

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class _AuthHandler(BaseHTTPRequestHandler):
    def log_message(self, *args: object) -> None:
        pass

    @property
    def fake(self) -> FakeAuthServer:
        return self.server.fake  # type: ignore[attr-defined]

    def do_GET(self) -> None:
        u = urlsplit(self.path)
        served = {"oauth": "/.well-known/oauth-authorization-server/oidc", "openid": "/oidc/.well-known/openid-configuration"}
        if u.path == served[self.fake.metadata_kind]:
            return self._json(200, self.fake.metadata())
        if u.path == "/oidc/authorize":
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            self.fake.authorized.append(q)
            client = next((c for c in self.fake.registered if c["client_id"] == q.get("client_id")), None)
            if not client or q.get("redirect_uri") not in client["redirect_uris"] or q.get("code_challenge_method") != "S256":
                return self._json(400, {"error": "invalid_request"})
            code = f"SENTINEL-CODE-{len(self.fake.authorized)}"
            self.fake.codes[code] = q
            self.send_response(302)
            self.send_header("Location", f"{q['redirect_uri']}?{urlencode({'code': code, 'state': q['state']})}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("content-length") or 0)).decode()
        if self.path == "/oidc/register":
            doc = json.loads(raw)
            client = {**doc, "client_id": f"SENTINEL-CLIENT-{len(self.fake.registered) + 1}"}
            self.fake.registered.append(client)
            return self._json(201, client)
        if self.path == "/oidc/token":
            return self._json(*self.fake.token({k: v[0] for k, v in parse_qs(raw).items()}))
        self._json(404, {"error": "not_found"})

    def _json(self, status: int, doc: dict) -> None:
        body = json.dumps(doc).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def oauth():
    """The Replit fake MCP server whose metadata points at a local authorization server."""
    auth_server = FakeAuthServer()
    with FakeMCPServer("replit") as fake:
        fake.personality.authorization_servers = (auth_server.issuer,)
        yield fake, auth_server
    auth_server.close()


def browser(forge_state: str | None = None) -> tuple[Any, dict]:
    """A person's browser, in its own thread as a real one runs apart from the eval: opens the URL and follows the
    redirect back; ``forge_state`` instead calls the redirect URI directly, as a cross-site attacker would."""
    seen: dict[str, Any] = {}

    def visit(url: str) -> None:
        if forge_state is not None:
            redirect = parse_qs(urlsplit(url).query)["redirect_uri"][0]
            url = f"{redirect}?{urlencode({'code': 'SENTINEL-CODE-forged', 'state': forge_state})}"
        with urllib.request.urlopen(url, timeout=5) as page:
            seen["page"] = page.read().decode()

    def notify(url: str) -> None:
        seen["url"] = url
        threading.Thread(target=visit, args=(url,), daemon=True).start()

    return notify, seen


@pytest.mark.parametrize("metadata", ["oauth", "openid"])
def test_sign_in_discovers_registers_and_exchanges_the_code_with_pkce(metadata, capsys):
    auth_server = FakeAuthServer(metadata=metadata)
    with FakeMCPServer("replit") as fake:
        fake.personality.authorization_servers = (auth_server.issuer,)
        auth = McpAuth("replit-agent", fake.url)
        notify, seen = browser()
        granted = auth.login(notify, timeout_s=5)
        assert len(client(fake, token=auth.access_token()).tools_list()) == 8  # the token works on the MCP server
    auth_server.close()

    (registered,), (asked,) = auth_server.registered, auth_server.authorized
    redirect = registered["redirect_uris"][0]
    assert redirect.startswith("http://127.0.0.1:") and redirect.endswith("/callback") and registered["token_endpoint_auth_method"] == "none"
    assert asked["redirect_uri"] == redirect and asked["code_challenge_method"] == "S256" and len(asked["state"]) >= 22
    assert asked["resource"] == fake.url and asked["scope"] == "apps:read apps:write offline_access"  # from the resource metadata
    (exchange,) = auth_server.grants
    assert 43 <= len(exchange["code_verifier"]) <= 128 and _s256(exchange["code_verifier"]) == asked["code_challenge"]
    assert exchange["resource"] == fake.url and exchange["redirect_uri"] == redirect and "Sign-in received" in seen["page"]

    stored = home().auth / "mcp-replit-agent.json"
    assert stat.S_IMODE(stored.stat().st_mode) == 0o600 and stat.S_IMODE(stored.parent.stat().st_mode) == 0o700
    tokens = json.loads(stored.read_text())
    assert (tokens["access_token"], tokens["refresh_token"], tokens["client_id"]) == (SENTINEL_TOKEN, "SENTINEL-REFRESH-1", "SENTINEL-CLIENT-1")
    assert tokens["resource"] == fake.url and tokens["token_endpoint"] == f"{auth_server.issuer}/token"
    assert granted["issuer"] == auth_server.issuer and granted["scope"] == "apps:read apps:write offline_access"
    out = capsys.readouterr()
    assert_no_secret(json.dumps(granted), out.out, out.err)


def test_a_forged_state_is_refused_and_no_code_is_exchanged(oauth):
    fake, auth_server = oauth
    auth = McpAuth("replit-agent", fake.url)
    notify, _ = browser(forge_state="SENTINEL-state-forged")
    with pytest.raises(AuthError, match="wrong state") as refused:
        auth.login(notify, timeout_s=5)
    assert auth_server.grants == [] and not auth.signed_in()
    assert_no_secret(str(refused.value))


def test_sign_in_waits_a_bounded_time_and_frees_its_port(oauth):
    fake, _ = oauth
    seen: dict[str, str] = {}
    t0 = time.monotonic()
    with pytest.raises(AuthError, match="not completed"):
        McpAuth("replit-agent", fake.url).login(lambda url: seen.update(url=url), timeout_s=0.3)
    assert time.monotonic() - t0 < 3
    redirect = parse_qs(urlsplit(seen["url"]).query)["redirect_uri"][0]
    with pytest.raises(McpError):  # the one-shot listener is gone
        http_request("GET", redirect, timeout=1)


def test_a_server_without_pkce_or_for_another_resource_is_refused():
    no_pkce = FakeAuthServer(pkce=False)
    with FakeMCPServer("replit") as fake:
        fake.personality.authorization_servers = (no_pkce.issuer,)
        with pytest.raises(AuthError, match="S256"):
            McpAuth("replit-agent", fake.url).login(lambda url: None, timeout_s=1)
        fake.resource_metadata = lambda: {"resource": "https://elsewhere.example/server/mcp",  # type: ignore[method-assign]
                                          "authorization_servers": [no_pkce.issuer]}
        with pytest.raises(AuthError, match="refusing"):
            McpAuth("replit-agent", fake.url).login(lambda url: None, timeout_s=1)
    no_pkce.close()
    assert no_pkce.registered == []


def _expired(auth: McpAuth, auth_server: FakeAuthServer, refresh: str) -> None:
    auth_server.refresh_token = refresh
    auth.store.write({"access_token": "SENTINEL-ACCESS-old", "refresh_token": refresh, "expires_at": time.time() - 10,
                      "token_endpoint": f"{auth_server.issuer}/token", "resource": "http://127.0.0.1:9/server/mcp",
                      "client_id": "SENTINEL-CLIENT-1"})


def test_parallel_callers_refresh_once_and_keep_the_rotated_token():
    auth_server = FakeAuthServer(refresh_delay_s=0.2)
    auth = McpAuth("replit-agent", "http://127.0.0.1:9/server/mcp")
    _expired(auth, auth_server, "SENTINEL-REFRESH-0")
    got: list[str] = []
    callers = [threading.Thread(target=lambda: got.append(McpAuth("replit-agent", auth.server_url).access_token())) for _ in range(6)]
    for t in callers:
        t.start()
    for t in callers:
        t.join(10)
    auth_server.close()
    assert auth_server.refreshes == 1 and got == ["SENTINEL-ACCESS-1"] * 6
    (grant,) = auth_server.grants
    assert grant["refresh_token"] == "SENTINEL-REFRESH-0" and grant["resource"] == auth.server_url and grant["client_id"] == "SENTINEL-CLIENT-1"
    assert auth.store.read()["refresh_token"] == auth_server.refresh_token != "SENTINEL-REFRESH-0"  # the rotated token replaced the spent one


def test_a_spent_refresh_token_asks_for_sign_in_without_leaking_it():
    auth_server = FakeAuthServer()
    auth = McpAuth("replit-agent", "http://127.0.0.1:9/server/mcp")
    _expired(auth, auth_server, "SENTINEL-REFRESH-current")
    auth.store.write({**auth.store.read(), "refresh_token": "SENTINEL-REFRESH-spent"})
    with pytest.raises(AuthError, match="cueval mcp login --system replit-agent") as expired:
        auth.access_token()
    auth_server.close()
    assert "invalid_grant" in str(expired.value)
    assert_no_secret(str(expired.value))


def test_not_signed_in_names_the_login_command():
    auth = McpAuth("perplexity-computer-mcp", "http://127.0.0.1:9/rest/computer/mcp")
    assert not auth.signed_in()
    with pytest.raises(AuthError, match="cueval mcp login --system perplexity-computer-mcp"):
        auth.access_token()


@pytest.mark.parametrize("url", ["http://example.com/mcp", "ftp://example.com/x", "file:///etc/hosts"])
def test_plain_http_leaves_this_machine_never(url):
    with pytest.raises(McpError, match="HTTPS only"):
        mcp_client.http_request("GET", url, headers={"Authorization": "Bearer " + SENTINEL_TOKEN})


def test_a_redirect_to_plain_http_elsewhere_is_refused_before_it_is_followed():
    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(302)
            self.send_header("Location", "http://example.com/steal")
            self.end_headers()

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Redirect)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with pytest.raises(McpError, match="refused a redirect"):
            mcp_client.http_request("GET", f"http://127.0.0.1:{server.server_address[1]}/page")
    finally:
        server.shutdown()
