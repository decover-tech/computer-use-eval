"""A local fake of the two Decover APIs the eval drives: chat in Search mode (M2.3) and Computer runs (M2.2).

Adapters are built and proved against this offline, fast and free, so it copies what a client parses: paths,
status codes, error bodies, the SSE framing sse-starlette 2.2.1 writes (CRLF lines, ``id:`` before ``event:``,
``: ping`` comments, a chunked body as uvicorn sends it: a dropped stream has no last chunk, so ``read()`` raises
IncompleteRead, though urllib's line iterator just stops; either way no ``close`` came), event names and payloads. Each shape cites the backend line it copies, relative to ``backend/bach/``
at commit af046f4 (2026-11-23).

The two envelopes differ. Both wrap ``data`` as ``{"data": …}`` (``format_sse_event``, app/utils/helpers.py:274-298),
but chat passes JSON payloads in already encoded, so they arrive double-encoded (app/routes/agent_routes.py:387-527),
while Computer passes the object, so it is encoded once (computer/runtime/events.py:157-180). Chat's ``close`` is
bare JSON ``{"status": …}`` (app/task_manager.py:976-990, 2064-2071), or ``Stream closed.`` after a stop.

Modes: ``chat_mode`` / ``computer_mode`` are the defaults; a request picks its own with ``[[fake:<mode>]]`` in the
chat ``query`` or run ``goal`` (kept in the text, as the backend would keep it). An unknown mode answers 500.

- chat: ``ok``; ``slow`` (``slow_gap_s`` between events, a ``: ping`` after each ``ping_s`` of silence); ``drop``
  (the first connection dies after the first answer chunk; re-attach at ``/agent/tasks/{task_id}/stream`` with
  ``Last-Event-Id``); ``error`` (the real ``error`` event, then ``close`` ``failed``); ``usage_gate`` (402) and
  ``usage_gate_429`` (the trial cap), app/utils/usage_gate.py:113-137.
- computer: ``ok``, ``slow``, ``drop`` (on the first ``/events`` connection), ``error`` (ends ``failed``),
  ``over_budget`` (runs until cancelled; each ``GET /usage`` first adds ``over_budget_step_calls`` model calls, so
  a poller crosses a cap after a fixed number of polls whatever the clock says), ``busy_503`` (the first
  ``busy_attempts`` creates get 503 ``Retry-After: 30``), ``too_many_runs`` (429) and ``question`` (asks, parks in
  ``waiting_input`` until ``POST /answer``; only for an app sending ``render.question@1``, as the real tool is).

Every route needs ``Authorization: Bearer <token>`` or the local ``X-DECOVER-ID``; every request, refused or not,
is kept in ``requests`` as {method, path, query, headers (lowercased), body}.
"""
from __future__ import annotations

import hashlib
import json
import re
import socket
import threading
import time
import uuid
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Iterator
from urllib.parse import parse_qs, quote, urlsplit

API = "/master/api/v1"  # run.py:257, :283, :292 mount agent, skills and computer routes under /master
COMPUTER = f"{API}/plugins/computer"  # app/routes/computer_routes.py:92
CHAT_MODES = frozenset({"ok", "slow", "drop", "error", "usage_gate", "usage_gate_429"})
COMPUTER_MODES = frozenset({"ok", "slow", "drop", "error", "over_budget", "busy_503", "too_many_runs", "question", "no_search"})
MARKER = re.compile(r"\[\[fake:(\w+)\]\]")
POLL_S = 0.02  # how often a waiting relay, producer or parked run looks again for news or for close()
EPOCH_MS = 1_763_856_000_000  # stream ids are Redis-shaped "<ms>-<seq>" and deterministic: entry n is EPOCH_MS+n
PING = ": ping - 2026-11-23 00:00:00.000000+00:00\r\n\r\n"  # sse_starlette/sse.py:196-218
MODEL = "anthropic/claude-opus-5.5"  # staging's writer (decover-eval reference/SYSTEMS.md §1)
TRIAGE_MODEL, SUGGESTIONS_MODEL = "anthropic/claude-haiku-5.5", "openai/gpt-4.1-mini"

WEB_URL = "https://www.nysenate.gov/legislation/laws/CVP/213"
WEB_TITLE = "New York Civil Practice Law and Rules § 213"
SNIPPET = "An action upon a contractual obligation must be commenced within six years."
SRC = "SRC-" + hashlib.md5(WEB_URL.encode()).hexdigest()[:8]  # agents/citation_token.py:31-39
LINK = f"[{SRC}]({WEB_URL})"  # agents/citation_resolver.py:724; streamed text is linked too (:849-853)
NARRATION = "Let me look up the statute first."
CHAT_DRAFT = ("New York allows six years ", "for a contract claim ", f"{LINK}.")
CHAT_FINAL = f"New York allows six years for a contract claim {LINK}."
CHAT_FAILED = "This answer could not be completed. Please try again."  # agents/search_turn_helpers.py:32
SEARCH_LABEL = "Searching the web for the New York contract limitation period"
QUERY = "New York contract statute of limitations"
#: The 402 detail of a usage refusal, amounts hidden (common/payments/usage_access.py:893-939).
USAGE_402 = {"code": "usage_limit_reached", "message": "You've reached your monthly AI usage limit.", "scope": "query",
             "resets_at": "2026-12-01T00:00:00Z", "can_raise_self": False, "pct_used": 100.0, "is_admin": False,
             "mode": "admin_set", "view_usage": True, "admin_names": ["Eval Admin"]}
USAGE_429 = {"message": "Trial limit reached: AI queries.", "limit_type": "query", "used": 25, "limit": 25}

OPENING = "Working out what to look for."  # computer/runtime/coordinator.py:119
WAITING, RESUMED = "Waiting for your answer to carry on.", "Carrying on with your answer."  # runtime/clarify.py:46-47
PROFILE_VERSION = "2026.11.02-uncalibrated"  # computer/policy/effort.py:77
#: Each level's label, description and the reasoning effort it sends (policy/effort.py:184-309).
LEVELS = {"low": ("Light", "Fast answers from a few strong sources."),
          "medium": ("Medium", "Everyday work: researches in parallel and checks its sources."),
          "high": ("High", "Comprehensive: reads widely, verifies every claim, polished files."),
          "max": ("Max", "Exhaustive: the deepest research and review, for high-stakes work.")}
#: Medium's allowance (policy/effort.py:207-228) under budget_json's keys (admission.py:220-256).
LIMITS = {"tool_calls": 90, "documents_examined": 250, "wall_seconds": 600, "model_calls": 100,
          "synthesis_reserve_model_calls": 6, "public_queries": 30, "pages_read": 20, "turns": 40, "ocr_pages": 150,
          "compute_runs": 4}
ACTIVE = ("queued", "running", "waiting_device")  # app/routes/computer_routes.py:619
TERMINAL = ("completed", "partially_completed", "failed", "cancelled")  # computer_routes.py:1039-1044
#: One model call as the gateway keeps it (runtime/gateway.py:530-562): the provider's counts, the ledger's split and
#: OpenRouter's billed cost. Tokens per call = input + cached + cacheWrite + output.
CALL_USAGE = {"prompt": 13000, "completion": 1200, "reasoning": 400, "input": 9000, "cached": 3000, "cacheWrite": 1000,
              "output": 1200, "costUsd": 0.0825}
