"""A small MCP client for the Streamable HTTP transport, for the adapters that drive vendors' MCP servers.

Replit and Perplexity Computer publish official MCP servers (decover-eval PLAN M2.5, M2.5b). A vendor may serve
either protocol era, so the client tries the newest first and falls back the way an older server refuses it:

- 2026-07-28 (stateless): every request carries the protocol version in ``params._meta`` and mirrors it, the
  method and the tool name in ``MCP-Protocol-Version`` / ``Mcp-Method`` / ``Mcp-Name`` headers; results carry
  ``resultType``. ``server/discover`` is the probe.
- 2025-11-25 and older: ``initialize`` then ``notifications/initialized``; the ``Mcp-Session-Id`` the server
  mints goes on every later request, and a 404 on it means the session is gone (start a new one, once).

A server answers a POST with one JSON object or an SSE stream (its choice), so both are read and the JSON-RPC
response whose id matches is taken. Every exchange is bounded in time and size. A 401 raises ``AuthRequired``
carrying the RFC 9728 resource-metadata URL from ``WWW-Authenticate`` (where sign-in starts); transport
failures raise ``McpError``. No message ever contains the bearer token. Pages and downloads the vendors hand
back (a published app, an asset link) are fetched with ``http_request``, never with the token.

``McpRun`` is one capped run over a client: every call ends by the run's deadline and is logged to
``raw/calls.jsonl``, and status tools are polled at a bounded interval.
"""
from __future__ import annotations

import base64
import http.client
import itertools
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, NamedTuple, Optional

from .adapters.decover_chat import parse_sse

MODERN_VERSIONS = ("2026-07-28",)
LEGACY_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")  # newest first
META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CLIENT_INFO = "io.modelcontextprotocol/clientInfo"
META_CLIENT_CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"
METHOD_NOT_FOUND, HEADER_MISMATCH, UNSUPPORTED_VERSION = -32601, -32020, -32022
ACCEPT = "application/json, text/event-stream"
CLIENT_INFO = {"name": "cueval", "version": "2.0.0"}
MAX_RESPONSE_BYTES = 16 * 1024 * 1024
MAX_LIST_PAGES = 20


class McpError(RuntimeError):
    """An MCP exchange failed. ``status`` is the HTTP status and ``code`` the JSON-RPC error code, when known.

    The message is redacted: it never contains the bearer token.
    """

    def __init__(self, message: str, *, status: int | None = None, code: int | None = None, data: Any = None):
        super().__init__(message)
        self.status, self.code, self.data = status, code, data


class McpTimeout(McpError):
    """No complete answer within the exchange's time bound."""


class AuthRequired(McpError):
    """HTTP 401: sign in (again). ``challenge`` holds the ``WWW-Authenticate`` parameters (RFC 6750 section 3)."""

    def __init__(self, message: str, challenge: dict[str, str]):
        super().__init__(message, status=401)
        self.challenge = challenge

    @property
    def resource_metadata(self) -> str | None:
        """Where OAuth discovery starts (RFC 9728 section 5.1), if the server named it."""
        return self.challenge.get("resource_metadata")


class ToolFailed(RuntimeError):
    """A tool answered with ``isError``: it ran and failed, and its text says why (spec: Tools, Error Handling)."""


class CapReached(RuntimeError):
    """The run's cap (its deadline, or its poll budget) arrived before the work finished."""


class ToolResult(NamedTuple):
    content: list[dict]
    is_error: bool
    structured: dict | None

    def text(self) -> str:
        return "\n".join(str(c.get("text", "")) for c in self.content if c.get("type") == "text")

    def payload(self) -> dict:
        """The tool's data: ``structuredContent`` when given, else the text parsed as a JSON object, else ``{"text": …}``."""
        if self.structured is not None:
            return self.structured
        text = self.text()
        try:
            data = json.loads(text)
        except ValueError:
            return {"text": text}
        return data if isinstance(data, dict) else {"text": text}


class HttpReply(NamedTuple):
    status: int
    headers: dict[str, str]  # lowercased names
    body: bytes
    truncated: bool  # the body was longer than the bound and was cut


def redact(text: str, secrets: tuple[Optional[str], ...]) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "[redacted]")
    return text


