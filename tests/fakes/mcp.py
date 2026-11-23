"""A local stand-in for the vendors' MCP servers (Replit, Perplexity Computer), for adapter tests (no network, no spend).

The M2 adapters drive OAuth-protected MCP servers that bill per call, so their transport, session and
polling logic has to be proved offline. This fake speaks the Streamable HTTP transport as a *dual-era*
server, because the current spec (2026-07-28) dropped the ``initialize`` handshake while vendors may
still serve the older revisions (spec "Versioning: Backward Compatibility"):

- legacy clients (2025-03-26 … 2025-11-25) open with ``initialize``; the reply carries an
  ``Mcp-Session-Id`` that every later request must send (400 without it, 404 once unknown or deleted);
  tool calls are refused until ``notifications/initialized`` arrives; DELETE ends the session;
- modern clients (2026-07-28) put the protocol version in ``params._meta`` and mirror it, the method
  and the tool name into ``MCP-Protocol-Version`` / ``Mcp-Method`` / ``Mcp-Name`` headers; answers are
  stateless and a mismatch is 400 ``HeaderMismatch`` (-32020), an unknown version 400 (-32022).

``eras`` limits the server to one era so a client's fallback path can be tested. Every POST must send
``Authorization: Bearer <token>`` (else 401 with an RFC 9728 ``resource_metadata`` challenge, as the real
Replit server does) and an ``Accept`` listing both JSON and SSE. ``stream=True`` answers requests as an
SSE stream instead of one JSON object (the server's choice per spec; clients must handle both).

``mode`` (switchable at run time) applies to ``tools/call``: ok, slow (waits ``slow_s``), error
(``isError`` result), drop (closes the connection mid-response) and unauthorized (every MCP request 401).
Vendor work is asynchronous: an app builds, a publish runs and a Computer thread works for ``polls``
status reads before it finishes. Published apps, Computer sources and asset downloads are served by the
fake itself, so crawl and download tests stay on 127.0.0.1. Result field names the vendors do not
document (Replit's statuses, for one) are this fake's own and are marked as such.
"""
from __future__ import annotations

import base64
import binascii
import html
import itertools
import json
import socket
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Literal
from urllib.parse import urlsplit

MODES = ("ok", "slow", "error", "drop", "unauthorized")
ERAS = ("legacy", "modern")
LEGACY_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")  # newest first: the fallback answer to an unknown version
MODERN_VERSIONS = ("2026-07-28",)
SENTINEL_TOKEN = "SENTINEL-MCP-TOKEN-fake"
META_VERSION = "io.modelcontextprotocol/protocolVersion"
ACCEPT = "application/json, text/event-stream"

PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602
HEADER_MISMATCH, UNSUPPORTED_VERSION = -32020, -32022  # modern-era codes (spec 2026-07-28)

_EPOCH = datetime(2026, 11, 23, 9, 0, tzinfo=timezone.utc)  # fixed clock start keeps timestamps deterministic
_JSON_TYPES: dict[str, type | tuple[type, ...]] = {"string": str, "integer": int, "boolean": bool, "array": list, "object": dict}


class ToolError(Exception):
    """A tool execution error, reported as an ``isError`` result so a model can correct itself (spec: Tools, Error Handling)."""


def check_arguments(schema: dict, args: dict) -> None:
    """Enforce the listed ``inputSchema`` on a call, so a client is tested against the same contract it discovers.

    Covers the JSON Schema subset the fakes use: required, additionalProperties false, type, enum, minimum, maximum.
    """
    props = schema.get("properties", {})
    missing = [k for k in schema.get("required", []) if k not in args]
    if missing:
        raise ToolError(f"Missing required argument(s): {', '.join(missing)}")
    extra = sorted(set(args) - set(props)) if schema.get("additionalProperties") is False else []
    if extra:
        raise ToolError(f"Unknown argument(s): {', '.join(extra)}")
    for key, value in args.items():
        prop = props.get(key, {})
        kind = prop.get("type")
        if kind and (not isinstance(value, _JSON_TYPES[kind]) or (kind == "integer" and isinstance(value, bool))):
            raise ToolError(f"Argument {key!r} must be of type {kind}")
        if "enum" in prop and value not in prop["enum"]:
            raise ToolError(f"Argument {key!r} must be one of: {', '.join(prop['enum'])}")
        if ("minimum" in prop and value < prop["minimum"]) or ("maximum" in prop and value > prop["maximum"]):
            raise ToolError(f"Argument {key!r} must be between {prop.get('minimum')} and {prop.get('maximum')}")