CALL_TOKENS = 14200
CITATION = {"id": "W1", "origin": "web", "displayName": WEB_TITLE, "snippet": SNIPPET, "url": WEB_URL}  # evidence.py:111-138
RUN_DRAFT = ("New York allows six years ", "for a contract claim [W1].")
RUN_ANSWER = "New York allows six years for a contract claim [W1]."
RUN_ERROR = "The model could not be reached: the provider did not answer."  # coordinator.py:1407-1411
REPORT_TITLE = "Limitation periods — New York"
#: The formats this fake renders; the route takes eight (computer_routes.py:2094-2096, computer/export.py:44).
EXPORTS = {"docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
           "pdf": ("application/pdf", "pdf"), "markdown": ("text/markdown; charset=utf-8", "md")}


class UnknownMode(ValueError):
    """A marker or default naming a mode this fake does not have."""


def envelope(data: Any, *, message: str = "", name: str = "", segment: int | None = None) -> str:
    """``format_sse_event``'s data string (app/utils/helpers.py:274-298): extras only when set."""
    out: dict[str, Any] = {"data": data}
    out.update({k: v for k, v in (("message", message), ("name", name)) if v})
    if segment is not None:
        out["segment"] = segment
    return json.dumps(out)


def chat_json(payload: Any) -> str:
    """A chat JSON payload: encoded, then enveloped, i.e. double-encoded (agent_routes.py:440-489)."""
    return envelope(json.dumps(payload))


def _id_key(event_id: str) -> tuple[int, int]:
    """A stream id as XRANGE orders it; anything unreadable counts as the start, "0-0"."""
    found = re.fullmatch(r"(\d+)-(\d+)", event_id.strip())
    return (int(found[1]), int(found[2])) if found else (0, 0)


def _err(kind: str, loc: list, msg: str, value: Any, **ctx: Any) -> dict:
    """One FastAPI 422 item, worded as pydantic 2 words it (FastAPI drops the url: fastapi/_compat/v2.py:183)."""
    return {"type": kind, "loc": loc, "msg": msg, "input": value, **({"ctx": ctx} if ctx else {})}


def _check_str(errors: list, loc: list, value: Any, *, lo: int = 0, hi: int | None = None, pattern: str = "") -> None:
    if not isinstance(value, str):
        errors.append(_err("string_type", loc, "Input should be a valid string", value))
    elif len(value) < lo:
        errors.append(_err("string_too_short", loc, f"String should have at least {lo} character{'s' * (lo != 1)}",
                           value, min_length=lo))
    elif hi is not None and len(value) > hi:
        errors.append(_err("string_too_long", loc, f"String should have at most {hi} characters", value, max_length=hi))
    elif pattern and not re.match(pattern, value):
        errors.append(_err("string_pattern_mismatch", loc, f"String should match pattern '{pattern}'", value,
                           pattern=pattern))


def _check_list(errors: list, loc: list, value: Any, hi: int) -> bool:
    if not isinstance(value, list):
        errors.append(_err("list_type", loc, "Input should be a valid list", value))
    elif len(value) > hi:
        errors.append(_err("too_long", loc, f"List should have at most {hi} items after validation, not {len(value)}",
                           value, field_type="List", max_length=hi, actual_length=len(value)))
    return not errors or errors[-1]["loc"] != loc


def _object_errors(body: Any, loc: list) -> list[dict]:
    """The 422 for a body (or item) that is absent or not an object, [] for an object (FastAPI validates bodies with
    ``from_attributes=True``, fastapi/_compat/v2.py:178, hence ``model_attributes_type``)."""
    if isinstance(body, dict):
        return []
    if body is None and loc == ["body"]:
        return [_err("missing", loc, "Field required", None)]
    return [_err("model_attributes_type", loc, "Input should be a valid dictionary or object to extract fields from", body)]


def _fields(errors: list, body: dict, loc: list, spec: tuple) -> None:
    """Check string fields given as (name, min, max, pattern, required, nullable)."""
    for name, lo, hi, pattern, required, nullable in spec:
        if name not in body:
            if required:
                errors.append(_err("missing", [*loc, name], "Field required", body))
        elif not (nullable and body[name] is None):
            _check_str(errors, [*loc, name], body[name], lo=lo, hi=hi, pattern=pattern)


def _chat_body_errors(body: Any) -> list[dict]:
    """AgentStreamRequest (app/routes/agent_routes.py:1766-1824): the fields an adapter sends."""
    errors = _object_errors(body, ["body"])
    if not errors:
        _fields(errors, body, ["body"], (("query", 0, None, "", True, False), ("conversation_id", 0, None, "", False, True)))
        if body.get("effort") is not None and body["effort"] not in LEVELS:
            expected = "'low', 'medium', 'high' or 'max'"  # agents/effort.py:18-24
            errors.append(_err("enum", ["body", "effort"], f"Input should be {expected}", body["effort"], expected=expected))
    return errors


def _run_body_errors(body: Any) -> list[dict]:
    """CreateRunBody and RunSourceBody (app/routes/computer_routes.py:254-294). ``effort`` and ``web`` are bounded
    strings only: an unknown value runs as Auto, not refused (policy/effort.py:312-323, policy/web.py:62-74)."""
    errors = _object_errors(body, ["body"])
    if errors:
        return errors
    _fields(errors, body, ["body"], (("goal", 1, 8000, "", True, False), ("matter_id", 0, 128, "", False, True),
                                     ("effort", 0, 16, "", False, False), ("web", 0, 16, "", False, False),
                                     ("skill", 0, 64, "", False, True), ("client_tz", 0, 64, "", False, True),
                                     ("conversation_id", 0, 128, "", False, True)))
    if _check_list(errors, ["body", "sources"], body.get("sources", []), 64):
        for i, source in enumerate(body.get("sources", [])):
            item = _object_errors(source, ["body", "sources", i])
            errors.extend(item)
            if not item:
                _fields(errors, source, ["body", "sources", i], (
                    ("kind", 0, None, "^(matter|local_root|local_file)$", True, False), ("ref", 1, 1024, "", True, False),
                    ("role", 0, None, "^(target|evidence|reference)$", False, False),
                    ("display_name", 0, 256, "", False, False)))
    if _check_list(errors, ["body", "client_features"], body.get("client_features", []), 32):
        for i, feature in enumerate(body.get("client_features", [])):
            _check_str(errors, ["body", "client_features", i], feature)
    return errors


def _int_query(errors: list, query: dict, name: str, default: int | None, *, ge: int, le: int | None = None) -> int:
    """A FastAPI ``Query(int, ge=, le=)``, adding its 422 item on a bad value."""
    raw, loc = query.get(name), ["query", name]
    if raw is None:
        if default is None:
            errors.append(_err("missing", loc, "Field required", None))
        return default or 0
    if not re.fullmatch(r"[+-]?\d+", raw.strip()):
        errors.append(_err("int_parsing", loc, "Input should be a valid integer, unable to parse string as an integer", raw))
        return 0
    value = int(raw)
    if value < ge:
        errors.append(_err("greater_than_equal", loc, f"Input should be greater than or equal to {ge}", raw, ge=ge))
    elif le is not None and value > le:
        errors.append(_err("less_than_equal", loc, f"Input should be less than or equal to {le}", raw, le=le))
    return value


