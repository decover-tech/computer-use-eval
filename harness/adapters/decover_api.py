"""Decover Computer driven through its own HTTP API (stdlib only), on a local backend or a remote target.

Local: sign-in is the device grant approved with the dev identity header, which a backend accepts only
in local development; the adapter refuses any non-local origin for it. Remote (stage, prod; eval v2):
the device-login tokens a person approved with `cueval decover login` (harness/targets.py).

Surfaces (eval v2): `web` reproduces a run started from the web app's Computer switch: exactly the four
web client features and matter sources only (the server treats any plugin token as the desktop client,
computer_routes.py:159-192, so the eval narrows what it sends); `desktop` is the app with its device
features and local folders, local only until R-8. A run is started with the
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

import contextlib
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

from ..meter import get_meter
from ..models import Intervention, Pins, SystemManifest, Task
from ..pins import local_backend_commit
from ..targets import WEB_FEATURES, AuthError, RemoteAuth, get_target
from ..util import utcnow
from . import computer_cost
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
#: How often the run's usage is read to enforce its per-run cap.
USAGE_POLL_S = 30
#: Bounded retries when the server is busy (503 Retry-After, 429 too many active runs).
BUSY_RETRIES = 6
BUSY_WAIT_MAX_S = 60
BACKEND_REPO = Path(__file__).resolve().parents[4] / "backend"


class ApiError(RuntimeError):
    def __init__(self, status: int, detail: str, retry_after: str | None = None):
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail
        self.retry_after = retry_after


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
            raise ApiError(e.code, json.dumps(detail) if not isinstance(detail, str) else detail,
                           retry_after=e.headers.get("Retry-After") if e.headers else None) from None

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


class RemoteSession(Session):
    """A session on a remote target (stage, prod) with the eval's device-login tokens.

    Refreshing is RemoteAuth's job (once, under a lock, before expiry), so a 401 here is final.
    """

    def __init__(self, auth: RemoteAuth, client_version: str = "eval"):
        self.auth = auth
        self.origin = auth.origin
        self.identity = ""
        self.client = f"{CLIENT_ID}/{client_version}"
        self.api = f"{self.origin}/master/api/v1/plugins/computer"
        self.oauth = f"{self.origin}/master/api/v1/plugins/oauth"
        self.access, self.refresh_token, self.expires_at = "", "", 0.0

    def sign_in(self) -> None:
        self.auth.access_token()

    def renew(self) -> None:
        self.auth.access_token()

    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.auth.access_token()}", "X-Decover-Client": self.client}


def catalogue_pin(skills: dict) -> str:
    """Computer's skills catalogue as a pin: its version and each offered skill id@version (bootstrap.py)."""
    offered = ",".join(sorted(f"{o.get('id')}@{o.get('version')}" for o in skills.get("options") or []))
    return f"{skills.get('version', 'unknown')}: {offered}"