def _parse_time(value: str) -> datetime:
    """An ISO 8601 argument as an aware datetime (UTC when no offset is given); a bad value is the caller's to fix."""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise ToolError(f"Not an ISO 8601 date-time: {value!r}") from None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _tool(name: str, description: str, props: dict[str, dict], required: tuple[str, ...] = ()) -> dict:
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}}


def _str(description: str) -> dict:
    return {"type": "string", "description": description}


class _Personality:
    """What differs per vendor: endpoint path, OAuth metadata, tools, and the pages the fake serves itself."""

    name: str
    endpoint: str
    authorization_servers: tuple[str, ...]
    scopes: tuple[str, ...] | None  # None: the vendor documents none, so the metadata leaves the field out
    tools: list[dict]

    def __init__(self, base: str, polls: int):
        self.base = base
        self.polls = polls
        self._ticks = itertools.count(1)
        self._names = itertools.count(1)

    def call(self, name: str, args: dict) -> dict:
        """Validate against the listed schema, then run the tool. Raises ToolError for an ``isError`` result."""
        check_arguments(next(t for t in self.tools if t["name"] == name)["inputSchema"], args)
        return getattr(self, "_" + name)(args)

    def page(self, path: str) -> tuple[str, bytes] | None:
        """Content type and body for a GET the fake serves itself, or None for 404."""
        raise NotImplementedError

    def _now(self) -> datetime:
        """A clock that advances one second per state change, so ordering is real but runs are identical."""
        return _EPOCH + timedelta(seconds=next(self._ticks))

    def _new_id(self, kind: str) -> str:
        """UUID-shaped like the vendors' ids, but deterministic."""
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"fake-{self.name}-{kind}-{next(self._names)}"))


# --- Replit (docs.replit.com/platforms/mcp-server, checked 2026-11-23) -------------------------------------------------

APP_STACKS = ("react_website", "mobile_app", "design", "slides", "animation", "data_visualization", "3d_game", "document", "spreadsheet")
_LIMIT = {"type": "integer", "minimum": 1, "maximum": 50, "description": "Maximum number of apps (1-50)."}


@dataclass
class _App:
    repl_id: str
    title: str
    description: str
    app_stack: str
    updated_at: datetime
    build_polls_left: int
    changes: list[str] = field(default_factory=list)
    publish: str = "not_published"  # not_published → publishing → published (the fake's names; Replit documents none)
    publish_polls_left: int = 0
    live: dict[str, bytes] | None = None  # published pages, snapshotted at publish like a real deployment