class Stream:
    """One turn's or run's event log, as its Redis stream holds it. Producers append; each connection replays what
    is after its cursor and follows until ``close`` (agent_routes.py:1521-1660, computer/runtime/events.py:193-290).
    ``cut_after`` is the entry after which a ``drop`` mode tears the first connection down; ``connections`` counts
    a run's ``/events`` connections so only the first is torn down (a chat turn's first is its POST)."""

    def __init__(self) -> None:
        self.entries: list[tuple[str, str, str]] = []
        self.cond = threading.Condition()
        self.cut_after = ""
        self.connections = 0

    def publish(self, event: str, data: str, cut: bool = False) -> None:
        with self.cond:
            event_id = f"{EPOCH_MS + len(self.entries)}-0"
            self.entries.append((event_id, event, data))
            self.cut_after = event_id if cut else self.cut_after
            self.cond.notify_all()


@dataclass
class Turn:
    """One chat turn, detached from its connection as the real one is (app/task_manager.py:1754-1980)."""

    task_id: str
    conversation_id: str
    turn_id: str
    query: str
    mode: str
    stream: Stream = field(default_factory=Stream)
    cancel: threading.Event = field(default_factory=threading.Event)
    status: str = "running"


@dataclass
class Run:
    """One Computer run and what its routes read back."""

    id: str
    number: int
    body: dict
    mode: str
    features: tuple[str, ...]
    level: str
    resolved: dict
    stream: Stream = field(default_factory=Stream)
    cancel: threading.Event = field(default_factory=threading.Event)
    answered: threading.Event = field(default_factory=threading.Event)
    status: str = "queued"
    audit: list[dict] = field(default_factory=list)
    extra_calls: int = 0
    searches: int = 0
    question: dict | None = None
    suggestions: list[str] = field(default_factory=list)
    artifact: dict | None = None
    error: str = ""
    checkpoint: dict | None = None

    @property
    def calls(self) -> int:
        return len(self.audit) + self.extra_calls


@dataclass(frozen=True)
class Request:
    """What a route reads: the query (first values), lowercased headers and the JSON body."""

    query: dict[str, str]
    headers: dict[str, str]
    body: Any


class _Handler(BaseHTTPRequestHandler):
    """HTTP/1.1, so a stream is chunked as uvicorn sends it; the fake does the routing."""

    protocol_version = "HTTP/1.1"
    fake: FakeDecover

    def log_message(self, *args: Any) -> None:  # keep test output clean
        pass

    def do_GET(self) -> None:
        self.fake._serve(self)

    do_POST = do_DELETE = do_GET

    def send_json(self, status: int, obj: Any, headers: tuple[tuple[str, str], ...] = ()) -> None:
        self.send_bytes(status, json.dumps(obj).encode(), (("Content-Type", "application/json"), *headers))

    def send_bytes(self, status: int, content: bytes, headers: tuple[tuple[str, str], ...]) -> None:
        self.send_response(status)
        for key, value in (*headers, ("Content-Length", str(len(content)))):
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(content)

    def _chunk(self, text: str) -> None:
        data = text.encode()
        self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))

    def relay(self, stream: Stream, cursor: str, *, cut: bool) -> None:
        """``stream`` after ``cursor`` with sse-starlette's headers and framing (sse_starlette/sse.py:108-120,
        event.py ``encode``); with ``cut`` the connection dies after ``stream.cut_after``, no close sent."""
        self.send_response(200)
        for key, value in (("Content-Type", "text/event-stream; charset=utf-8"), ("Cache-Control", "no-store"),
                           ("Connection", "keep-alive"), ("X-Accel-Buffering", "no"), ("Transfer-Encoding", "chunked")):
            self.send_header(key, value)
        self.end_headers()
        self.close_connection = True
        start, quiet_since = _id_key(cursor), time.monotonic()
        with stream.cond:
            index = next((n for n, e in enumerate(stream.entries) if _id_key(e[0]) > start), len(stream.entries))
        while not self.fake._stopping.is_set():
            with stream.cond:
                entry = stream.entries[index] if index < len(stream.entries) else None
                if entry is None:
                    stream.cond.wait(POLL_S)
                cut_after = stream.cut_after
            if entry is None:
                if time.monotonic() - quiet_since >= self.fake.ping_s:
                    self._chunk(PING)
                    quiet_since = time.monotonic()
                continue
            event_id, event, data = entry
            index, quiet_since = index + 1, time.monotonic()
            self._chunk(f"id: {event_id}\r\nevent: {event}\r\ndata: {data}\r\n\r\n")
            if event == "close":
                self.wfile.write(b"0\r\n\r\n")
                return
            if cut and event_id == cut_after:
                self.connection.shutdown(socket.SHUT_RDWR)
                return