def open_session(system: SystemManifest, target: str) -> Session:
    """A signed-in session for ``system`` on ``target``: the eval's device-login tokens on stage/prod,
    the dev identity on a local backend. Raises RuntimeError with a plain reason when it cannot."""
    a = system.adapter_args
    if target in ("stage", "prod"):
        try:
            session: Session = RemoteSession(RemoteAuth(target, get_target(target)), a.get("client_version", "eval"))
            session.sign_in()
        except AuthError as e:
            raise RuntimeError(str(e)) from e
        return session
    session = Session(a["api_origin"], a.get("identity", DEV_IDENTITY), a.get("client_version", "eval"))
    try:
        session.sign_in()
    except Exception as e:
        raise RuntimeError(f"sign-in to {a['api_origin']} failed: {e}") from e
    return session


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

    @staticmethod
    def target(system: SystemManifest) -> str:
        a = system.adapter_args
        return a.get("target") or system.target or ("local" if is_local_origin(a.get("api_origin", "")) else "")

    @staticmethod
    def surface(system: SystemManifest) -> str:
        a = system.adapter_args
        return a.get("surface") or ("web" if system.surface_kind == "computer_web" else "desktop")

    def preflight(self, system: SystemManifest) -> list[str]:
        target = self.target(system)
        if target in ("stage", "prod"):
            problems = []
            if self.surface(system) == "desktop":
                problems.append("desktop runs are local only until R-8 (eval-run.ts signs in with the local dev identity)")
            try:
                RemoteAuth(target, get_target(target)).access_token()
            except AuthError as e:
                problems.append(str(e))
            return problems
        origin = system.adapter_args.get("api_origin", "")
        if not is_local_origin(origin):
            return [f"api_origin must be a local backend (got {origin!r})"]
        try:
            with urllib.request.urlopen(f"{origin.rstrip('/')}/health", timeout=10) as r:
                return [] if r.status == 200 else [f"{origin}/health answered {r.status}"]
        except Exception as e:
            return [f"{origin} is not answering: {type(e).__name__}"]

    def prepare(self, system: SystemManifest, interactive: bool = True) -> None:
        self.session = open_session(system, self.target(system))

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        if self.session is None:
            self.prepare(system)
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "prompt.txt").write_text(prompt)
        if self.surface(system) == "web" and task.scope and task.scope.fixture_folder:
            now = utcnow()
            return RawResult(now, now, "unsupported_capability", "web runs take matter sources only; local folders are desktop-only",
                             raw_dir=raw_dir)
        through_app = bool(system.adapter_args.get("matter_through_app")) and self.surface(system) == "desktop"
        if task.scope and (task.scope.fixture_folder or (task.scope.matter_id and through_app)):
            return self._execute_local(task, system, workdir, cap_s, raw_dir, prompt)
        return self._execute_api(task, system, workdir, cap_s, raw_dir, prompt)

    # --- API-driven runs: matter, web or neither ---

    def _body(self, task: Task, system: SystemManifest, prompt: str) -> dict:
        a = system.adapter_args
        return {"goal": prompt, "matter_id": task.scope.matter_id if task.scope else None, "sources": [],
                "client_features": self._body_features(system),
                "effort": a.get("effort", "auto"), "web": a.get("web", "auto"),
                **({"client_tz": a["client_tz"]} if a.get("client_tz") else {})}

    def _execute_api(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        s = self.session
        assert s is not None
        started = time.monotonic()
        submit = utcnow()
        deadline = started + cap_s  # the clock includes queueing behind a busy server (DESIGN section 5)
        try:
            created = self._create(self._body(task, system, prompt), deadline)
            follower_post_s = time.monotonic() - started
        except ApiError as e:
            end = utcnow()
            # 402: the account's quota (usage gate). 429/503 after bounded retries: the server stayed busy.
            state = "budget_exhausted" if e.status == 402 else "product_error"
            return RawResult(submit, end, state, f"run refused: {e}", raw_dir=raw_dir)
        (raw_dir / "created.json").write_text(json.dumps(created, indent=1))
        run_id = created["run"]["id"]
        follower = Follower(started)
        follower.post_s = follower_post_s
        answered: set[str] = set()
        interventions: list[Intervention] = []
        cut = over_cap = False
        cap_usd = self._cap(system)
        next_poll = started + USAGE_POLL_S
        last_usage: dict = {}
        try:
            while not follower.closed and follower.status not in TERMINAL:
                if time.monotonic() >= deadline:
                    cut = True
                    break
                if cap_usd is not None and time.monotonic() >= next_poll:
                    next_poll = time.monotonic() + USAGE_POLL_S
                    last_usage = self._usage(run_id) or last_usage
                    if last_usage and self._bound(last_usage, follower, system) >= cap_usd:
                        over_cap = True
                        break
                try:
                    idle = min(STREAM_IDLE_S, USAGE_POLL_S if cap_usd is not None else STREAM_IDLE_S, max(5, deadline - time.monotonic()))
                    for kind, payload, eid in s.events(run_id, follower.cursor, idle_s=idle):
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
                        if cap_usd is not None and time.monotonic() >= next_poll:
                            break  # read the usage before following further
                except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ApiError):
                    time.sleep(RECONNECT_PAUSE_S)
        except BaseException:  # interrupted or failed while following: stop the paid run before giving up
            with contextlib.suppress(ApiError, OSError, AuthError):
                s.call("POST", f"/runs/{run_id}/cancel", {})
            raise
        snapshot = follower.answer if follower.answer is not None else (follower.visible_draft() if cut or over_cap else None)
        snapshot_at = follower.answer_at or utcnow()
        if (cut or over_cap) and follower.status not in TERMINAL:
            try:
                s.call("POST", f"/runs/{run_id}/cancel", {})
            except ApiError:
                pass
        end = utcnow()
        result = self._finish(task, system, run_id, follower, snapshot, snapshot_at, submit, end, cut, workdir, raw_dir, started)
        result.interventions = interventions
        if over_cap:
            result.state = "budget_exhausted"
            result.reason = f"cancelled at the per-run cap (${cap_usd:.2f}); the visible draft was captured"
        if system.schema_version >= 3:
            self._v2_cost_and_pins(system, run_id, follower, result)
        return result

    # --- eval v2: busy retries, the per-run cap, cost from the usage route, pins ---

    def _create(self, body: dict, deadline: float) -> dict:
        s = self.session
        assert s is not None
        for attempt in range(BUSY_RETRIES + 1):
            try:
                return s.call("POST", "/runs", body)
            except ApiError as e:
                if e.status not in (429, 503) or attempt == BUSY_RETRIES:
                    raise
                try:
                    wait = float(e.retry_after) if e.retry_after else 5.0 * (attempt + 1)
                except ValueError:
                    wait = 5.0 * (attempt + 1)
                wait = min(wait, BUSY_WAIT_MAX_S)
                if time.monotonic() + wait >= deadline:
                    raise
                time.sleep(wait)
        raise AssertionError("unreachable")

    @staticmethod
    def _cap(system: SystemManifest) -> float | None:
        hold = get_meter().current_run()
        return hold.usd if hold is not None else system.budget_usd_per_run

    def _usage(self, run_id: str) -> dict:
        try:
            return self.session.call("GET", f"/runs/{run_id}/usage") or {}  # type: ignore[union-attr]
        except (ApiError, OSError):
            return {}

    @staticmethod
    def _bound(usage: dict, follower: "Follower", system: SystemManifest) -> float:
        """Spend so far at the dearest model the run uses or may use (seen in effort events, or expected)."""
        models = computer_cost.models_seen([follower.effort.get("model", "")], {}) | set(system.settings_expected.get("models", []))
        return computer_cost.cost(usage, models, get_meter().prices, bound=True)

    def _v2_cost_and_pins(self, system: SystemManifest, run_id: str, follower: "Follower", result: RawResult) -> None:
        """Cost from the usage route (tokens x writer-model price) and the pins of a v2 run."""
        s = self.session
        assert s is not None
        usage = self._usage(run_id)
        stored = json.loads((result.raw_dir / "run.json").read_text()) if result.raw_dir and (result.raw_dir / "run.json").exists() else {}
        models = computer_cost.models_seen([follower.effort.get("model", "")], stored)
        if result.raw_dir:
            (result.raw_dir / "usage.json").write_text(json.dumps(usage, indent=1))
        billed, uncosted = computer_cost.measured(stored)
        estimate = round(computer_cost.cost(usage, models, get_meter().prices, bound=False), 4) if usage else None
        # Both figures are kept so M6.4 can compare them; the ledger takes the measured one when complete.
        extra = {"usage_route": usage, "billed_usd": billed, "uncosted_calls": uncosted, "estimated_usd": estimate}
        searched = computer_cost.searches_usd(usage, get_meter().prices)
        if billed is not None and uncosted == 0 and not searched:
            result.usage = {**result.usage, **extra, "cost_usd": round(billed, 4), "cost_basis": "measured",
                            "basis": "computer usageTotals.costUsd (OpenRouter billed, every call costed)"}
        elif billed is not None and uncosted == 0:
            result.usage = {**result.usage, **extra, "cost_usd": round(billed + searched, 4), "cost_basis": "estimated",
                            "basis": f"computer usageTotals.costUsd (OpenRouter billed, measured) + {usage.get('searches')} "
                                     "Parallel searches at list price (estimated)"}
        elif estimate is not None:
            result.usage = {**result.usage, **extra, "cost_usd": estimate, "cost_basis": "estimated",
                            "basis": computer_cost.source(usage, models)
                            + (f"; {uncosted} calls billed without a figure" if uncosted else "")}
        else:
            result.usage = {**{k: v for k, v in result.usage.items() if k != "cost_usd"}, **extra, "cost_basis": "unknown",
                            "basis": "unknown: neither billed cost nor the usage route was available"}
        target = self.target(system)
        cfg = get_target(target) if target in ("local", "stage", "prod") else None
        catalogue = None
        try:
            boot = s.call("GET", "/bootstrap?protocol=1&features=" + ",".join(self._body_features(system)))
            catalogue = catalogue_pin(boot.get("skills") or {})
            skills = s.call("GET", f"{s.origin}/master/api/v1/skills")
        except (ApiError, OSError, AuthError):
            skills = {}
        result.pins = Pins(
            origin=s.origin, backend_commit=local_backend_commit(BACKEND_REPO) if target == "local" else "unknown",
            skills_catalog_version=(skills or {}).get("version"), computer_skills_catalogue=catalogue,
            index_type=cfg.index_type if cfg else None, effort=system.adapter_args.get("effort", "auto"),
            effort_observed=follower.effort.get("resolved") or ((stored.get("run") or {}).get("resolvedEffort")),
            skill_used=system.adapter_args.get("skill"),
            client_features=self._body_features(system), model_routing=sorted(models),
            adapter_version=system.adapter_version)

    def _body_features(self, system: SystemManifest) -> list[str]:
        return list(WEB_FEATURES) if self.surface(system) == "web" else list(system.adapter_args.get("client_features", CLIENT_FEATURES))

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
        result = self._finish(task, system, cap["runId"], follower, cap.get("answer") or None, end, submit, end, cut, workdir, raw_dir, started)
        if system.schema_version >= 3:
            # eval-run.ts reports the run id only when it ends, so this path is capped by time, not mid-run by cost.
            self._v2_cost_and_pins(system, cap["runId"], follower, result)
        return result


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