class ReplitPersonality(_Personality):
    """Replit's official MCP server: Agent builds apps from prompts; publishing gives a public URL.

    Tool names, required/optional parameters, the 9 ``app_stack`` values and the 1-50 ``limit`` come from the
    docs; parameter types and every result shape are undocumented, so they are this fake's own choices.
    """

    name = "replit"
    endpoint = "/server/mcp"
    authorization_servers = ("https://replit.com/oidc",)
    scopes = ("apps:read", "apps:write", "offline_access")
    tools = [
        _tool("create_app_from_prompt", "Create a new app from a description. Returns its replId at once; Agent keeps building.", {
            "appDescription": _str("What to build."),
            "app_stack": {"type": "string", "enum": list(APP_STACKS), "description": "Kind of app to build."},
            "userSpecifiedAppName": _str("App title chosen by the user."),
            "userQuotes": _str("The user's own words, verbatim."),
            "attachmentSummary": _str("Summary of files the user attached."),
            "sourceReplId": _str("Duplicate this app privately instead of starting empty."),
        }, ("appDescription", "app_stack")),
        _tool("update_app_using_prompt", "Start an Agent-driven change to an existing app.", {
            "replId": _str("The app to change."), "changeDescription": _str("What to change."),
            "userQuotes": _str("The user's own words, verbatim."), "attachmentSummary": _str("Summary of files the user attached."),
        }, ("replId", "changeDescription")),
        _tool("ask_question", "Ask Agent about an app without changing it.", {
            "replId": _str("The app to ask about."), "question": _str("The question."),
        }, ("replId", "question")),
        _tool("list_apps", "Editable apps, most recently active first.", {
            "query": _str("Only apps whose title contains this text."), "limit": {**_LIMIT, "default": 25},
        }),
        _tool("search_apps", "Find apps by title terms, URL or update dates.", {
            "query": _str("Terms that must all appear in the title."), "url": _str("The app's public URL."),
            "updatedAfter": _str("ISO 8601 date-time."), "updatedBefore": _str("ISO 8601 date-time."), "limit": _LIMIT,
        }),
        _tool("resolve_app_by_name", "The one app with exactly this title.", {"name": _str("Exact app title.")}, ("name",)),
        _tool("publish_app", "Make an app public, or push its newest changes out again.", {"replId": _str("The app to publish.")}, ("replId",)),
        _tool("get_publish_status", "Whether an app is published, its current state and its public link.",
              {"replId": _str("The app to check.")}, ("replId",)),
    ]

    def __init__(self, base: str, polls: int):
        super().__init__(base, polls)
        self.apps: dict[str, _App] = {}

    def _app(self, repl_id: str) -> _App:
        if repl_id not in self.apps:
            raise ToolError(f"App not found: {repl_id}. Confirm you can edit it, then search by URL or use list_apps.")
        return self.apps[repl_id]

    def _url(self, app: _App) -> str:
        return f"{self.base}/apps/{app.repl_id}/"

    def _poll_build(self, app: _App) -> str:
        """A status read: the app reports 'building' for ``polls`` reads after a create or update, then 'ready'."""
        if app.build_polls_left:
            app.build_polls_left -= 1
            return "building"
        return "ready"

    def _summary(self, app: _App) -> dict:
        return {"replId": app.repl_id, "title": app.title, "app_stack": app.app_stack, "updatedAt": app.updated_at.isoformat(),
                "url": self._url(app) if app.live else None}

    def _create_app_from_prompt(self, a: dict) -> dict:
        description = a["appDescription"]
        if "sourceReplId" in a:
            description = f"{self._app(a['sourceReplId']).description}\n{description}"
        title = a.get("userSpecifiedAppName") or " ".join(a["appDescription"].split()[:5])
        app = _App(self._new_id("repl"), title, description, a["app_stack"], self._now(), self.polls)
        self.apps[app.repl_id] = app
        return {"replId": app.repl_id, "title": app.title, "app_stack": app.app_stack, "status": "building"}

    def _update_app_using_prompt(self, a: dict) -> dict:
        app = self._app(a["replId"])
        app.changes.append(a["changeDescription"])
        app.build_polls_left, app.updated_at = self.polls, self._now()
        return {"replId": app.repl_id, "status": "building"}

    def _ask_question(self, a: dict) -> dict:
        app = self._app(a["replId"])
        if self._poll_build(app) == "building":
            return {"replId": app.repl_id, "status": "building", "answer": "Agent is still working on this app. Ask again later."}
        done = "; ".join([app.description, *app.changes])
        return {"replId": app.repl_id, "status": "ready", "answer": f"The app is ready. It implements: {done}"}

    def _list_apps(self, a: dict) -> dict:
        query = a.get("query", "").lower()
        apps = sorted(self.apps.values(), key=lambda x: x.updated_at, reverse=True)
        return {"apps": [self._summary(x) for x in apps if query in x.title.lower()][:a.get("limit", 25)]}

    def _search_apps(self, a: dict) -> dict:
        terms = a.get("query", "").lower().split()
        after, before = (_parse_time(a[k]) if k in a else None for k in ("updatedAfter", "updatedBefore"))
        found = [x for x in sorted(self.apps.values(), key=lambda x: x.updated_at, reverse=True)
                 if all(t in x.title.lower() for t in terms)
                 and ("url" not in a or (x.live and self._url(x).rstrip("/") == a["url"].rstrip("/")))
                 and (after is None or x.updated_at > after) and (before is None or x.updated_at < before)]
        return {"apps": [self._summary(x) for x in found][:a.get("limit", 25)]}

    def _resolve_app_by_name(self, a: dict) -> dict:
        for app in self.apps.values():
            if app.title == a["name"]:
                return self._summary(app)
        raise ToolError(f"No app titled {a['name']!r}.")

    def _publish_app(self, a: dict) -> dict:
        app = self._app(a["replId"])
        if app.build_polls_left:
            raise ToolError(f"App {app.repl_id} is still being built; wait before retrying.")
        app.publish, app.publish_polls_left = "publishing", self.polls
        return {"replId": app.repl_id, "status": "publishing"}

    def _get_publish_status(self, a: dict) -> dict:
        app = self._app(a["replId"])
        app_status = self._poll_build(app)
        if app.publish == "publishing":
            if app.publish_polls_left:
                app.publish_polls_left -= 1
            else:
                app.publish, app.live = "published", self._render(app)
        return {"replId": app.repl_id, "appStatus": app_status, "status": app.publish, "published": app.publish == "published",
                "url": self._url(app) if app.live else None}

    def _render(self, app: _App) -> dict[str, bytes]:
        """Two linked static pages, so a crawler test has a link to follow."""
        title = html.escape(app.title)
        items = "".join(f"<li>{html.escape(c)}</li>" for c in app.changes)
        head = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title></head><body>'
        return {"": f'{head}<h1>{title}</h1><p>{html.escape(app.description)}</p><ul>{items}</ul>'
                    f'<a href="about.html">About</a></body></html>'.encode(),
                "about.html": f'{head}<h1>About {title}</h1><p>Built by Agent ({app.app_stack}).</p>'
                              f'<a href="./">Home</a></body></html>'.encode()}

    def page(self, path: str) -> tuple[str, bytes] | None:
        parts = path.split("/")  # "/apps/<replId>/<file>" → ["", "apps", id, file]
        app = self.apps.get(parts[2]) if len(parts) == 4 and parts[1] == "apps" else None
        body = app.live.get(parts[3]) if app and app.live else None
        return ("text/html; charset=utf-8", body) if body is not None else None


