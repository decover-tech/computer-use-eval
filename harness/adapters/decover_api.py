"""Decover Computer driven through its own HTTP API against a local backend (stdlib only).

Sign-in is the device grant approved with the dev identity header, which a backend accepts only in
local development; the adapter refuses any origin that is not this machine. A run is started with the
body the desktop app sends, its event stream is followed (resuming with Last-Event-Id after a dropped
connection), a clarifying question is answered from the task's scripted replies, and at the cap the
visible draft is snapshotted before the run is cancelled (DESIGN.md section 5, step 5).

The final message is the answer followed by its sources, as the app shows them: every citation id with
its title and link (web) or document and locator (matter, local files). Files are exported through the
same endpoint as the app's Save a copy.

Local-folder tasks run through `plugins/computer/scripts/eval-run.ts`, which assembles the app's own run
manager and device tools around a freshly generated fixture folder; the run is then read back and its
files exported here like any other.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from ..models import Intervention, SystemManifest, Task
from ..util import utcnow
from .base import Adapter, RawResult
from .operator import DEFAULT_REPLY

CLIENT_ID = "decover-computer"
DEV_IDENTITY = "DEC-53bcab3092a66ef5d544f2d7de64dae4"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
TERMINAL = {"completed", "partially_completed", "failed", "cancelled"}
PARKED = {"waiting_input", "waiting_approval"}
# What the desktop app advertises (plugins/computer/src/shared/config.ts). No device.compute@1: this
# client has no sandbox, so code runs are not offered to API-driven tasks.
CLIENT_FEATURES = [
    "render.blocks@1", "device.local.search_many@1", "device.local.read_many@1", "evidence.web@1", "evidence.dates@1", "export.pptx@1",
    "device.local.manifest@1", "device.fileops@1", "device.fileops@2", "device.save@1", "device.local.ocr@1",
    "device.local.ocr@2", "render.answer_draft@1", "render.answer_draft@2", "render.citations_live@1", "evidence.standing@1",
    "render.suggestions@1", "render.question@1", "render.method@1", "compute.staged_inputs@1", "render.brief@1",
    "render.chart_fence@1",
]
EXPORTABLE = ("docx", "pdf", "pptx", "xlsx")
STREAM_IDLE_S = 90
RECONNECT_PAUSE_S = 3


class ApiError(RuntimeError):
    def __init__(self, status: int, detail: str):
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


def is_local_origin(origin: str) -> bool:
    parsed = urllib.parse.urlparse(origin)
    return parsed.scheme in ("http", "https") and (parsed.hostname or "") in LOCAL_HOSTS


class Session:
    """A signed-in desktop session: device grant, access token, single-flight refresh."""

    def __init__(self, origin: str, identity: str = DEV_IDENTITY, client_version: str = "eval"):
        if not is_local_origin(origin):
            raise RuntimeError(f"refusing {origin}: the dev identity header is only for a local backend")
        self.origin = origin.rstrip("/")
        self.identity = identity
        self.client = f"{CLIENT_ID}/{client_version}"
        self.api = f"{self.origin}/master/api/v1/plugins/computer"
        self.oauth = f"{self.origin}/master/api/v1/plugins/oauth"
        self.access = ""
        self.refresh_token = ""
        self.expires_at = 0.0

    def _raw(self, method: str, url: str, body: Any = None, headers: dict | None = None, timeout: float = 60) -> tuple[int, dict, bytes]:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            **({"Content-Type": "application/json"} if data is not None else {}), **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                detail = json.loads(raw)
            except Exception:
                detail = raw.decode(errors="replace")[:500]
            raise ApiError(e.code, json.dumps(detail) if not isinstance(detail, str) else detail) from None

    def sign_in(self) -> None:
        _, _, raw = self._raw("POST", f"{self.oauth}/device/code", {"client_id": CLIENT_ID, "scope": "plugin"})
        code = json.loads(raw)
        self._raw("POST", f"{self.oauth}/device/approve", {"user_code": code["user_code"]}, {"X-DECOVER-ID": self.identity})
        deadline = time.monotonic() + 30
        while True:
            try:
                _, _, raw = self._raw("POST", f"{self.oauth}/device/token", {
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code", "device_code": code["device_code"], "client_id": CLIENT_ID})
                self._adopt(json.loads(raw))
                return
            except ApiError as e:
                if "authorization_pending" not in e.detail or time.monotonic() > deadline:
                    raise
                time.sleep(1)

    def _adopt(self, tokens: dict) -> None:
        self.access = tokens["access_token"]
        self.refresh_token = tokens.get("refresh_token", self.refresh_token)
        self.expires_at = time.monotonic() + float(tokens.get("expires_in", 3600))

    def renew(self) -> None:
        _, _, raw = self._raw("POST", f"{self.oauth}/device/refresh", {
            "grant_type": "refresh_token", "refresh_token": self.refresh_token, "client_id": CLIENT_ID})
        self._adopt(json.loads(raw))

    def headers(self) -> dict:
        if self.access and time.monotonic() > self.expires_at - 120:
            self.renew()
        return {"Authorization": f"Bearer {self.access}", "X-Decover-Client": self.client}

    def call(self, method: str, path: str, body: Any = None, timeout: float = 60) -> Any:
        url = path if path.startswith("http") else f"{self.api}{path}"
        try:
            _, _, raw = self._raw(method, url, body, self.headers(), timeout)
        except ApiError as e:
            if e.status != 401 or not self.refresh_token:
                raise
            self.renew()
            _, _, raw = self._raw(method, url, body, self.headers(), timeout)
        return json.loads(raw) if raw else None

    def download(self, path: str, timeout: float = 300) -> tuple[bytes, dict]:
        _, headers, raw = self._raw("GET", f"{self.api}{path}", None, self.headers(), timeout)
        return raw, headers

    def events(self, run_id: str, cursor: str, idle_s: float = STREAM_IDLE_S) -> Iterator[tuple[str, Any, str | None]]:
        """One connection to the run's event stream: (type, payload, id) until it ends or goes idle."""
        headers = {**self.headers(), "Accept": "text/event-stream", "Cache-Control": "no-cache"}
        if cursor != "0-0":
            headers["Last-Event-Id"] = cursor
        req = urllib.request.Request(f"{self.api}/runs/{run_id}/events", headers=headers)
        with urllib.request.urlopen(req, timeout=idle_s) as r:
            kind, data, eid = "message", [], None
            for line in r:
                line = line.decode("utf-8", errors="replace").rstrip("\r\n")
                if line == "":
                    if data:
                        raw = "\n".join(data)
                        try:
                            parsed = json.loads(raw)
                        except json.JSONDecodeError:
                            parsed = {"data": raw}
                        payload = parsed.get("data", parsed) if isinstance(parsed, dict) else parsed
                        yield kind, payload, eid
                    kind, data, eid = "message", [], None
                elif line.startswith("event:"):
                    kind = line[6:].strip()
                elif line.startswith("data:"):
                    data.append(line[5:][1:] if line[5:].startswith(" ") else line[5:])
                elif line.startswith("id:"):
                    eid = line[3:].strip()