_AUTH_PARAM = re.compile(r'([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*("(?:[^"\\]|\\.)*"|[^\s,]+)')


def parse_challenge(header: str | None) -> dict[str, str]:
    """The auth-params of a ``Bearer`` challenge: ``resource_metadata``, ``error``, ``scope`` …"""
    text = header or ""
    start = text.lower().find("bearer")
    if start < 0:
        return {}
    params = _AUTH_PARAM.findall(text[start + len("bearer"):])
    return {k.lower(): (v[1:-1].replace('\\"', '"') if v.startswith('"') else v) for k, v in params}


def _lower(headers: Any) -> dict[str, str]:
    return {k.lower(): v for k, v in headers.items()}


def _header_value(value: str) -> str:
    """A header-safe value: non-ASCII uses the spec's ``=?base64?…?=`` form (used for ``Mcp-Name``)."""
    return value if value.isascii() else "=?base64?" + base64.b64encode(value.encode()).decode() + "?="


@contextmanager
def _guard(what: str, secrets: tuple[Optional[str], ...]) -> Iterator[None]:
    """Transport failures as McpError (McpTimeout for time-outs), with secrets removed from the message."""
    try:
        yield
    except TimeoutError:
        raise McpTimeout(f"{what}: no answer within the time bound") from None
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise McpTimeout(f"{what}: no answer within the time bound") from None
        raise McpError(redact(f"{what}: {e.reason}", secrets)) from None
    except (http.client.HTTPException, OSError) as e:
        raise McpError(redact(f"{what}: connection failed ({type(e).__name__}: {e})", secrets)) from None


#: Plain HTTP is allowed to this machine only (the local slot, test fakes, the OAuth loopback listener).
LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")


def _allowed_url(url: str) -> bool:
    parts = urllib.parse.urlsplit(url)
    return parts.scheme == "https" or (parts.scheme == "http" and (parts.hostname or "") in LOOPBACK_HOSTS)


class _HttpsRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to a URL the first request could have gone to: never a downgrade to plain HTTP,
    which would send a bearer token or an authorization code in the clear."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001 (urllib's signature)
        if not _allowed_url(newurl):
            raise McpError(f"{req.get_method()} {req.full_url.split('?')[0]}: refused a redirect to a non-HTTPS URL")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpsRedirects)