# --- Perplexity Computer (docs.perplexity.ai/docs/getting-started/integrations/computer-mcp-server, checked 2026-11-23) --

COMPUTER_MODES = ("light", "standard", "high", "ultra")
EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max")
MODELS = [  # ids are fake: Perplexity documents none and says to take them from models_list
    {"id": "fake-fast-1", "label": "Fake Fast", "description": "Quick answers.", "fast": True,
     "efforts": ["none", "low"], "default_effort": "low"},
    {"id": "fake-frontier-1", "label": "Fake Frontier", "description": "Long research tasks.", "fast": False,
     "efforts": ["medium", "high", "xhigh", "max"], "default_effort": "high"},
]


@dataclass
class _Thread:
    thread_id: str
    messages: list[str]
    reads_left: int
    task_status: str = "working"  # working → completed | cancelled (documented task_status values)


class PerplexityPersonality(_Personality):
    """Perplexity's Computer MCP server, without the MCP Tasks extension: a call returns a ``timeout`` event
    while Computer keeps working, and ``read_thread`` is polled until ``web_state.task_status`` is completed.

    Covers the tools a capped research run needs (call, read, assets, download, models, cancel); the
    interactive ones (answer_question, confirm_action_*, notify_connected, projects_list,
    create_attachment_upload) are left out. Field names follow the docs; values are fake.
    """

    name = "perplexity"
    endpoint = "/rest/computer/mcp"
    authorization_servers = ("https://www.perplexity.ai",)  # unverified: the docs name no authorization server
    scopes = None
    tools = [
        _tool("call_perplexity_computer", "Send a message to Computer: a new thread, or a follow-up with thread_id.", {
            "message": _str("The task or follow-up."),
            "thread_id": _str("Continue this thread; omit to start a new one."),
            "attachment_urls": {"type": "array", "items": {"type": "string"}, "description": "Uploaded attachment URLs."},
            "incognito": {"type": "boolean", "description": "New conversations only; no memory."},
            "mode": {"type": "string", "enum": list(COMPUTER_MODES), "description": "Cannot be combined with model."},
            "model": _str("An id from models_list. Cannot be combined with mode."),
            "effort": {"type": "string", "enum": list(EFFORTS), "description": "Requires model; one of its efforts."},
        }),
        _tool("read_thread", "Transcript and live state of a thread.", {"thread_id": _str("The thread.")}, ("thread_id",)),
        _tool("list_thread_assets", "Files a thread produced.", {
            "thread_id": _str("The thread."), "entry_id": _str("Only assets of this entry."), "cursor": _str("Page cursor."),
        }, ("thread_id",)),
        _tool("create_asset_download", "A short-lived download URL for an asset.", {
            "thread_id": _str("The thread."), "asset_id": _str("The asset."),
        }, ("thread_id", "asset_id")),
        _tool("models_list", "Modes and models Computer accepts.", {}),
        _tool("cancel_task", "Stop Computer working on a thread.", {"thread_id": _str("The thread.")}, ("thread_id",)),
    ]

    def __init__(self, base: str, polls: int):
        super().__init__(base, polls)
        self.threads: dict[str, _Thread] = {}

    def _thread(self, thread_id: str) -> _Thread:
        if thread_id not in self.threads:
            raise ToolError(f"Thread not found: {thread_id}. Only threads you own can be read.")
        return self.threads[thread_id]

    def _sources(self) -> list[dict]:
        return [{"url": f"{self.base}/sources/{n}", "title": f"Fake source {n}"} for n in (1, 2)]

    def _answer(self, thread: _Thread) -> str:
        """Markdown with numbered citations and a sources list, the shape the scorers parse."""
        listed = "\n".join(f"{n}. [{s['title']}]({s['url']})" for n, s in enumerate(self._sources(), 1))
        return (f"Answer to: {thread.messages[-1]}\n\nThe first finding is documented [1]; the second confirms it [2].\n\n"
                f"Sources:\n{listed}")

    def _asset(self, thread: _Thread) -> dict:
        body = self._answer(thread).encode()
        return {"asset_id": f"asset-{thread.thread_id}", "entry_id": f"entry-{len(thread.messages)}", "filename": "report.md",
                "mime_type": "text/markdown", "size_bytes": len(body), "asset_type": "file",
                "created_at": int(_EPOCH.timestamp()), "is_primary_asset": True, "root_asset_id": None,
                "parent_asset_id": None, "published_url": None}

    def _state(self, thread: _Thread) -> dict:
        done = thread.task_status == "completed"
        return {"thread_id": thread.thread_id, "task_status": thread.task_status,
                "text": self._answer(thread) if done else "", "sources": self._sources() if done else [],
                "files": [self._asset(thread)["filename"]] if done else []}

    def _call_perplexity_computer(self, a: dict) -> dict:
        if "message" not in a:
            raise ToolError("message is required.")
        if "mode" in a and "model" in a:
            raise ToolError("mode cannot be combined with model.")
        if "effort" in a and "model" not in a:
            raise ToolError("effort requires model.")
        if "model" in a:
            model = next((m for m in MODELS if m["id"] == a["model"]), None)
            if model is None:
                raise ToolError(f"Unknown model {a['model']!r}; use an id from models_list.")
            if "effort" in a and a["effort"] not in model["efforts"]:
                raise ToolError(f"Model {model['id']} supports efforts: {', '.join(model['efforts'])}.")
        if "thread_id" in a:
            if a.get("incognito"):
                raise ToolError("incognito cannot be combined with thread_id.")
            thread = self._thread(a["thread_id"])
            thread.messages.append(a["message"])
            thread.reads_left, thread.task_status = self.polls, "working"
        else:
            thread = _Thread(self._new_id("thread"), [a["message"]], self.polls)
            self.threads[thread.thread_id] = thread
        if not self.polls:  # finished inside the synchronous wait
            thread.task_status = "completed"
            return {"event": "complete", **self._state(thread)}
        return {"event": "timeout", **self._state(thread)}  # still working: poll read_thread, never call again

    def _read_thread(self, a: dict) -> dict:
        thread = self._thread(a["thread_id"])
        if thread.task_status == "working":
            if thread.reads_left:
                thread.reads_left -= 1
            else:
                thread.task_status = "completed"
        state = self._state(thread)
        status = "running" if thread.task_status == "working" else "idle"
        reply = state["text"] or ("Cancelled." if thread.task_status == "cancelled" else "Working…")
        transcript = "".join(f"## User\n\n{m}\n\n" for m in thread.messages) + f"## Assistant\n\n{reply}"
        step = {"id": "step-1", "title": "Searching the web", "type": "search", "status": thread.task_status,
                "started_at": _EPOCH.isoformat(), "completed_at": _EPOCH.isoformat() if status == "idle" else None,
                "sources": self._sources()}
        return {"thread_id": thread.thread_id, "event": "transcript", "status": status, "text": transcript,
                "web_state": {"thread_status": status, "wake_at": None, "task_status": thread.task_status, "steps": [step]}}

    def _list_thread_assets(self, a: dict) -> dict:
        thread = self._thread(a["thread_id"])
        assets = [self._asset(thread)] if thread.task_status == "completed" else []
        return {"assets": [x for x in assets if a.get("entry_id", x["entry_id"]) == x["entry_id"]], "next_cursor": None}

    def _create_asset_download(self, a: dict) -> dict:
        thread = self._thread(a["thread_id"])
        if thread.task_status != "completed" or a["asset_id"] != self._asset(thread)["asset_id"]:
            raise ToolError(f"Asset not found: {a['asset_id']}.")
        return {"asset_id": a["asset_id"], "url": f"{self.base}/downloads/{a['asset_id']}", "expires_in_seconds": 3600}

    def _models_list(self, a: dict) -> dict:
        fast, frontier = MODELS
        return {"default_mode": "standard", "default_model": None, "models": MODELS,
                "modes": [{"mode": m, "model": model["id"], "effort": model["default_effort"]}
                          for m, model in zip(COMPUTER_MODES, (fast, fast, frontier, frontier))]}

    def _cancel_task(self, a: dict) -> dict:
        thread = self._thread(a["thread_id"])
        thread.task_status = "cancelled"
        return {"thread_id": thread.thread_id, "event": "cancelled", "task_status": "cancelled"}

    def page(self, path: str) -> tuple[str, bytes] | None:
        if path.startswith("/sources/"):
            n = html.escape(path.rsplit("/", 1)[1])
            return "text/html; charset=utf-8", (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
                                                f"<title>Fake source {n}</title></head><body><p>Fake source {n} documents the finding.</p>"
                                                "</body></html>").encode()
        for thread in self.threads.values():
            if thread.task_status == "completed" and path == f"/downloads/{self._asset(thread)['asset_id']}":
                return "text/markdown; charset=utf-8", self._answer(thread).encode()
        return None