class FakeDecover:
    """The fake server: ``with FakeDecover() as fake:`` serves on ``fake.base`` (127.0.0.1) and closes after."""

    def __init__(self, *, chat_mode: str = "ok", computer_mode: str = "ok") -> None:
        self.chat_mode, self.computer_mode = chat_mode, computer_mode
        self.slow_gap_s = 0.25  # between events in the slow and over_budget modes
        self.ping_s = 15.0  # sse-starlette's default, and ping=15 at agent_routes.py:2442
        self.busy_attempts = 2  # busy_503: creates refused before one is admitted
        self.max_active_runs = 5  # COMPUTER_MAX_ACTIVE_RUNS_PER_USER (computer_routes.py:614-616)
        self.over_budget_step_calls = 20
        self.model = MODEL  # the writer, as the effort event and checkpoint.modelAudit name it
        self.revoked_tokens: set[str] = set()  # bearer tokens that 401, as an expired or revoked one does
        self.requests: list[dict] = []
        self.turns: dict[str, Turn] = {}
        self.conversations: dict[str, list[dict]] = {}
        self.runs: dict[str, Run] = {}
        self._busy_refused = self._ids = 0
        self._lock = threading.Lock()
        self._stopping = threading.Event()
        self._routes = [(method, re.compile(pattern), route) for method, pattern, route in (
            ("POST", rf"{API}/agent/stream", self._chat_stream),
            ("POST", rf"{API}/agent/conversations/([^/]+)/cancel", self._chat_cancel),
            ("GET", rf"{API}/agent/conversations/([^/]+)/messages", self._chat_messages),
            ("DELETE", rf"{API}/agent/conversations/([^/]+)", self._chat_delete),
            ("GET", rf"{API}/agent/tasks/([^/]+)/stream", self._chat_reattach),
            ("GET", rf"{API}/skills", self._skills),
            ("GET", rf"{COMPUTER}/bootstrap", self._bootstrap),
            ("POST", rf"{COMPUTER}/runs", self._create_run),
            ("GET", rf"{COMPUTER}/runs/([^/]+)", self._get_run),
            ("GET", rf"{COMPUTER}/runs/([^/]+)/events", self._run_events),
            ("POST", rf"{COMPUTER}/runs/([^/]+)/cancel", self._cancel_run),
            ("POST", rf"{COMPUTER}/runs/([^/]+)/answer", self._answer),
            ("GET", rf"{COMPUTER}/runs/([^/]+)/usage", self._run_usage),
            ("GET", rf"{COMPUTER}/artifacts/([^/]+)/export", self._export))]
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), type("Handler", (_Handler,), {"fake": self}))
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    def __enter__(self) -> FakeDecover:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Stop producers and relays (each notices within ``POLL_S``), then the server."""
        self._stopping.set()
        self.server.shutdown()
        self.server.server_close()

    # ------------------------------------------------------------------ plumbing

    def _serve(self, h: _Handler) -> None:
        url = urlsplit(h.path)
        raw = h.rfile.read(int(h.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw) if raw else None
        except ValueError:
            body = raw.decode("utf-8", "replace")  # not an object: the route's 422
        headers = {k.lower(): v for k, v in h.headers.items()}
        query = {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()}
        with self._lock:
            self.requests.append({"method": h.command, "path": url.path, "query": query, "headers": headers, "body": body})
        found = next(((m, route) for method, pattern, route in self._routes
                      if method == h.command and (m := pattern.fullmatch(url.path))), None)
        if found is None:
            return h.send_json(404, {"detail": "Not Found"})
        refusal = self._auth(headers)
        if refusal:
            return h.send_json(401, {"detail": refusal})
        try:
            found[1](h, Request(query, headers, body), *found[0].groups())
        except UnknownMode as unknown:
            h.send_json(500, {"message": str(unknown)})  # the unhandled-error body (common/utils/fastapi/exception_handler.py:22)
        except ConnectionError:
            pass  # the client left: the real relay stops and the work carries on

    def _auth(self, headers: dict[str, str]) -> str:
        """Why the caller is refused, or "" (common/utils/fastapi/auth.py:97-107, 303-366, 576-588)."""
        if "x-decover-id" in headers:
            return ""
        if "authorization" not in headers:
            return "Authentication failed: No Auth Token found in headers"
        parts = headers["authorization"].split()
        if len(parts) != 2 or parts[0].lower() != "bearer" or parts[1] in self.revoked_tokens:
            return "Authentication failed: Authentication Failed"
        return ""

    def _new_id(self) -> str:
        """A deterministic UUID, as Callosum's ids are UUIDs. Call under ``_lock``."""
        self._ids += 1
        return str(uuid.UUID(int=self._ids))

    @staticmethod
    def _mode(text: str, default: str, modes: frozenset[str]) -> str:
        found = MARKER.search(text)
        mode = found[1] if found else default
        if mode not in modes:
            raise UnknownMode(f"fake: unknown mode {mode!r}; one of {sorted(modes)}")
        return mode

    def _start(self, steps: Iterator[tuple], stream: Stream, cancel: threading.Event, gap_s: float,
               on_cancel: Callable[[], None]) -> None:
        """Publish ``steps`` from a worker thread, as the detached task does, until a cancel or close()."""

        def work() -> None:
            for step in steps:
                if self._stopping.is_set():
                    return
                if cancel.is_set():
                    return on_cancel()
                stream.publish(*step)
                if gap_s and self._stopping.wait(gap_s):
                    return

        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------------ chat (Search mode)

    def _chat_stream(self, h: _Handler, req: Request) -> None:
        """POST /agent/stream (agent_routes.py:1828-2443): 422, then 400 with no matter (:2019-2024), then the gate."""
        errors = _chat_body_errors(req.body)
        if errors:
            return h.send_json(422, {"detail": errors})
        if not (req.query.get("matterId") or req.query.get("productionId")):  # auth.py:1356-1358
            return h.send_json(400, {"detail": "productionId is required as query parameter (?productionId=xxx)"})
        if req.body.get("effort") == "max":  # agent_routes.py:2029-2035, agents/effort.py:145-147
            return h.send_json(422, {"detail": "Max runs as Deep Research; send it to the Deep Research endpoint."})
        mode = self._mode(req.body["query"], self.chat_mode, CHAT_MODES)
        if mode in ("usage_gate", "usage_gate_429"):
            return h.send_json(402, {"detail": USAGE_402}) if mode == "usage_gate" else h.send_json(429, {"detail": USAGE_429})
        with self._lock:
            conversation = req.body.get("conversation_id")
            if conversation not in self.conversations:  # unknown or not the caller's: a new one (:2131-2183)
                conversation = self._new_id()
                self.conversations[conversation] = []
            turn = Turn(self._new_id(), conversation, uuid.UUID(int=self._ids << 64).hex, req.body["query"], mode)
            self.turns[turn.task_id] = turn

        def stopped() -> None:  # a stopped turn ends on format_close_event() (task_manager.py:1932-1944)
            turn.status = "cancelled"
            turn.stream.publish("close", "Stream closed.")

        self._start(self._chat_steps(turn), turn.stream, turn.cancel, self.slow_gap_s if mode == "slow" else 0.0, stopped)
        h.relay(turn.stream, "0-0", cut=mode == "drop")

    def _chat_steps(self, t: Turn) -> Iterator[tuple]:
        """One turn in the real order: the worker's preamble (task_manager.py:1816-1830), the scope (turn_loop.py:427),
        a step that narrates and calls ``web_search`` (model_stream.py:288-344, 570-585; turn_tools.py:450-500;
        turn_loop.py:788-790), the answer step, the close-out (turn_close.py:556-578) and the close
        (task_manager.py:2064-2071). The narration streams as segment 0 and its ``note`` supersedes it, so
        ``final_answer`` (authoritative over the streamed text) holds the answer alone."""
        tid, call = t.turn_id, "call_web_1"
        page = {"citation_token": SRC, "title": WEB_TITLE, "url": WEB_URL, "publish_date": "", "text": SNIPPET}
        source = {"id": SRC, "origin": "web", "title": WEB_TITLE, "found": True, "read": False, "read_pages": [],
                  "cited": False, "cited_pages": [], "url": WEB_URL}  # turn_record.py:585-602
        counts = {"found": 0, "read": 0, "cited": 0}  # web pages are not the matter's documents (turn_record.py:1174-1183)
        yield "conversation_info", chat_json({"id": t.conversation_id, "title": t.query[:50], "task_id": t.task_id})
        yield "search_scope", chat_json({"turn_id": tid, "filters": {}, "chips": [], "terms": []})  # turn_record.py:617-623
        yield "turn_state", chat_json({"turn_id": tid, "state": "thinking"})  # turn_loop.py:1131-1140; agent_routes.py:477-489
        yield "thinking", envelope("The question is about a public statute, so search the web first.")
        yield "content_delta", envelope(NARRATION, segment=0)
        yield "activity", chat_json({"id": "note-0", "kind": "note", "status": "completed", "label": "", "detail": {},
                                     "counts": {}, "text": NARRATION, "supersedes_segment": 0})  # turn_record.py:764-777
        yield "tool_call", envelope(SEARCH_LABEL)  # agent_routes.py:407-412
        yield "activity", chat_json({"id": call, "kind": "web", "status": "started", "label": SEARCH_LABEL,
                                     "detail": {"query": QUERY}, "counts": {}})  # turn_record.py:681-701
        yield "tool_result", envelope(json.dumps({"results": [page], "total": 1, "source": "web"}), name="web_search",
                                      message=f"Found 1 relevant web sources\n- [{WEB_TITLE}]({WEB_URL})")  # :357-423
        yield "activity", chat_json({"id": call, "kind": "web", "status": "completed", "label": "Searched the web",
                                     "detail": {"query": QUERY, "results": [{"title": WEB_TITLE, "url": WEB_URL}]},
                                     "counts": {"results": 1}, "duration_ms": 850})  # turn_record.py:703-761, 943-950
        yield "turn_sources", chat_json({"turn_id": tid, "live": True, "counts": counts, "sources": [source],
                                         "sources_truncated": False})  # turn_record.py:1208-1233
        if t.mode == "error":  # turn_close.py:526-534; the worker records it failed (task_manager.py:1959-1965)
            yield "error", envelope(CHAT_FAILED)
            self._save_turn(t, answered=False)
            yield "close", json.dumps({"status": "failed"})
            return
        for i, chunk in enumerate(CHAT_DRAFT):
            yield "content_delta", envelope(chunk, segment=1), i == 0
        # One iteration number for both (turn_close.py:556-578). context_usage is the context window, not billing.
        yield "context_usage", chat_json({"iteration": 1, "tokens": 18342, "limit": 200000, "percentage": 9.2})
        yield "sources", chat_json([{"cid": SRC, "url": WEB_URL, "title": WEB_TITLE, "document_id": None,
                                     "source_type": "web"}])  # citation_resolver.py:927-958
        yield "turn_sources", chat_json({"turn_id": tid, "found_search_id": "", "counts": counts,
                                         "sources": [{**source, "cited": True}], "sources_truncated": False,
                                         "listing_total": 0, "population_complete": True, "duration_ms": 4210})  # :1192-1206
        yield "final_answer", envelope(CHAT_FINAL, message="Completed in 1 iterations")  # agent_routes.py:497-504
        self._save_turn(t, answered=True)
        yield "close", json.dumps({"status": "completed"})

    def _save_turn(self, t: Turn, *, answered: bool) -> None:
        """The turn's messages as GET …/messages lists them (app/controller/agent_controller.py:270-293)."""
        with self._lock:
            t.status = "completed" if answered else "failed"
            messages = self.conversations.get(t.conversation_id)
            if messages is None:  # deleted while the turn ran
                return
            base = len(messages)
            rows = [("user", t.query, {}),
                    ("assistant", NARRATION, {"tool_calls": [{"id": "call_web_1", "type": "function", "function": {
                        "name": "web_search", "arguments": json.dumps({"query": QUERY})}}]}),
                    ("tool", json.dumps({"results": [], "total": 1, "source": "web"}),
                     {"tool_call_id": "call_web_1", "name": "web_search"})]
            for seq, (role, content, extra) in enumerate(rows + [("assistant", CHAT_FINAL, {})] * answered, base):
                messages.append({"id": self._new_id(), "conversation_id": t.conversation_id, "role": role,
                                 "content": content, "tool_calls": None, "tool_call_id": "", "name": "",
                                 "sequence_number": seq, "created_at": f"2026-11-23T00:00:{seq % 60:02d}Z",
                                 "turn_id": t.turn_id, "parent_sequence_number": None if role == "user" else base,
                                 "model": self.model if role == "assistant" else None, **extra})

    def _chat_cancel(self, h: _Handler, req: Request, conversation: str) -> None:
        """The stop button (agent_routes.py:3093-3158): ``{"cancelled": false}`` when nothing is running."""
        with self._lock:
            turn = next((t for t in self.turns.values() if t.conversation_id == conversation and t.status == "running"), None)
        if turn is None:
            return h.send_json(200, {"cancelled": False})
        turn.cancel.set()
        h.send_json(200, {"cancelled": True, "task_id": turn.task_id})

    def _chat_messages(self, h: _Handler, req: Request, conversation: str) -> None:
        """agent_routes.py:758-838: limit 1-500, offset ≥ 0, 404 for a conversation that is not there."""
        errors: list[dict] = []
        limit = _int_query(errors, req.query, "limit", 100, ge=1, le=500)
        offset = _int_query(errors, req.query, "offset", 0, ge=0)
        if errors:
            return h.send_json(422, {"detail": errors})
        with self._lock:
            messages = self.conversations.get(conversation)
            page = None if messages is None else messages[offset:offset + limit]
        if page is None:
            return h.send_json(404, {"detail": "Conversation not found"})
        h.send_json(200, {"conversation_id": conversation, "messages": page,
                          "pagination": {"limit": limit, "offset": offset, "count": len(page)}})

    def _chat_delete(self, h: _Handler, req: Request, conversation: str) -> None:
        """agent_routes.py:1176-1205: a soft delete, owner-only, 404 when not the caller's."""
        with self._lock:
            found = self.conversations.pop(conversation, None)
        if found is None:
            return h.send_json(404, {"detail": "Conversation not found"})
        h.send_json(200, {"deleted": True, "id": conversation})

    def _chat_reattach(self, h: _Handler, req: Request, task_id: str) -> None:
        """Re-attach (agent_routes.py:2933-2990): replays after ``Last-Event-Id`` (all without it), then follows."""
        if (turn := self.turns.get(task_id)) is None:
            return h.send_json(404, {"detail": "Task not found"})
        h.relay(turn.stream, req.headers.get("last-event-id", "0-0"), cut=False)

    def _skills(self, h: _Handler, req: Request) -> None:
        """GET /skills (app/routes/skills_routes.py:41-61; skills/registry.py:51, 69-80, 379-391)."""
        categories = ("contract-review:Contract review", "compare:Compare", "privacy-compliance:Privacy & compliance",
                      "personal-injury:Personal injury", "research:Research", "verification:Verification",
                      "drafting:Drafting", "analysis:Analysis", "integrations:Integrations", "general:General")
        h.send_json(200, {"version": hashlib.sha256(b"fake skills catalog").hexdigest()[:16], "maxSelected": 5,
                          "categories": [dict(zip(("id", "label"), c.split(":"))) for c in categories],
                          "skills": [{"name": "ai-use-clause-review", "title": "AI-use clause review",
                                      "description": "Review only the AI terms of a contract or vendor terms.",
                                      "category": "contract-review", "integration": ""},
                                     {"name": "compare", "title": "compare", "category": "compare", "integration": "",
                                      "description": "Diff two documents or two versions."}]})

    # ------------------------------------------------------------------ Computer

    @staticmethod
    def _features(raw: list[str]) -> tuple[str, ...]:
        """``_features`` (computer_routes.py:519-528): trimmed, deduped, ≤ 64 chars, at most 32. Every caller here is
        the desktop: the server reads a plugin token as Decover Computer (:152-180), so the web caller's rules (no
        local sources, no device features, the per-pod 503) never apply to the eval's runs."""
        return tuple(dict.fromkeys(f.strip() for f in raw if f.strip() and len(f.strip()) <= 64))[:32]

    def _bootstrap(self, h: _Handler, req: Request) -> None:
        """GET /bootstrap (computer_routes.py:207-247; computer/bootstrap.py:58-134)."""
        errors: list[dict] = []
        protocol = _int_query(errors, req.query, "protocol", 1, ge=1, le=1000)
        if errors:
            return h.send_json(422, {"detail": errors})
        features = self._features(req.query.get("features", "").split(","))
        blocks, web = "render.blocks@1" in features, "evidence.web@1" in features  # policy/web.py:82-108
        enabled = {"state": "enabled", "reason": "", "since_protocol": 1}  # capabilities.py:45-63
        report = {"id": "draft_report", "version": 1, "label": "Research report", "needsTarget": False,
                  "description": "A sourced report with headings and tables, kept as a document.",
                  "template": "Write a research report on [topic] for [reader]."}  # skills/catalogue.py:99-118
        h.send_json(200, {
            "protocol": {"client": protocol, "server": 1, "minimum_supported": 1, "negotiated": min(protocol, 1)},
            "capabilities": [{"id": "matter.search", "label": "Search a matter", **enabled},
                             {"id": "local.files", "label": "Use folders and files on this computer", **enabled},
                             {"id": "research.web", "label": "Search public sources", **enabled}],
            "effort": {"version": PROFILE_VERSION, "default": "auto", "options": [  # policy/effort.py:295-309
                {"effort": "auto", "label": "Auto", "description": "Decover picks the right depth for each question.",
                 "recommended": True},
                *({"effort": level, "label": label, "description": text} for level, (label, text) in LEVELS.items())]},
            "web": {"default": "auto" if web else "off", "available": web,
                    "unavailable_reason": "" if web else "Update Decover Computer to search public sources.",
                    "options": [{"mode": "auto", "description": "Use public sources when the question needs them."},
                                {"mode": "off", "description": "Never search the web."},
                                {"mode": "on", "description": "Include public research in this task."}]},
            "skills": {"version": "2026.11.22", "default": "auto", "options": [report] if blocks else [],  # catalogue.py:638-644
                       "unavailable": [] if blocks else [{"id": "draft_report", "label": "Research report",
                                                          "reason": "Update Decover Computer to use this."}]},
            "fileops": {"available": False, "deletesFiles": False, "trash": True, "edits": "copy", "formats": ["text"],
                        "approval": "per_plan"}})  # bootstrap.py:72-89

    def _create_run(self, h: _Handler, req: Request) -> None:
        """POST /runs (computer_routes.py:692-848) in its order: 422, admission's 400 (:763), too many working 429
        (:631-670), then the busy pod's 503 (:673-689; the real one is for web-session callers only, :786-787)."""
        errors = _run_body_errors(req.body)
        if errors:
            return h.send_json(422, {"detail": errors})
        body = req.body
        if not body["goal"].strip():  # admission.py:333-334
            return h.send_json(400, {"detail": "Describe what you would like done."})
        features = self._features(body.get("client_features") or [])
        mode = self._mode(body["goal"], self.computer_mode, COMPUTER_MODES)
        with self._lock:
            active = sum(1 for r in self.runs.values() if r.status in ACTIVE)
            if mode == "too_many_runs" or (self.max_active_runs and active >= self.max_active_runs):
                used = max(active, self.max_active_runs)
                return h.send_json(429, {"detail": {
                    "message": f"You already have {used} tasks working. Wait for one to finish, or stop one, then start "
                               "this one.", "limit_type": "concurrent_tasks", "used": used, "limit": self.max_active_runs}})
            if mode == "busy_503" and self._busy_refused < self.busy_attempts:
                self._busy_refused += 1
                return h.send_json(503, {"detail": {"message": "Computer is busy right now. Try again in a minute.",
                                                    "limit_type": "computer_capacity"}}, (("Retry-After", "30"),))
            requested = str(body.get("effort", "auto")).lower()
            requested = requested if requested in LEVELS else "auto"
            level = "medium" if requested == "auto" else requested  # untriaged Auto is Medium (admission.py:456-463)
            run = Run(self._new_id(), self._ids, body, mode, features, level, self._resolved(body, requested, level))
            self.runs[run.id] = run
            summary = self._summary(run)  # the row as created, before the work starts (:799-848)
        gap = max(self.slow_gap_s, POLL_S) if mode in ("slow", "over_budget") else 0.0
        self._start(self._run_steps(run), run.stream, run.cancel, gap, lambda: self._stop_run(run))
        h.send_json(200, {"run": summary, "resolved": run.resolved})

    @staticmethod
    def _resolved(body: dict, requested: str, level: str) -> dict:
        """``AdmittedRun.public_dict`` and the pending flags (admission.py:278-318; computer_routes.py:836-845)."""
        matter, skill = body.get("matter_id"), body.get("skill")
        grants = list(dict.fromkeys(s["ref"].split("/", 1)[0] for s in body.get("sources") or [] if s["kind"] != "matter"))
        web = str(body.get("web", "auto")).lower()
        web = web if web in ("auto", "off", "on") else "auto"
        public = web == "on" and not matter and not grants
        decision = ({"offered": False, "required": False, "reason": "Web search is off for this task."} if web == "off"
                    else {"offered": True, "required": public})  # computer/web/decision.py:65-93
        restriction = ("mixed" if matter and grants else "matter_only" if matter else "local_only" if grants
                       else "public_only" if public else "general")
        resolved = {"matterId": matter, "grantIds": grants, "restriction": restriction, "requestedEffort": requested,
                    "resolvedEffort": level, "effortLabel": LEVELS[level][0], "effortProfileVersion": PROFILE_VERSION,
                    "web": web, "webDecision": decision, "runtimeVersion": "computer-runtime/1",
                    "skill": skill if skill and skill != "auto" else None, "warnings": []}
        if requested == "auto" or decision["offered"]:
            resolved.update(effortPending=requested == "auto", webPending=decision["offered"] and not decision["required"])
        return resolved

    def _event(self, run: Run, event: str, payload: dict, cut: bool = False) -> tuple:
        """A Computer event: the payload object enveloped once (computer/runtime/events.py:157-180)."""
        if event == "run":
            with self._lock:
                run.status = payload["status"]
        return event, envelope(payload), cut

    def _call(self, run: Run, turn: int | str, model: str, finish: str) -> None:
        """One audited model call (runtime/gateway.py:95-105; coordinator.py:1020, 7769-7777)."""
        effort = run.level if model == self.model else None
        run.audit.append({"turn": turn, "model_requested": model, "model_used": model, "effort_requested": effort,
                          "effort_sent": effort, "degradations": [], "finish_reason": finish, "usage": dict(CALL_USAGE)})

    @staticmethod
    def _usage_event(run: Run, final: bool) -> dict:
        """The live ``usage`` event (coordinator.py:1056-1080): counts only, no money."""
        return {"tokens": CALL_TOKENS * run.calls, "modelCalls": run.calls, "searches": run.searches, "pagesRead": 0,
                "documentsRead": 0, "final": final}

    def _run_steps(self, run: Run) -> Iterator[tuple]:
        """One run in the real order: executor.py:403-432 (running, opening status, effort), a first turn whose
        draft is taken back for a tool call (coordinator.py:7913-7917), the effort with its model (:1414-1417,
        7731-7748; levels send their own name as reasoning effort, policy/effort.py:189-264), the step (:1966-2000),
        the answer (:6739-6758), suggestions and the final usage (:985-1003), then the run's status and close
        (executor.py:675-699; no close while parked, :99)."""
        ev = self._event
        yield ev(run, "run", {"status": "running"})
        yield ev(run, "status", {"text": OPENING})
        self._call(run, "triage", TRIAGE_MODEL, "stop")
        yield ev(run, "effort", {"resolved": run.level, "profileVersion": PROFILE_VERSION})
        yield ev(run, "answer_delta", {"turn": 0, "text": "I'll check the statute first."})
        yield ev(run, "answer_delta", {"turn": 0, "reset": True, "text": ""})
        self._call(run, 0, self.model, "tool_calls")
        yield ev(run, "effort", {"resolved": run.level, "profileVersion": PROFILE_VERSION, "model": self.model,
                                 "modelEffortRequested": run.level, "modelEffortSent": run.level})
        if run.mode == "question" and "render.question@1" in run.features:  # runtime/clarify.py:63-103
            run.question = {"id": f"q_{run.number:016x}", "question": "Which kind of contract claim is this?",
                            "detail": "The period differs for a sale of goods.",
                            "options": [{"id": "general", "label": "A general contract"},
                                        {"id": "goods", "label": "A sale of goods (UCC)"}]}
            yield ev(run, "question", run.question)  # coordinator.py:2900, 2912
            yield ev(run, "status", {"text": WAITING})
            yield ev(run, "run", {"status": "waiting_input", "questionId": run.question["id"]})
            while not run.answered.wait(POLL_S):
                if self._stopping.is_set() or run.status != "waiting_input":
                    return  # closed, or cancelled while parked (the cancel route ended it)
            yield ev(run, "run", {"status": "running"})  # executor.py:247
            yield ev(run, "status", {"text": RESUMED})  # coordinator.py:919
        if run.mode != "no_search":  # no_search: a run that answers from the model alone
            step = {"invocationId": "inv-1", "name": "web_search", "summary": "Searching public sources for the limitation period"}
            yield ev(run, "tool", {**step, "state": "running"})
            run.searches += 1
            yield ev(run, "tool", {**step, "state": "ok"})
        yield ev(run, "usage", self._usage_event(run, final=False))
        while run.mode == "over_budget":
            yield ev(run, "usage", self._usage_event(run, final=False))
        if run.mode == "error":
            yield ev(run, "usage", self._usage_event(run, final=True))
            self._end(run, RUN_ERROR)
            yield ev(run, "run", {"status": "failed", "error": RUN_ERROR})
            yield ev(run, "close", {"reason": "failed"})
            return
        self._call(run, 1, self.model, "stop")
        for i, chunk in enumerate(RUN_DRAFT):
            yield ev(run, "answer_delta", {"turn": 1, "text": chunk}, cut=i == 0)
        yield ev(run, "citations", {"citations": [CITATION]})
        yield ev(run, "answer", {"text": RUN_ANSWER})
        run.artifact = {"id": str(uuid.UUID(int=10_000 + run.number)), "kind": "report", "title": REPORT_TITLE,
                        "ordinal": 1, "summary": {"kind": "report", "citations": 1, "limitations": 0, "tables": 0,
                                                  "sections": 2},
                        "metadata": {"kind": "memo", "format": "docx", "as_of": "2026-11-23"}}  # executor.py:1111-1118
        yield ev(run, "artifact", run.artifact)
        if "render.suggestions@1" in run.features:  # runtime/suggestions.py:25, 94-114
            self._call(run, "suggestions", SUGGESTIONS_MODEL, "stop")
            run.suggestions = ["Compare the period for a sale of goods", "Draft a client memo on accrual"]
            yield ev(run, "suggestions", {"items": run.suggestions})
        yield ev(run, "usage", self._usage_event(run, final=True))
        self._end(run)
        yield ev(run, "run", {"status": "completed"})
        yield ev(run, "close", {"reason": "completed"})

    def _stop_run(self, run: Run) -> None:
        """A stop seen at the next boundary: final usage, cancelled, close (coordinator.py:945-967; executor.py:675-699)."""
        run.stream.publish(*self._event(run, "usage", self._usage_event(run, final=True)))
        self._end(run)
        run.stream.publish(*self._event(run, "run", {"status": "cancelled"}))
        run.stream.publish(*self._event(run, "close", {"reason": "cancelled"}))

    def _end(self, run: Run, error: str = "") -> None:
        """The checkpoint written at the end (executor.py:570-660), as GET /runs/{id} shows it. Only a run that
        answered carries its answer, citations and report."""
        answered = run.artifact is not None
        totals = {"calls": run.calls, **{key: round(value * run.calls, 6) for key, value in CALL_USAGE.items()}}
        with self._lock:  # usageTotals adds every call up (gateway.py:565-583)
            run.error = error
            run.checkpoint = {"answer": RUN_ANSWER if answered else "", "citations": [CITATION] if answered else [],
                              "limitations": [], "activity": [], "coverage": None, "modelAudit": list(run.audit),
                              "usageTotals": totals, "artifacts": [run.artifact] if answered else [], "outputs": [],
                              "questions": [], **({"suggestions": run.suggestions} if run.suggestions else {}),
                              **({"question": run.question} if run.question else {})}

    def _summary(self, run: Run) -> dict:
        """``summarize_run`` (app/controller/computer_controller.py:756-780)."""
        full = self._run_dict(run)
        return {key: full[key] for key in ("id", "conversationId", "retryOf", "conversationTitle", "pinned", "matterId",
                                           "goal", "status", "errorMessage", "resolvedEffort", "createdAt", "startedAt",
                                           "completedAt", "updatedAt")}

    def _run_dict(self, run: Run) -> dict:
        """One run as the HTTP surface shows it (computer_controller.py:175-218, 740-753)."""
        body, started, resolved = run.body, run.status != "queued", run.resolved
        at = f"2026-11-23T00:{run.number % 60:02d}:00Z"
        return {
            "id": run.id, "conversationId": body.get("conversation_id") or run.id, "retryOf": None,
            "conversationTitle": None, "pinned": False, "turnId": f"t-{EPOCH_MS + run.number}",
            "matterId": body.get("matter_id"), "deviceSessionId": None, "goal": body["goal"], "status": run.status,
            "errorMessage": run.error or None, "requestedEffort": body.get("effort", "auto"),
            "resolvedEffort": run.level if started else None, "effortProfileVersion": PROFILE_VERSION if started else None,
            "requestedWeb": body.get("web", "auto"), "resolvedWeb": resolved["web"] if started else None,
            "runtimeVersion": "computer-runtime/1",
            "scope": {"matter_id": body.get("matter_id"), "grant_ids": resolved["grantIds"],  # admission.py:189-218
                      "restriction": resolved["restriction"], "web": resolved["web"], "webDecision": resolved["webDecision"],
                      "sources": [{"kind": s["kind"], "ref": s["ref"], "role": s.get("role", "evidence"),
                                   "display_name": s.get("display_name", "")} for s in body.get("sources") or []],
                      "skill": None, "client_features": list(run.features)},
            "ledger": {"entries": [{"id": "goal", "requested": body["goal"], "resolved": None, "status": "open",
                                    "depends_on": []}]},  # admission.py:258-276
            "budget": {"profile_version": PROFILE_VERSION, "limits": LIMITS, "used": {
                "ocr_pages": 0, "compute_runs": 0, "public_queries": run.searches, "pages_read": 0,
                "tool_calls": run.searches, "documents_examined": 0, "wall_seconds": 0, "model_calls": run.calls}},
            "checkpoint": run.checkpoint, "suggestions": list(run.suggestions), "question": run.question, "feedback": None,
            "createdAt": at, "startedAt": at if started else None, "completedAt": at if run.status in TERMINAL else None,
            "updatedAt": at}

    def _find_run(self, h: _Handler, run_id: str) -> Run | None:
        if (run := self.runs.get(run_id)) is None:
            h.send_json(404, {"detail": "Run not found"})  # computer_controller.py:145-150
        return run

    def _get_run(self, h: _Handler, req: Request, run_id: str) -> None:
        """GET /runs/{id} (computer_routes.py:958-987): the run and its sources (computer_controller.py:220-232)."""
        if run := self._find_run(h, run_id):
            sources = [{"id": str(uuid.UUID(int=20_000 + i)), "kind": s["kind"], "ref": s["ref"],
                        "displayName": s.get("display_name") or None, "contentVersion": None,
                        "role": s.get("role", "evidence"), "admitted": True, "processingState": None,
                        "failureReason": None, "coverage": None} for i, s in enumerate(run.body.get("sources") or [])]
            h.send_json(200, {"run": self._run_dict(run), "sources": sources})

    def _run_events(self, h: _Handler, req: Request, run_id: str) -> None:
        """GET /runs/{id}/events (computer_routes.py:990-1036): resumable from ``Last-Event-Id``."""
        if run := self._find_run(h, run_id):
            run.stream.connections += 1
            cut = run.mode == "drop" and run.stream.connections == 1
            h.relay(run.stream, req.headers.get("last-event-id") or "0-0", cut=cut)

    def _cancel_run(self, h: _Handler, req: Request, run_id: str) -> None:
        """POST /runs/{id}/cancel (computer_routes.py:1258-1287); a parked run is ended here (executor.py:271-306)."""
        if not (run := self._find_run(h, run_id)):
            return
        with self._lock:
            status = run.status
            run.status = "cancelled" if status == "waiting_input" else status
        if status in TERMINAL:
            return h.send_json(200, {"accepted": False, "status": status})
        if status == "waiting_input":
            self._end(run)
            run.stream.publish(*self._event(run, "run", {"status": "cancelled"}))
            run.stream.publish(*self._event(run, "close", {"reason": "cancelled"}))
            return h.send_json(200, {"accepted": True, "status": "cancelled"})
        run.cancel.set()
        h.send_json(200, {"accepted": True, "status": status})

    def _answer(self, h: _Handler, req: Request, run_id: str) -> None:
        """POST /runs/{id}/answer (computer_routes.py:1787-1872; runtime/clarify.py:115-145)."""
        errors = _object_errors(req.body, ["body"])
        if not errors:
            _fields(errors, req.body, ["body"], (("question_id", 1, 64, "", True, False), ("option_id", 1, 64, "", False, True),
                                                 ("text", 0, 2000, "", False, True)))
        if errors:
            return h.send_json(422, {"detail": errors})
        if not (run := self._find_run(h, run_id)):
            return
        body = req.body
        with self._lock:
            if run.status != "waiting_input" or run.question is None:
                return h.send_json(409, {"detail": "This task is not waiting for an answer."})
            if body["question_id"] != run.question["id"]:
                return h.send_json(409, {"detail": "That question has already been answered."})
            option, text = body.get("option_id"), " ".join(str(body.get("text") or "").split())
            if bool(option) == bool(text):
                return h.send_json(422, {"detail": "Choose one option, or write an answer — not both."})
            chosen = next((o for o in run.question["options"] if o["id"] == option), None)
            if option and chosen is None:
                return h.send_json(422, {"detail": "That is not one of the options offered."})
            answer = {"optionId": option, "label": chosen["label"], "text": chosen["label"]} if chosen else {"text": text}
            run.question, run.status = {**run.question, "answer": answer}, "running"
        run.answered.set()
        h.send_json(200, {"accepted": True, "status": "running", "questionId": body["question_id"]})

    def _run_usage(self, h: _Handler, req: Request, run_id: str) -> None:
        """GET /runs/{id}/usage (computer_routes.py:2459-2468; computer_usage_controller.py:220-231, 386-410,
        972-1011): camelCase counts, no money. In ``over_budget`` each poll first adds a step of calls."""
        if not (run := self._find_run(h, run_id)):
            return
        with self._lock:
            if run.mode == "over_budget" and run.status == "running":
                run.extra_calls += self.over_budget_step_calls
            n, u = run.calls, CALL_USAGE
        h.send_json(200, {"tokens": CALL_TOKENS * n, "inputTokens": u["input"] * n, "cachedInputTokens": u["cached"] * n,
                          "cacheWriteTokens": u["cacheWrite"] * n, "outputTokens": u["output"] * n,
                          "reasoningTokens": u["reasoning"] * n, "runId": run.id, "source": "record", "modelCalls": n,
                          "searches": run.searches, "pagesRead": 0, "documentsRead": 0, "ocrPages": 0})

    def _export(self, h: _Handler, req: Request, artifact_id: str) -> None:
        """GET /artifacts/{id}/export (computer_routes.py:2088-2160; computer/export.py:82-108, 1275-1287): one
        revision's bytes, named ``<title> (rev N).<ext>`` and bound to it by revision and content hash."""
        errors: list[dict] = []
        ordinal = _int_query(errors, req.query, "ordinal", None, ge=1)
        fmt = req.query.get("format", "docx")
        _check_str(errors, ["query", "format"], fmt, pattern="^(docx|pdf|markdown|xlsx|csv|pptx|source|html)$")
        if errors:
            return h.send_json(422, {"detail": errors})
        if not any(r.artifact and r.artifact["id"] == artifact_id for r in list(self.runs.values())):
            return h.send_json(404, {"detail": "Artifact not found"})
        if ordinal != 1:
            return h.send_json(404, {"detail": f"Revision {ordinal} not found"})
        if fmt not in EXPORTS:
            return h.send_json(400, {"detail": f"{fmt} is not a format this build can produce."})
        media_type, ext = EXPORTS[fmt]
        name = f"{REPORT_TITLE} (rev {ordinal}).{ext}"
        fallback = name.encode("ascii", "replace").decode("ascii").replace("?", "_").replace('"', "'")
        h.send_bytes(200, f"fake {fmt} of {REPORT_TITLE}, revision {ordinal}: {RUN_ANSWER}\n".encode(), (
            ("Content-Type", media_type),
            ("Content-Disposition", f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(name)}"),
            ("X-Decover-Revision", str(ordinal)), ("X-Decover-Content-Hash", hashlib.sha256(RUN_ANSWER.encode()).hexdigest()),
            ("Cache-Control", "private, max-age=31536000, immutable")))