def render_final_message(answer: str, citations: list[dict]) -> str:
    """The answer and, under it, each cited source as the app shows it."""
    if not citations:
        return answer
    lines = []
    for c in citations:
        cid, name = c.get("id", ""), c.get("displayName") or c.get("relPath") or ""
        if c.get("origin") == "web":
            lines.append(f"- [{cid}] {name} — {c.get('url', '')}" + (f" ({c['published']})" if c.get("published") else ""))
        else:
            loc = c.get("locator") or {}
            where = f", page {loc['page']}" if isinstance(loc, dict) and loc.get("page") else ""
            lines.append(f"- [{cid}] {name}{where}")
    return answer.rstrip() + "\n\n## Sources\n" + "\n".join(lines) + "\n"


def clarification_reply(task: Task, question: dict) -> str:
    text = f"{question.get('question', '')} {question.get('detail', '')}".lower()
    for c in task.clarifications:
        if c.trigger.lower() in text:
            return c.reply
    return DEFAULT_REPLY


class Follower:
    """The run as the app would show it, built from its events."""

    def __init__(self, started: float):
        self.started = started
        self.cursor = "0-0"
        self.events: list[dict] = []
        self.status = "queued"
        self.error = ""
        self.answer: str | None = None
        self.answer_at: datetime | None = None
        self.draft: dict[int, str] = {}
        self.citations: list[dict] = []
        self.limitations: list[str] = []
        self.artifacts: dict[str, dict] = {}
        self.effort: dict = {}
        self.first_activity_s: float | None = None
        self.post_s: float | None = None
        self.question: dict | None = None
        self.closed = False

    def apply(self, kind: str, payload: Any, eid: str | None) -> None:
        if eid:
            self.cursor = eid
        p = payload if isinstance(payload, dict) else {}
        self.events.append({"type": kind, "t": round(time.monotonic() - self.started, 3),
                            **({k: p[k] for k in ("status", "name", "state", "text", "resolved") if k in p and not isinstance(p[k], (dict, list))})})
        if self.first_activity_s is None and kind in ("status", "tool", "answer_delta", "answer", "progress", "local_tool_invocation"):
            self.first_activity_s = time.monotonic() - self.started
        if kind == "run":
            self.status = p.get("status", self.status)
            self.error = p.get("error") or self.error
        elif kind == "answer":
            self.answer, self.answer_at = p.get("text", ""), utcnow()
        elif kind == "answer_delta":
            turn = int(p.get("turn", 0))
            self.draft[turn] = "" if p.get("reset") else self.draft.get(turn, "") + p.get("text", "")
        elif kind == "citations":
            self.citations = list(p.get("citations") or [])
        elif kind == "limitation":
            self.limitations.append(p.get("text", ""))
        elif kind == "artifact" and p.get("id"):
            self.artifacts[p["id"]] = {**p, "available": utcnow()}
        elif kind == "effort":
            self.effort.update(p)
        elif kind == "question":
            self.question = p
        elif kind == "close":
            self.closed = True

    def visible_draft(self) -> str:
        return self.draft[max(self.draft)] if self.draft else ""


