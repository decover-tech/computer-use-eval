"""Decover chat in Search mode, driven over its SSE stream: the ``decover-chat`` system (decover-eval PLAN M2.3).

A turn is ``POST /master/api/v1/agent/stream?matterId=<m>`` with ``{query, effort, web_search}``. Every chat
route needs a matter (agent_routes.py:2019-2024), so a task without its own matter runs in the target's empty
"Eval web" matter (config/targets.yaml ``matters.web``). The turn runs detached from the connection: a stream
that ends without ``close`` is a drop, and the turn is re-attached at ``/agent/tasks/{task_id}/stream`` with
``Last-Event-Id``.

Events are ``format_sse_event`` envelopes ``{"data": …, "segment"?, "message"?}``; JSON payloads inside them
are encoded twice (agent_routes.py:387-527). The streamed text arrives in segments; a ``note`` activity
supersedes a narration segment, and ``final_answer`` replaces whatever streamed (turn_close.py:556-578). At the
cap the visible draft is captured and the turn cancelled (DESIGN section 5, step 5).

Cost: the stream carries no billing usage (``context_usage`` is the context window), so chat runs record
``basis: unknown`` until R-2.
"""
from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterator

from ..meter import get_meter
from ..models import Pins, SystemManifest, Task
from ..pins import local_backend_commit
from ..targets import get_target
from ..util import utcnow
from .base import Adapter, RawResult
from .decover_api import BACKEND_REPO, ApiError, Session, is_local_origin, open_session

AGENT = "/master/api/v1/agent"
STREAM_IDLE_S = 90
MAX_REATTACH = 20
REATTACH_PAUSE_S = 2.0
JSON_EVENTS = ("conversation_info", "search_scope", "turn_state", "turn_sources", "sources", "activity", "context_usage")


def parse_sse(lines: Iterator[bytes]) -> Iterator[tuple[str, str, str | None]]:
    """(event, data, id) per SSE event; comments (``: ping``) are skipped."""
    kind, data, eid = "message", [], None
    for raw in lines:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        if line == "":
            if data:
                yield kind, "\n".join(data), eid
            kind, data, eid = "message", [], None
        elif line.startswith(":"):
            continue
        elif line.startswith("event:"):
            kind = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:][1:] if line[5:].startswith(" ") else line[5:])
        elif line.startswith("id:"):
            eid = line[3:].strip()


class ChatTurn:
    """One turn as the web app would show it, built from its events."""

    def __init__(self, started: float):
        self.started = started
        self.cursor: str | None = None
        self.conversation_id = self.task_id = self.turn_id = ""
        self.segments: dict[int, str] = {}
        self.superseded: set[int] = set()
        self.answer: str | None = None
        self.answer_at = None
        self.sources: list[dict] = []
        self.error = ""
        self.close_status = ""
        self.closed = False
        self.first_activity_s: float | None = None
        self.context_usage: dict = {}
        self.events: list[dict] = []

    def apply(self, kind: str, raw: str, eid: str | None) -> None:
        if eid:
            self.cursor = eid
        if kind == "close":  # bare JSON {"status": …}, or "Stream closed." after a stop (task_manager.py:1932-2071)
            self.closed = True
            try:
                self.close_status = str(json.loads(raw).get("status", ""))
            except (json.JSONDecodeError, AttributeError):
                self.close_status = "stopped"
            self.events.append({"type": kind, "t": self._t(), "status": self.close_status})
            return
        try:
            env = json.loads(raw)
        except json.JSONDecodeError:
            env = {"data": raw}
        data: Any = env.get("data") if isinstance(env, dict) else env
        if kind in JSON_EVENTS and isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                pass
        self.events.append({"type": kind, "t": self._t()})
        if self.first_activity_s is None and kind in ("thinking", "content_delta", "tool_call", "activity", "turn_state"):
            self.first_activity_s = self._t()
        if kind == "conversation_info" and isinstance(data, dict):
            self.conversation_id = data.get("id", self.conversation_id)
            self.task_id = data.get("task_id", self.task_id)
        elif kind == "turn_state" and isinstance(data, dict):
            self.turn_id = data.get("turn_id", self.turn_id)
        elif kind == "content_delta":
            seg = int(env.get("segment", 0)) if isinstance(env, dict) else 0
            self.segments[seg] = self.segments.get(seg, "") + str(data or "")
        elif kind == "activity" and isinstance(data, dict) and data.get("supersedes_segment") is not None:
            self.superseded.add(int(data["supersedes_segment"]))
        elif kind == "sources" and isinstance(data, list):
            self.sources = data
        elif kind == "context_usage" and isinstance(data, dict):
            self.context_usage = data
        elif kind == "final_answer":
            self.answer, self.answer_at = str(data or ""), utcnow()
        elif kind == "error":
            self.error = str(data or "the turn failed")

    def replayed(self) -> None:
        """A re-attach without a cursor replays the turn from its start: drop what was accumulated."""
        self.segments, self.superseded, self.sources, self.events = {}, set(), [], []

    def _t(self) -> float:
        return round(time.monotonic() - self.started, 3)

    def visible_draft(self) -> str:
        return "".join(self.segments[k] for k in sorted(self.segments) if k not in self.superseded)