PERSONALITIES: dict[str, type[_Personality]] = {"replit": ReplitPersonality, "perplexity": PerplexityPersonality}


# --- transport ----------------------------------------------------------------------------------------------------------

class FakeMCPServer:
    """One fake vendor MCP server on 127.0.0.1. Use as a context manager or call ``close()``.

    ``requests`` records every HTTP request: method, path, headers (lowercased names), JSON-RPC method and params.
    """

    def __init__(self, personality: Literal["replit", "perplexity"], *, mode: str = "ok", eras: tuple[str, ...] = ERAS,
                 stream: bool = False, token: str = SENTINEL_TOKEN, polls: int = 2, slow_s: float = 2.0):
        if mode not in MODES or not eras or set(eras) - set(ERAS):
            raise ValueError(f"mode must be one of {MODES}; eras a non-empty subset of {ERAS}")
        self.mode = mode
        self.eras = eras
        self.stream = stream
        self.token = token
        self.slow_s = slow_s
        self.requests: list[dict[str, Any]] = []
        self.sessions: dict[str, bool] = {}  # legacy session id → initialized notification received
        self._lock = threading.Lock()
        self._closing = threading.Event()
        self._session_ids = itertools.count(1)
        self._event_ids = itertools.count(1)
        self.server = _Server(("127.0.0.1", 0), _Handler)
        self.server.fake = self
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.personality = PERSONALITIES[personality](self.base, polls)
        self.url = self.base + self.personality.endpoint
        self.metadata_url = f"{self.base}/.well-known/oauth-protected-resource{self.personality.endpoint}"
        self.server_info = {"name": f"fake-{personality}-mcp", "version": "0.0.0"}
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()  # fast close()

    def supported_versions(self) -> list[str]:
        return [*(MODERN_VERSIONS if "modern" in self.eras else ()), *(LEGACY_VERSIONS if "legacy" in self.eras else ())]

    def resource_metadata(self) -> dict:
        """RFC 9728 protected-resource metadata, the document the 401 challenge points at."""
        p = self.personality
        doc = {"resource": self.url, "resource_name": self.server_info["name"],
               "authorization_servers": list(p.authorization_servers), "bearer_methods_supported": ["header"]}
        return doc | ({"scopes_supported": list(p.scopes)} if p.scopes else {})

    def new_session(self) -> str:
        with self._lock:
            sid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{self.base}/session/{next(self._session_ids)}"))
            self.sessions[sid] = False
        return sid

    def record(self, handler: BaseHTTPRequestHandler, msg: Any) -> None:
        rpc = msg if isinstance(msg, dict) else {}
        with self._lock:
            self.requests.append({"method": handler.command, "path": handler.path,
                                  "headers": {k.lower(): v for k, v in handler.headers.items()},
                                  "rpc_method": rpc.get("method"), "params": rpc.get("params")})

    def next_event_id(self) -> int:
        with self._lock:
            return next(self._event_ids)

    def close(self) -> None:
        self._closing.set()  # wakes handlers sleeping in slow mode
        self.server.shutdown()
        self.server.server_close()

    def __enter__(self) -> FakeMCPServer:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    fake: FakeMCPServer