class DecoverApiAdapter(Adapter):
    name = "decover_api"
    spend = "decover_computer"
    external_cost = True

    def spend_key(self, system: SystemManifest) -> str | None:
        # A local slot calls models with the dev OpenRouter key the eval's judges also use.
        return "OPENROUTER_API_KEY" if is_local_origin(system.adapter_args.get("api_origin", "")) else None

    def __init__(self):
        self.session: Session | None = None

    def preflight(self, system: SystemManifest) -> list[str]:
        origin = system.adapter_args.get("api_origin", "")
        if not is_local_origin(origin):
            return [f"api_origin must be a local backend (got {origin!r})"]
        try:
            with urllib.request.urlopen(f"{origin.rstrip('/')}/health", timeout=10) as r:
                return [] if r.status == 200 else [f"{origin}/health answered {r.status}"]
        except Exception as e:
            return [f"{origin} is not answering: {type(e).__name__}"]

    def prepare(self, system: SystemManifest, interactive: bool = True) -> None:
        a = system.adapter_args
        self.session = Session(a["api_origin"], a.get("identity", DEV_IDENTITY), a.get("client_version", "eval"))
        try:
            self.session.sign_in()
        except Exception as e:
            raise RuntimeError(f"sign-in to {a['api_origin']} failed: {e}") from e

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        if self.session is None:
            self.prepare(system)
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "prompt.txt").write_text(prompt)
        through_app = bool(system.adapter_args.get("matter_through_app"))
        if task.scope and (task.scope.fixture_folder or (task.scope.matter_id and through_app)):
            return self._execute_local(task, system, workdir, cap_s, raw_dir, prompt)
        return self._execute_api(task, system, workdir, cap_s, raw_dir, prompt)

    # --- API-driven runs: matter, web or neither ---

    def _body(self, task: Task, system: SystemManifest, prompt: str) -> dict:
        a = system.adapter_args
        return {"goal": prompt, "matter_id": task.scope.matter_id if task.scope else None, "sources": [],
                "client_features": list(a.get("client_features", CLIENT_FEATURES)),
                "effort": a.get("effort", "auto"), "web": a.get("web", "auto"),
                **({"client_tz": a["client_tz"]} if a.get("client_tz") else {})}

    def _execute_api(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        s = self.session
        assert s is not None
        started = time.monotonic()
        submit = utcnow()
        try:
            created = s.call("POST", "/runs", self._body(task, system, prompt))
            follower_post_s = time.monotonic() - started
        except ApiError as e:
            end = utcnow()
            state = "budget_exhausted" if e.status in (402, 429) else "product_error"
            return RawResult(submit, end, state, f"run refused: {e}", raw_dir=raw_dir)
        (raw_dir / "created.json").write_text(json.dumps(created, indent=1))
        run_id = created["run"]["id"]
        follower = Follower(started)
        follower.post_s = follower_post_s
        deadline = started + cap_s
        answered: set[str] = set()
        interventions: list[Intervention] = []
        cut = False
        while not follower.closed and follower.status not in TERMINAL:
            if time.monotonic() >= deadline:
                cut = True
                break
            try:
                for kind, payload, eid in s.events(run_id, follower.cursor, idle_s=min(STREAM_IDLE_S, max(5, deadline - time.monotonic()))):
                    follower.apply(kind, payload, eid)
                    q = follower.question
                    if q and q.get("id") not in answered and follower.status == "waiting_input":
                        answered.add(q["id"])
                        reply = clarification_reply(task, q)
                        s.call("POST", f"/runs/{run_id}/answer", {"question_id": q["id"], "text": reply})
                        interventions.append(Intervention(utc=utcnow().isoformat(), kind="scripted_reply", text=f"{q.get('question', '')} -> {reply}"))
                    if follower.status == "waiting_approval":
                        follower.closed = True
                    if follower.closed or follower.status in TERMINAL or time.monotonic() >= deadline:
                        break
            except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ApiError):
                time.sleep(RECONNECT_PAUSE_S)
        snapshot = follower.answer if follower.answer is not None else (follower.visible_draft() if cut else None)
        snapshot_at = follower.answer_at or utcnow()
        if cut and follower.status not in TERMINAL:
            try:
                s.call("POST", f"/runs/{run_id}/cancel", {})
            except ApiError:
                pass
        end = utcnow()
        result = self._finish(task, system, run_id, follower, snapshot, snapshot_at, submit, end, cut, workdir, raw_dir, started)
        result.interventions = interventions
        return result

    def _finish(self, task: Task, system: SystemManifest, run_id: str, follower: Follower, answer: str | None,
                answer_at: datetime, submit: datetime, end: datetime, cut: bool, workdir: Path, raw_dir: Path, started: float) -> RawResult:
        s = self.session
        assert s is not None
        stored = {}
        try:
            stored = s.call("GET", f"/runs/{run_id}")
        except ApiError:
            pass
        (raw_dir / "run.json").write_text(json.dumps(stored, indent=1, default=str))
        with (raw_dir / "events.jsonl").open("w") as f:
            for e in follower.events:
                f.write(json.dumps(e) + "\n")
        artifacts = self._export(task, follower, workdir / "exports", raw_dir)
        if cut:
            state, reason = "timed_out", "ran to the cap; the visible draft was captured, then the run was cancelled"
        elif follower.status == "failed":
            state, reason = "product_error", follower.error or "the run failed"
        elif follower.status == "waiting_approval":
            state, reason = "completed", "the run parked on a change plan; graded as delivered"
        else:
            state, reason = "completed", follower.status
        final = render_final_message(answer, follower.citations) if answer else None
        return RawResult(submit, end, state, reason, final_message=final, final_message_utc=answer_at if final else None,
                         artifacts=artifacts, raw_dir=raw_dir, events=follower.events[-200:],
                         usage=usage_of(stored, follower, time.monotonic() - started, system.adapter_args.get("prices", {})))

    def _export(self, task: Task, follower: Follower, out: Path, raw_dir: Path) -> list[tuple[Path, datetime | None]]:
        s = self.session
        assert s is not None
        wanted = [r.kind for r in task.required_artifacts if r.kind in EXPORTABLE] or ["docx"]
        out.mkdir(parents=True, exist_ok=True)
        files: list[tuple[Path, datetime | None]] = []
        problems = []
        # The deliverable, not the research it drew on: a legal research memo
        # is graded as a file only when nothing else was filed.
        arts = list(follower.artifacts.values())
        for art in [a for a in arts if a.get("kind") != "memo"] or arts:
            for fmt in dict.fromkeys(wanted):
                try:
                    data, headers = s.download(f"/artifacts/{art['id']}/export?ordinal={art.get('ordinal', 1)}&format={fmt}")
                except ApiError as e:
                    problems.append(f"{art['id']} {fmt}: {e}")
                    continue
                name = _filename(headers.get("Content-Disposition", ""), f"{art.get('title') or art['id']}.{fmt}")
                path = out / name
                path.write_bytes(data)
                files.append((path, art.get("available")))
        if problems:
            (raw_dir / "export_problems.txt").write_text("\n".join(problems))
        return files

    # --- local-folder runs: the app's own run manager and device tools ---

    def _execute_local(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        a = system.adapter_args
        plugins = Path(a.get("plugins_dir", Path(__file__).resolve().parents[4] / "plugins/computer"))
        # The script runs from the app's folder, so every path it is given is
        # absolute; the runner gets back the raw_dir it passed in.
        raw = raw_dir.resolve()
        capture = raw / "local_capture.json"
        replies = raw / "clarifications.json"
        replies.write_text(json.dumps([c.model_dump() for c in task.clarifications]))
        submit = utcnow()
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="cueval-fixtures-") as fixtures:
            # A matter task runs through the app's own run manager too, so code
            # over the matter's spreadsheets runs on the device as it does for users.
            scope = (["--fixtures", fixtures, "--folder", task.scope.fixture_folder] if task.scope.fixture_folder
                     else ["--matter", task.scope.matter_id])
            cmd = ["node", "--experimental-strip-types", str(plugins / "scripts/eval-run.ts"),
                   "--goal-file", str(raw / "prompt.txt"), *scope,
                   "--effort", a.get("effort", "auto"), "--web", a.get("web", "auto"), "--cap-ms", str(cap_s * 1000), "--clarifications", str(replies), "--out", str(capture)]
            env = {**os.environ, "DECOVER_API_ORIGIN": a["api_origin"]}
            try:
                proc = subprocess.run(cmd, cwd=plugins, capture_output=True, text=True, timeout=cap_s + 300, env=env)
            except (OSError, subprocess.TimeoutExpired) as e:
                return RawResult(submit, utcnow(), "evaluator_invalid", f"eval-run.ts could not run: {e}", raw_dir=raw_dir)
            (raw_dir / "eval-run.log").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr)
        if not capture.exists():
            return RawResult(submit, utcnow(), "evaluator_invalid", f"eval-run.ts exited {proc.returncode} without a capture", raw_dir=raw_dir)
        cap = json.loads(capture.read_text())
        follower = Follower(started)
        follower.status = cap.get("status", "failed")
        follower.error = cap.get("error", "")
        follower.citations = cap.get("citations", [])
        follower.limitations = cap.get("limitations", [])
        follower.first_activity_s = cap.get("firstActivityMs", 0) / 1000 if cap.get("firstActivityMs") is not None else None
        follower.artifacts = {x["id"]: {**x, "available": utcnow()} for x in cap.get("artifacts", [])}
        cut = bool(cap.get("cut"))
        end = utcnow()
        return self._finish(task, system, cap["runId"], follower, cap.get("answer") or None, end, submit, end, cut, workdir, raw_dir, started)