def render(answer: str, sources: list[dict]) -> str:
    """The answer and its sources as the web app lists them: citation id, title and link."""
    if not sources:
        return answer
    lines = [f"- [{s.get('cid', '')}] {s.get('title') or s.get('url') or s.get('document_id') or ''}"
             + (f" — {s['url']}" if s.get("url") else "") for s in sources]
    return answer.rstrip() + "\n\n## Sources\n" + "\n".join(lines) + "\n"


class DecoverChatAdapter(Adapter):
    name = "decover_chat"
    spend = "decover_chat"
    external_cost = True

    def __init__(self) -> None:
        self.session: Session | None = None

    @staticmethod
    def target(system: SystemManifest) -> str:
        a = system.adapter_args
        return a.get("target") or system.target or ("local" if is_local_origin(a.get("api_origin", "")) else "")

    def spend_key(self, system: SystemManifest) -> str | None:
        return "OPENROUTER_API_KEY" if self.target(system) == "local" else None

    def matter(self, system: SystemManifest) -> str | None:
        """The empty matter a task without its own runs in (every chat route needs one)."""
        if system.adapter_args.get("matter_id"):
            return system.adapter_args["matter_id"]
        target = self.target(system)
        return get_target(target).matters.get("web") if target in ("local", "stage", "prod") else None

    def preflight(self, system: SystemManifest) -> list[str]:
        problems = []
        if not self.matter(system):
            problems.append(f"no chat matter for {self.target(system)}: set matters.web in config/targets.yaml "
                            "(an empty \"Eval web\" matter; every chat call needs a matterId)")
        try:
            open_session(system, self.target(system))
        except RuntimeError as e:
            problems.append(str(e))
        return problems

    def prepare(self, system: SystemManifest, interactive: bool = True) -> None:
        self.session = open_session(system, self.target(system))

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        if self.session is None:
            self.prepare(system)
        s = self.session
        assert s is not None
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "prompt.txt").write_text(prompt)
        matter = (task.scope.matter_id if task.scope and task.scope.matter_id else None) or self.matter(system)
        if task.scope and task.scope.fixture_folder:
            now = utcnow()
            return RawResult(now, now, "unsupported_capability", "chat takes matter documents, not local folders", raw_dir=raw_dir)
        if not matter:
            now = utcnow()
            return RawResult(now, now, "evaluator_invalid", "no chat matter configured for this target", raw_dir=raw_dir)
        a = system.adapter_args
        body = {"query": prompt, "effort": a.get("effort", "high"), "web_search": bool(a.get("web_search", True))}
        query = "?matterId=" + urllib.parse.quote(matter)
        started, submit = time.monotonic(), utcnow()
        deadline = started + cap_s
        turn = ChatTurn(started)
        try:
            stream = self._open(s, "POST", f"{s.origin}{AGENT}/stream{query}", body, None, deadline)
        except ApiError as e:
            state = "budget_exhausted" if e.status in (402, 429) else "product_error"  # 402/429: the usage gate
            return RawResult(submit, utcnow(), state, f"turn refused: {e}", raw_dir=raw_dir)
        cut, reattached = False, 0
        while True:
            try:
                for kind, data, eid in stream:
                    turn.apply(kind, data, eid)
                    if turn.closed or time.monotonic() >= deadline:
                        break
            except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError):
                pass
            if turn.closed:
                break
            if time.monotonic() >= deadline:
                cut = True
                break
            if not turn.task_id or reattached >= MAX_REATTACH:
                break
            reattached += 1  # ended without close: a drop; the turn runs on, so re-attach where it left off
            time.sleep(REATTACH_PAUSE_S)
            if turn.cursor is None:
                turn.replayed()
            try:
                stream = self._open(s, "GET", f"{s.origin}{AGENT}/tasks/{turn.task_id}/stream", None, turn.cursor, deadline)
            except ApiError:
                continue
        if cut and turn.conversation_id:
            try:
                s.call("POST", f"{s.origin}{AGENT}/conversations/{turn.conversation_id}/cancel{query}", {})
            except (ApiError, OSError):
                pass
        end = utcnow()
        messages: dict = {}
        if turn.conversation_id:
            try:
                messages = s.call("GET", f"{s.origin}{AGENT}/conversations/{turn.conversation_id}/messages{query}&limit=200") or {}
            except (ApiError, OSError):
                messages = {}
        (raw_dir / "messages.json").write_text(json.dumps(messages, indent=1))
        with (raw_dir / "events.jsonl").open("w") as f:
            for e in turn.events:
                f.write(json.dumps(e) + "\n")
        text = turn.answer if turn.answer is not None else (turn.visible_draft() if cut else None)
        if cut:
            state, reason = "timed_out", "ran to the cap; the visible draft was captured, then the turn was cancelled"
        elif turn.error or turn.close_status == "failed":
            state, reason = "product_error", turn.error or "the turn failed"
        elif not turn.closed:
            state, reason = "product_error", f"the stream ended without closing after {reattached} re-attach attempts"
        else:
            state, reason = "completed", turn.close_status or "completed"
        models = sorted({m.get("model") for m in messages.get("messages", []) if m.get("role") == "assistant" and m.get("model")})
        result = RawResult(submit, end, state, reason, final_message=render(text, turn.sources) if text else None,
                           final_message_utc=(turn.answer_at or end) if text else None, raw_dir=raw_dir,
                           events=turn.events[-200:],
                           usage={**self._turn_cost(),
                                  "context_usage": turn.context_usage, "models": models, "reattached": reattached,
                                  "first_activity_s": turn.first_activity_s, "wall_seconds": round(time.monotonic() - started, 1)})
        if system.schema_version >= 3:
            result.pins = self._pins(system, s, models)
        return result

    @staticmethod
    def _turn_cost() -> dict:
        """The chat stream reports no billing usage (R-2), but a turn that ran did spend: it is charged the plan's
        unit estimate so the caps count it, labelled as an estimate, never as a measurement."""
        unit = get_meter().prices.external.get("decover_chat_turn")
        if unit is None:
            return {"basis": "unknown: the chat stream reports no billing usage (R-2)", "cost_basis": "unknown"}
        return {"cost_usd": unit, "cost_basis": "estimated",
                "basis": f"PLAN 3.8 unit estimate per chat turn (${unit:g}); the stream reports no billing usage (R-2)"}

    def _open(self, s: Session, method: str, url: str, body: Any, last_event_id: str | None,
              deadline: float) -> Iterator[tuple[str, str, str | None]]:
        headers = {**s.headers(), "Accept": "text/event-stream", "Cache-Control": "no-cache"}
        if last_event_id:
            headers["Last-Event-Id"] = last_event_id
        data = json.dumps(body).encode() if body is not None else None
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=min(STREAM_IDLE_S, max(5.0, deadline - time.monotonic())))
        except urllib.error.HTTPError as e:
            raise ApiError(e.code, e.read()[:500].decode("utf-8", "replace")) from None
        return parse_sse(resp)

    def _pins(self, system: SystemManifest, s: Session, models: list[str]) -> Pins:
        target = self.target(system)
        try:
            version = (s.call("GET", f"{s.origin}/master/api/v1/skills") or {}).get("version")
        except (ApiError, OSError):
            version = None
        cfg = get_target(target) if target in ("local", "stage", "prod") else None
        return Pins(origin=s.origin, skills_catalog_version=version, index_type=cfg.index_type if cfg else None,
                    effort=system.adapter_args.get("effort", "high"), model_routing=models,
                    backend_commit=local_backend_commit(BACKEND_REPO) if target == "local" else "unknown",
                    adapter_version=system.adapter_version)