_NO_BODY = object()  # a POST whose body is not JSON


def _decode_header(value: str | None) -> str | None:
    """Undo the spec's ``=?base64?…?=`` sentinel encoding used for non-ASCII Mcp-Name values."""
    if value and value.startswith("=?base64?") and value.endswith("?="):
        try:
            return base64.b64decode(value[9:-2], validate=True).decode()
        except (binascii.Error, UnicodeDecodeError):
            return None
    return value


class _Handler(BaseHTTPRequestHandler):
    server: _Server
    era = "legacy"  # set per request; decides the SSE framing (legacy streams start with a priming event)

    def log_message(self, *args: object) -> None:  # keep test output clean
        pass

    @property
    def fake(self) -> FakeMCPServer:
        return self.server.fake

    # --- HTTP methods ---

    def do_GET(self) -> None:
        self.fake.record(self, None)
        path = urlsplit(self.path).path
        if path == self.fake.personality.endpoint:  # no standalone SSE stream (optional in legacy, removed in modern)
            return self._send(405, b"", "text/plain", {"Allow": "POST, DELETE" if "legacy" in self.fake.eras else "POST"})
        if path == urlsplit(self.fake.metadata_url).path:
            return self._send(200, json.dumps(self.fake.resource_metadata()).encode(), "application/json")
        with self.fake._lock:
            page = self.fake.personality.page(path)
        if page is None:
            return self._send(404, b"not found", "text/plain")
        self._send(200, page[1], page[0])

    def do_DELETE(self) -> None:
        self.fake.record(self, None)
        if urlsplit(self.path).path != self.fake.personality.endpoint:
            return self._send(404, b"not found", "text/plain")
        if "legacy" not in self.fake.eras:
            return self._send(405, b"", "text/plain", {"Allow": "POST"})
        if not self._admitted():
            return
        sid = self.headers.get("mcp-session-id")
        if sid is None:
            return self._error(400, None, INVALID_REQUEST, "Bad Request: missing Mcp-Session-Id header")
        with self.fake._lock:
            known = self.fake.sessions.pop(sid, None) is not None
        self._send(200 if known else 404, b"", "text/plain")

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("content-length") or 0))
        try:
            msg = json.loads(raw)
        except ValueError:
            msg = _NO_BODY
        self.fake.record(self, msg)
        if urlsplit(self.path).path != self.fake.personality.endpoint:
            return self._send(404, b"not found", "text/plain")
        if not self._admitted():
            return
        accept = self.headers.get("accept", "")
        if "application/json" not in accept or "text/event-stream" not in accept:
            return self._error(406, None, INVALID_REQUEST, "Not Acceptable: Accept must list application/json and text/event-stream")
        if msg is _NO_BODY:
            return self._error(400, None, PARSE_ERROR, "Parse error")
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":  # batches were removed in 2025-06-18
            return self._error(400, None, INVALID_REQUEST, "Invalid Request: the body must be one JSON-RPC 2.0 message")
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
        meta = params.get("_meta")
        if "modern" in self.fake.eras and isinstance(meta, dict) and META_VERSION in meta:
            self.era = "modern"
            return self._modern(msg, params, meta[META_VERSION])
        if "legacy" in self.fake.eras:
            return self._legacy(msg, params)
        # A modern-only server cannot serve a legacy client; it names its versions, the only diagnostic that client gets.
        self._error(400, msg.get("id"), HEADER_MISMATCH,
                    f"Missing MCP-Protocol-Version, Mcp-Method and _meta; supported protocol versions: {', '.join(MODERN_VERSIONS)}")

    # --- gates ---

    def _admitted(self) -> bool:
        """Origin check (DNS-rebinding defence the spec requires), then the bearer token, as a real OAuth resource does."""
        origin = self.headers.get("origin")
        if origin is not None and origin != self.fake.base:
            self._error(403, None, INVALID_REQUEST, "Forbidden: invalid Origin")
            return False
        auth = self.headers.get("authorization")
        if self.fake.mode == "unauthorized" or auth != f"Bearer {self.fake.token}":
            challenge = f'Bearer resource_metadata="{self.fake.metadata_url}"' + (', error="invalid_token"' if auth else "")
            body = {"error": "invalid_token" if auth else "unauthorized", "error_description": "Authentication required"}
            self._send(401, json.dumps(body).encode(), "application/json", {"WWW-Authenticate": challenge})
            return False
        return True

    # --- eras ---

    def _modern(self, msg: dict, params: dict, version: str) -> None:
        method, rid, h = msg.get("method"), msg.get("id"), self.headers
        if h.get("mcp-protocol-version") != version:
            return self._error(400, rid, HEADER_MISMATCH, f"MCP-Protocol-Version header {h.get('mcp-protocol-version')!r} does not match _meta {version!r}")
        if version not in MODERN_VERSIONS:
            return self._error(400, rid, UNSUPPORTED_VERSION, "Unsupported protocol version",
                               {"supported": self.fake.supported_versions(), "requested": version})
        if h.get("mcp-method") != method:
            return self._error(400, rid, HEADER_MISMATCH, f"Mcp-Method header {h.get('mcp-method')!r} does not match body {method!r}")
        if method == "tools/call" and _decode_header(h.get("mcp-name")) != params.get("name"):
            return self._error(400, rid, HEADER_MISMATCH, f"Mcp-Name header {h.get('mcp-name')!r} does not match body {params.get('name')!r}")
        if "id" not in msg:
            return self._send(202, b"", "text/plain")
        if method == "server/discover":
            return self._reply(rid, {"resultType": "complete", "supportedVersions": self.fake.supported_versions(),
                                     "capabilities": {"tools": {}}, "_meta": {"io.modelcontextprotocol/serverInfo": self.fake.server_info}})
        if method == "tools/list":
            return self._reply(rid, {"resultType": "complete", "tools": self.fake.personality.tools})
        if method == "tools/call":
            return self._tool_call(rid, params)
        self._error(404, rid, METHOD_NOT_FOUND, f"Method not found: {method}")

    def _legacy(self, msg: dict, params: dict) -> None:
        method, rid = msg.get("method"), msg.get("id")
        if method == "initialize":
            requested = params.get("protocolVersion")
            version = requested if requested in LEGACY_VERSIONS else LEGACY_VERSIONS[0]
            return self._reply(rid, {"protocolVersion": version, "capabilities": {"tools": {"listChanged": False}},
                                     "serverInfo": self.fake.server_info}, {"Mcp-Session-Id": self.fake.new_session()})
        sid = self.headers.get("mcp-session-id")
        if sid is None:
            return self._error(400, rid, INVALID_REQUEST, "Bad Request: missing Mcp-Session-Id header")
        with self.fake._lock:
            initialized = self.fake.sessions.get(sid)
        if initialized is None:
            return self._error(404, rid, INVALID_REQUEST, "Session not found")
        version = self.headers.get("mcp-protocol-version")
        if version is not None and version not in LEGACY_VERSIONS:
            return self._error(400, rid, INVALID_REQUEST, f"Unsupported MCP-Protocol-Version: {version}")
        if rid is None or method is None:  # a notification, or a client's response to a server request
            if method == "notifications/initialized":
                with self.fake._lock:
                    self.fake.sessions[sid] = True
            return self._send(202, b"", "text/plain")
        if method == "ping":
            return self._reply(rid, {})
        if not initialized:
            return self._reply(rid, error={"code": INVALID_REQUEST, "message": "Received request before initialization was complete"})
        if method == "tools/list":
            return self._reply(rid, {"tools": self.fake.personality.tools})
        if method == "tools/call":
            return self._tool_call(rid, params)
        self._reply(rid, error={"code": METHOD_NOT_FOUND, "message": f"Method not found: {method}"})

    # --- tools ---

    def _tool_call(self, rid: Any, params: dict) -> None:
        fake, name, args = self.fake, params.get("name"), params.get("arguments") or {}
        if name not in {t["name"] for t in fake.personality.tools}:
            return self._reply(rid, error={"code": INVALID_PARAMS, "message": f"Unknown tool: {name}"})
        if fake.mode == "slow":
            fake._closing.wait(fake.slow_s)
        if fake.mode == "error":
            result = {"content": [{"type": "text", "text": f"Fake {fake.personality.name} error: the service failed to run {name}."}],
                      "isError": True}
        else:
            try:
                with fake._lock:
                    payload = fake.personality.call(name, args)
                result = {"content": [{"type": "text", "text": json.dumps(payload)}], "structuredContent": payload, "isError": False}
            except ToolError as e:
                result = {"content": [{"type": "text", "text": str(e)}], "isError": True}
        self._reply(rid, {"resultType": "complete", **result} if self.era == "modern" else result, drop=fake.mode == "drop")

    # --- responses ---

    def _reply(self, rid: Any, result: dict | None = None, headers: dict[str, str] | None = None, *,
               error: dict | None = None, drop: bool = False) -> None:
        """A JSON-RPC response, as one JSON object or an SSE stream; ``drop`` cuts the connection halfway through."""
        message = json.dumps({"jsonrpc": "2.0", "id": rid, **({"error": error} if error else {"result": result})})
        if not self.fake.stream:
            data = message.encode()
            return self._send(200, data, "application/json", headers, cut=len(data) // 2 if drop else None)
        prime = f"id: {self.fake.next_event_id()}\ndata:\n\n" if self.era == "legacy" else ""  # lets a legacy client resume
        event = f"event: message\nid: {self.fake.next_event_id()}\ndata: {message}\n\n"
        self._send(200, (prime + event).encode(), "text/event-stream", {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", **(headers or {})},
                   cut=len(prime) if drop else None, length=False)

    def _error(self, status: int, rid: Any, code: int, message: str, data: dict | None = None) -> None:
        error = {"code": code, "message": message, **({"data": data} if data else {})}
        self._send(status, json.dumps({"jsonrpc": "2.0", "id": rid, "error": error}).encode(), "application/json")

    def _send(self, status: int, body: bytes, ctype: str, headers: dict[str, str] | None = None, *,
              cut: int | None = None, length: bool = True) -> None:
        """Write a response; ``cut`` writes only that many body bytes and then closes the socket (drop mode)."""
        try:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            if length:
                self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body if cut is None else body[:cut])
            self.wfile.flush()
            if cut is not None:
                self.close_connection = True
                self.connection.shutdown(socket.SHUT_RDWR)
        except (BrokenPipeError, ConnectionResetError):  # the client gave up first (slow mode); nothing to tell it
            self.close_connection = True