def usage_of(stored: dict, follower: Follower, wall_s: float, prices: dict) -> dict:
    """Tokens and work from the run's own audit; cost only where every model used has a price."""
    run = (stored or {}).get("run") or {}
    cp = run.get("checkpoint") or {}
    audit = cp.get("modelAudit") or []
    tokens = {"prompt": 0, "completion": 0, "reasoning": 0}
    cost, priced = 0.0, bool(audit)
    for e in audit:
        u = e.get("usage") or {}
        for k in tokens:
            tokens[k] += int(u.get(k) or 0)
        p = prices.get(e.get("model_used") or e.get("model_requested") or "")
        if p:
            cost += (u.get("prompt") or 0) / 1e6 * p[0] + (u.get("completion") or 0) / 1e6 * p[1]
        else:
            priced = False
    by_origin: dict[str, int] = {}
    for c in follower.citations:
        by_origin[c.get("origin", "?")] = by_origin.get(c.get("origin", "?"), 0) + 1
    used = ((run.get("budget") or {}).get("used") or {}) if isinstance(run.get("budget"), dict) else {}
    return {
        "basis": "model audit tokens x list price; web search unmetered" if priced else "tokens only (a model had no price)",
        **({"cost_usd": round(cost, 4)} if priced else {}),
        "tokens": tokens, "model_calls": len(audit), "wall_seconds": round(wall_s, 1),
        "first_activity_s": round(follower.first_activity_s, 2) if follower.first_activity_s is not None else None,
        "post_s": round(follower.post_s, 2) if follower.post_s is not None else None,
        "searches": used.get("public_queries"), "sources_read": (used.get("documents_examined") or 0) + (used.get("pages_read") or 0),
        "effort": {k: follower.effort.get(k) for k in ("resolved", "escalatedFrom", "model", "modelEffortSent") if k in follower.effort},
        "citations_by_origin": by_origin, "limitations": follower.limitations, "budget_used": used,
        "models": sorted({e.get("model_used") or "" for e in audit}),
    }


def _filename(disposition: str, fallback: str) -> str:
    name = ""
    for part in disposition.split(";"):
        part = part.strip()
        if part.lower().startswith("filename*="):
            name = urllib.parse.unquote(part.split("''", 1)[-1])
            break
        if part.lower().startswith("filename="):
            name = part.split("=", 1)[1].strip('"')
    name = name or fallback
    return "".join(ch if ch not in '/\\:\0' else "-" for ch in name)[:180]