def _open(req: urllib.request.Request, timeout: float) -> Any:
    """The response, or the HTTPError for a 4xx/5xx: an answer the caller reads, not a transport failure.
    HTTPS only, except to this machine."""
    if not _allowed_url(req.full_url):
        raise McpError(f"{req.get_method()} {req.full_url.split('?')[0]}: HTTPS only (plain HTTP only to this machine)")
    try:
        return _OPENER.open(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        return e


def _read_body(resp: Any, max_bytes: int, what: str) -> tuple[bytes, bool]:
    """The body up to the bound, and whether it was longer. ``read(amt)`` returns a short body when the connection
    closes early (http.client keeps that quiet for compatibility), so a body short of its Content-Length is a drop."""
    data = resp.read(max_bytes + 1)
    expected = str(resp.headers.get("content-length") or "")
    if expected.isdigit() and len(data) < min(int(expected), max_bytes + 1):
        raise McpError(f"{what}: the connection closed after {len(data)} of {expected} bytes")
    return data[:max_bytes], len(data) > max_bytes


def http_request(method: str, url: str, *, body: bytes | None = None, headers: dict[str, str] | None = None,
                 timeout: float = 30.0, max_bytes: int = MAX_RESPONSE_BYTES, secrets: tuple[Optional[str], ...] = ()) -> HttpReply:
    """One bounded HTTP exchange without MCP framing (OAuth documents and tokens, published pages, downloads).

    Error statuses are returned so callers can read OAuth errors; transport failures raise McpError.
    """
    what = f"{method} {url.split('?')[0]}"  # a query string may be a signed link: never in a message
    try:
        req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    except ValueError:
        raise McpError(f"{what}: not a URL that can be fetched") from None
    with _guard(what, secrets):
        with _open(req, timeout) as resp:
            data, truncated = _read_body(resp, max_bytes, what)
            return HttpReply(resp.getcode(), _lower(resp.headers), data, truncated)


def _bounded_lines(resp: Any, deadline: float, max_bytes: int, what: str) -> Iterator[bytes]:
    """An SSE stream's lines, stopped at the deadline or the size bound (a stream may stay open after its answer)."""
    total = 0
    while True:
        if time.monotonic() > deadline:
            raise McpTimeout(f"{what}: no answer within the time bound")
        line = resp.readline(max_bytes + 1 - total)
        if not line:
            return
        total += len(line)
        if total > max_bytes:
            raise McpError(f"{what}: the response is larger than {max_bytes} bytes")
        yield line


def _from_sse(resp: Any, rid: int, deadline: float, max_bytes: int, what: str) -> dict:
    """The JSON-RPC response with id ``rid``; other events (priming, notifications, requests never invited) are skipped."""
    for _, data, _ in parse_sse(_bounded_lines(resp, deadline, max_bytes, what)):
        try:
            msg = json.loads(data) if data else None
        except ValueError:
            continue
        if isinstance(msg, dict) and msg.get("id") == rid and ("result" in msg or "error" in msg):
            return msg
    raise McpError(f"{what}: the stream ended before the response arrived")


def _from_json(resp: Any, max_bytes: int, what: str) -> dict | None:
    raw, truncated = _read_body(resp, max_bytes, what)
    if truncated:
        raise McpError(f"{what}: the response is larger than {max_bytes} bytes")
    try:
        msg = json.loads(raw)
    except ValueError:
        return None
    return msg if isinstance(msg, dict) else None


class McpClient:
    """One MCP server. ``token`` is asked for the bearer token on every request (None: send no Authorization)."""

    def __init__(self, url: str, token: Callable[[], Optional[str]], *, timeout: float = 30.0,
                 max_bytes: int = MAX_RESPONSE_BYTES):
        self.url, self._token, self.timeout, self.max_bytes = url, token, timeout, max_bytes
        self.era: str | None = None  # "modern" | "legacy", once connected
        self.version: str | None = None
        self.server_info: dict = {}
        self._session: str | None = None
        self._ids = itertools.count(1)

    def __enter__(self) -> McpClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # --- public ---

    def connect(self, timeout: float | None = None) -> None:
        """Agree the protocol once: the stateless 2026-07-28 protocol first, else the initialize handshake."""
        if self.era:
            return
        try:
            result = self._exchange("server/discover", {}, era="modern", version=MODERN_VERSIONS[0], timeout=timeout)
        except McpError as e:
            legacy = self._legacy_fallback(e)
            if legacy is None:
                raise
            self._initialize(legacy, timeout)
            return
        self.era, self.version = "modern", MODERN_VERSIONS[0]
        self.server_info = (result.get("_meta") or {}).get(META_SERVER_INFO) or {}

    def tools_list(self, timeout: float | None = None) -> list[dict]:
        """Every tool the server lists, following pages (bounded)."""
        tools: list[dict] = []
        cursor = None
        for _ in range(MAX_LIST_PAGES):
            result = self._request("tools/list", {"cursor": cursor} if cursor else None, timeout)
            tools += result.get("tools") or []
            cursor = result.get("nextCursor")
            if not cursor:
                return tools
        raise McpError(f"tools/list: more than {MAX_LIST_PAGES} pages")

    def tools_call(self, name: str, arguments: dict, timeout: float | None = None) -> ToolResult:
        """Call a tool. A tool that ran and failed is ``is_error``; a refused request raises McpError."""
        result = self._request("tools/call", {"name": name, "arguments": arguments}, timeout)
        structured = result.get("structuredContent")
        return ToolResult(list(result.get("content") or []), bool(result.get("isError")),
                          structured if isinstance(structured, dict) else None)

    def close(self) -> None:
        """End a legacy session (DELETE, best effort); the stateless protocol has nothing to end."""
        if self.era != "legacy" or not self._session:
            return
        headers = {"Mcp-Session-Id": self._session, "MCP-Protocol-Version": self.version or ""}
        token = None
        try:
            token = self._token()
            if token:
                headers["Authorization"] = f"Bearer {token}"
            http_request("DELETE", self.url, headers=headers, timeout=min(self.timeout, 5.0), secrets=(token,))
        except RuntimeError:  # McpError, or a sign-in that lapsed: the server expires the session itself
            pass
        self._session = None

    # --- protocol ---

    @staticmethod
    def _legacy_fallback(e: McpError) -> str | None:
        """The legacy version to initialize with, when the modern probe was refused the way an older server refuses it
        (None: this refusal is not about the era, e.g. a 401 or a header mismatch)."""
        if e.code == UNSUPPORTED_VERSION:
            supported = e.data.get("supported", []) if isinstance(e.data, dict) else []
            return next((v for v in LEGACY_VERSIONS if v in supported), None)
        if e.code != HEADER_MISMATCH and (e.code == METHOD_NOT_FOUND or e.status in (400, 404, 405)):
            return LEGACY_VERSIONS[0]
        return None

    def _initialize(self, version: str, timeout: float | None) -> None:
        result = self._exchange("initialize", {"protocolVersion": version, "capabilities": {}, "clientInfo": CLIENT_INFO},
                                era="legacy", version=None, timeout=timeout)
        agreed = result.get("protocolVersion")
        if agreed not in LEGACY_VERSIONS:
            raise McpError(f"initialize: the server offers protocol {agreed!r}, which this client does not speak")
        self.era, self.version = "legacy", agreed
        self.server_info = result.get("serverInfo") or {}
        self._exchange("notifications/initialized", None, era="legacy", version=agreed, timeout=timeout, notification=True)

    def _request(self, method: str, params: dict | None, timeout: float | None) -> dict:
        self.connect(timeout)
        try:
            return self._exchange(method, params, era=self.era or "", version=self.version, timeout=timeout)
        except McpError as e:
            if not (self.era == "legacy" and self._session and e.status == 404):
                raise
        self._session = None  # the server forgot the session: start a new one, once (spec: Session Management)
        self._initialize(self.version or LEGACY_VERSIONS[0], timeout)
        return self._exchange(method, params, era="legacy", version=self.version, timeout=timeout)

    def _exchange(self, method: str, params: dict | None, *, era: str, version: str | None, timeout: float | None,
                  notification: bool = False) -> dict:
        """One JSON-RPC request (or notification) framed for ``era``; the result object."""
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        headers = {"Content-Type": "application/json", "Accept": ACCEPT}
        params = dict(params or {})
        if era == "modern":
            params["_meta"] = {META_VERSION: version, META_CLIENT_INFO: CLIENT_INFO, META_CLIENT_CAPABILITIES: {}}
            headers |= {"MCP-Protocol-Version": str(version), "Mcp-Method": method}
            if method == "tools/call":
                headers["Mcp-Name"] = _header_value(params["name"])
        else:
            headers |= {k: v for k, v in (("MCP-Protocol-Version", version), ("Mcp-Session-Id", self._session)) if v}
        if params:
            message["params"] = params
        if not notification:
            message["id"] = next(self._ids)
        token = self._token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        what = f"{method} {params['name']}" if method == "tools/call" else method  # errors name the tool
        status, rheaders, reply = self._post(what, message, headers, timeout or self.timeout, (token,))
        if status == 401:
            challenge = parse_challenge(rheaders.get("www-authenticate"))
            detail = f", {challenge['error']}" if challenge.get("error") else ""
            raise AuthRequired(f"{what}: the server asks for sign-in (HTTP 401{detail})", challenge)
        if method == "initialize" and status < 300:
            self._session = rheaders.get("mcp-session-id")
        error = reply.get("error") if reply else None
        if status >= 400 or error:
            err = error if isinstance(error, dict) else {}
            prefix = f"HTTP {status}: " if status >= 400 else ""
            raise McpError(redact(f"{what}: {prefix}{err.get('message', 'refused')}"[:500], (token,)),
                           status=status, code=err.get("code"), data=err.get("data"))
        if notification:
            return {}
        if reply is None or reply.get("id") != message["id"] or not isinstance(reply.get("result"), dict):
            raise McpError(f"{what}: the answer is not this request's JSON-RPC result")
        result = reply["result"]
        if result.get("resultType", "complete") != "complete":
            raise McpError(f"{what}: result type {result['resultType']!r} is not supported by this client")
        return result

    def _post(self, what: str, message: dict, headers: dict[str, str], timeout: float,
              secrets: tuple[Optional[str], ...]) -> tuple[int, dict[str, str], dict | None]:
        """POST one message; the status, lowercased headers and the JSON-RPC reply (None when there is none)."""
        deadline = time.monotonic() + timeout
        req = urllib.request.Request(self.url, data=json.dumps(message).encode(), method="POST", headers=headers)
        with _guard(what, secrets):
            with _open(req, timeout) as resp:
                status, rheaders = resp.getcode(), _lower(resp.headers)
                if status in (202, 401) or "id" not in message:
                    return status, rheaders, None
                if rheaders.get("content-type", "").split(";")[0].strip() == "text/event-stream":
                    return status, rheaders, _from_sse(resp, message["id"], deadline, self.max_bytes, what)
                return status, rheaders, _from_json(resp, self.max_bytes, what)


class McpRun:
    """One capped run over a client: every call ends by the run's deadline and is logged to ``raw/calls.jsonl``.

    Capture calls (``capture=True``) may run after the cap, each within ``capture_timeout_s``: at the cap the
    visible state is captured and the work cancelled (DESIGN section 5, step 5).
    """

    def __init__(self, client: McpClient, cap_s: float, raw_dir: Path, *, call_timeout_s: float,
                 capture_timeout_s: float = 60.0, sleep: Callable[[float], None] = time.sleep):
        self.client = client
        self.started = time.monotonic()
        self.deadline = self.started + cap_s
        self.call_timeout_s, self.capture_timeout_s = call_timeout_s, capture_timeout_s
        self.log = raw_dir / "calls.jsonl"
        self.events: list[dict] = []
        self._sleep = sleep

    def elapsed(self) -> float:
        return round(time.monotonic() - self.started, 3)

    def call(self, name: str, arguments: dict, *, timeout: float | None = None, capture: bool = False,
             hide: tuple[str, ...] = ()) -> dict:
        """The tool's payload. Raises CapReached at the cap, ToolFailed on ``isError`` and McpError on transport failures.

        ``hide`` names payload fields kept out of the log (a signed download link is a short-lived credential).
        """
        wanted = timeout or (self.capture_timeout_s if capture else self.call_timeout_s)
        remaining = self.deadline - time.monotonic()
        if not capture and remaining <= 0:
            raise CapReached(f"the cap arrived before {name}")
        limit = wanted if capture else min(wanted, remaining)
        t = self.elapsed()
        try:
            result = self.client.tools_call(name, arguments, timeout=limit)
        except McpError as e:
            self._record(t, name, arguments, outcome="failed", detail={"error": str(e)})
            if isinstance(e, McpTimeout) and limit < wanted:
                raise CapReached(f"the cap arrived during {name}") from None
            raise
        payload = result.payload()
        logged = {k: "[not recorded]" if k in hide else v for k, v in payload.items()}
        self._record(t, name, arguments, outcome="is_error" if result.is_error else "ok",
                     detail={"text": result.text()[:4000]} if result.is_error else {"payload": logged})
        if result.is_error:
            raise ToolFailed(f"{name}: {result.text()[:500]}")
        return payload

    def poll(self, name: str, arguments: dict, done: Callable[[dict], bool], *, interval_s: float,
             max_polls: int) -> tuple[dict, int, bool]:
        """Call ``name`` until ``done(payload)``: at most ``max_polls`` times, ``interval_s`` apart, within the cap.

        Returns the last payload, the polls made and whether it finished. A poll lost in transport is retried
        at the next interval (the work goes on server-side); a refused sign-in is not.
        """
        payload: dict = {}
        lost: McpError | None = None
        for n in range(1, max_polls + 1):
            try:
                payload, lost = self.call(name, arguments), None
                if done(payload):
                    return payload, n, True
            except AuthRequired:
                raise
            except McpError as e:
                lost = e
            if n < max_polls:
                self._sleep(max(0.0, min(interval_s, self.deadline - time.monotonic())))
        if lost is not None:
            raise lost
        return payload, max_polls, False

    def _record(self, t: float, name: str, arguments: dict, *, outcome: str, detail: dict) -> None:
        self.events.append({"type": "tool_call", "tool": name, "t": t, "outcome": outcome})
        with self.log.open("a") as f:
            f.write(json.dumps({"t": t, "tool": name, "arguments": arguments, "outcome": outcome, **detail}, default=str) + "\n")
