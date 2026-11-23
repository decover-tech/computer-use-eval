"""Replit Agent through Replit's official MCP server: the ``replit-agent`` system (decover-eval PLAN M2.5, LC-3).

A run is ``create_app_from_prompt`` with the task prompt and an ``app_stack`` chosen from the task's deliverable,
a bounded wait for Agent to finish, ``publish_app``, ``get_publish_status`` until the app is live, and a capture
of the published page: its HTML is kept in ``raw/`` and becomes the ``site.html`` artifact, and the final message
lists its URL. A person signs in once (``harness/mcp_oauth.py``).

Replit documents no build-status tool (LC-3), so completion is read by polling at a bounded interval:
``ask_question`` with a fixed neutral question (the PLAN's fallback, the default) or ``get_publish_status``; the
method is recorded in ``usage``. The status fields read (``status`` / ``appStatus`` = ``ready``,
``published`` + ``url``) are the offline fake's names until a live run proves Replit's own; every reply is kept
in ``raw/calls.jsonl`` for that. At the poll budget or the cap the run stops as ``timed_out`` (Replit offers no
cancel tool).

MCP takes no uploads and returns no files. A task with inputs never starts (``unsupported_capability``,
"operator step needed", before any credit is spent); a task whose deliverable is a file is built, published
and captured, then marked ``unsupported_capability`` naming the app the operator exports it from (M2.7).
Agent spends the account's Replit credits, which the server does not report: ``cost_basis: credits``, amount
unknown. The helpers below the adapter are shared with the Perplexity Computer probe.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..mcp_client import AuthRequired, CapReached, McpClient, McpError, McpRun, ToolFailed, http_request
from ..mcp_oauth import LOGIN_HINT, McpAuth
from ..models import Pins, SystemManifest, Task
from ..targets import AuthError
from ..util import iso, utcnow
from .base import Adapter, RawResult

#: The first deliverable picks the stack (the 9 documented stacks; every Deliverable value is mapped).
DELIVERABLE_STACKS = {"html": "react_website", "site": "react_website", "app": "react_website", "docx": "document",
                      "text": "document", "pptx": "slides", "xlsx": "spreadsheet", "notebook": "data_visualization"}
#: For a task that names files but no deliverable.
ARTIFACT_STACKS = {"html": "react_website", "docx": "document", "pdf": "document", "pptx": "slides", "xlsx": "spreadsheet",
                   "csv": "spreadsheet", "ipynb": "data_visualization"}
DEFAULT_STACK = "document"  # a task naming neither asks for a written answer
#: Deliverables that are files MCP cannot hand back; artifact kinds other than these are files too.
FILE_DELIVERABLES = ("docx", "pptx", "xlsx", "notebook")
PAGE_KINDS = ("html", "any")  # covered by the captured published page
STATUS_QUESTION = "What is the current status of this app? Is Agent still working on it, or is it finished?"
#: Completion method → the status field it is read from (the fake's names until a live run, LC-3).
STATUS_FIELDS = {"ask_question": "status", "get_publish_status": "appStatus"}
READY = ("ready",)
PAGE_MAX_BYTES = 5_000_000
OUT_OF_CREDITS = ("quota", "credit", "insufficient")


def choose_stack(task: Task) -> tuple[str, str]:
    """The ``app_stack`` for a task and why it was chosen."""
    if task.deliverable:
        return DELIVERABLE_STACKS[task.deliverable[0]], f"deliverable {task.deliverable[0]}"
    for artifact in task.required_artifacts:
        if artifact.kind in ARTIFACT_STACKS:
            return ARTIFACT_STACKS[artifact.kind], f"required artifact {artifact.kind}"
    return DEFAULT_STACK, "no deliverable named: a written answer"


def files_needed(task: Task) -> list[str]:
    """The file deliverables MCP cannot return (the operator exports them)."""
    kinds = {d for d in task.deliverable if d in FILE_DELIVERABLES} | {a.kind for a in task.required_artifacts if a.kind not in PAGE_KINDS}
    return sorted(kinds)


def inputs_needed(task: Task) -> list[str]:
    """What the task hands over that the MCP adapters do not send: files, a matter, a local folder, a connector."""
    needed = [f.name for f in task.data_sources.files] + [f.name for f in (task.packet.files if task.packet else [])]
    if (task.scope and task.scope.matter_id) or task.matter_scale:
        needed.append("a matter")
    if task.scope and task.scope.fixture_folder:
        needed.append("a local folder")
    if task.connector:
        needed.append(f"the {task.connector.kind} connector")
    return needed


def mcp_preflight(system: SystemManifest) -> list[str]:
    url = system.adapter_args.get("server_url")
    if not url:
        return ["adapter_args.server_url is not set"]
    if not McpAuth(system.id, url).signed_in():
        return [f"not signed in to {url}: a person signs in once (`{LOGIN_HINT.format(name=system.id)}`)"]
    return []


def open_run(system: SystemManifest, cap_s: float, raw_dir: Path) -> McpRun:
    """A capped run against the system's MCP server, signed in with its stored token."""
    a = system.adapter_args
    call_timeout = float(a.get("call_timeout_s", 120))
    auth = McpAuth(system.id, a["server_url"], client_id=a.get("oauth_client_id"))
    client = McpClient(a["server_url"], auth.access_token, timeout=call_timeout)
    return McpRun(client, cap_s, raw_dir, call_timeout_s=call_timeout, capture_timeout_s=float(a.get("capture_timeout_s", 60)))


def stopped(e: Exception, system: SystemManifest) -> tuple[str, str]:
    """The terminal state and reason of a run that stopped on ``e``."""
    if isinstance(e, CapReached):
        return "timed_out", str(e)
    if isinstance(e, AuthRequired):
        return "evaluator_invalid", f"{e}: a person signs in again (`{LOGIN_HINT.format(name=system.id)}`)"
    if isinstance(e, AuthError):
        return "evaluator_invalid", str(e)
    text = str(e)[:500]
    if isinstance(e, ToolFailed) and any(k in text.lower() for k in OUT_OF_CREDITS):
        return "budget_exhausted", text
    return "product_error", text


def run_usage(run: McpRun) -> dict:
    """What every MCP run records about the connection itself."""
    era = run.client.era
    return {"protocol": f"{era} {run.client.version}" if era else None, "server_info": run.client.server_info,
            "wall_seconds": round(run.elapsed(), 1)}


def run_pins(system: SystemManifest, app_version: str, routing: list[str], effort: str | None = None) -> Pins:
    plan = system.tier_plan if system.tier_plan != "unknown" else None
    return Pins(app_version=app_version, plan=plan, model_routing=routing, effort=effort, adapter_version=system.adapter_version)


def _published(status: dict) -> bool:
    return status.get("published") is True and bool(status.get("url"))


def capture_page(url: str, workdir: Path, raw_dir: Path, a: dict) -> tuple[Path | None, str]:
    """Save the published page: its bytes and fetch record in ``raw/``, ``site.html`` as the artifact.

    Returns the artifact (None when the page could not be had) and a note: why not, or that it was cut short.
    Fetched without the MCP token: the page is public.
    """
    limit = int(a.get("page_max_bytes", PAGE_MAX_BYTES))
    try:
        reply = http_request("GET", url, headers={"Accept": "text/html"}, timeout=float(a.get("page_timeout_s", 30)), max_bytes=limit)
    except McpError as e:
        return None, f"the published page could not be fetched: {e}"
    if reply.status == 200:  # an error page is not the app: only its status is recorded
        (raw_dir / "published.html").write_bytes(reply.body)
    (raw_dir / "published.json").write_text(json.dumps({
        "url": url, "status": reply.status, "content_type": reply.headers.get("content-type"), "bytes": len(reply.body),
        "truncated": reply.truncated, "fetched_utc": iso(utcnow())}, indent=1))
    if reply.status != 200:
        return None, f"the published page answered HTTP {reply.status}"
    out = workdir / "exports"
    out.mkdir(parents=True, exist_ok=True)
    (out / "site.html").write_bytes(reply.body)
    return out / "site.html", f"the published page was cut at {limit} bytes" if reply.truncated else ""


class ReplitMcpAdapter(Adapter):
    name = "replit_mcp"
    spend = None  # Agent spends the account's Replit credits, outside the meter
    external_cost = True  # recorded after the run; the amount is unknown (the server reports no credits)

    def preflight(self, system: SystemManifest) -> list[str]:
        problems = mcp_preflight(system)
        method = system.adapter_args.get("completion_method", "ask_question")
        if method not in STATUS_FIELDS:
            problems.append(f"completion_method {method!r} is not one of {', '.join(STATUS_FIELDS)}")
        return problems

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "prompt.txt").write_text(prompt)
        submit = utcnow()
        needed = inputs_needed(task)
        if needed:
            return RawResult(submit, utcnow(), "unsupported_capability",
                             f"operator step needed: Replit MCP takes no uploads; give Agent {', '.join(needed)} (operator pack, M2.7)",
                             raw_dir=raw_dir)
        a = system.adapter_args
        stack, why = choose_stack(task)
        usage = {"cost_basis": "credits", "credits": None, "basis": "Replit account credits; the MCP server reports none",
                 "app_stack": stack, "app_stack_from": why, "completion_method": a.get("completion_method", "ask_question"),
                 "build_polls": 0, "publish_polls": 0, "repl_id": None, "published_url": None}
        run = open_run(system, cap_s, raw_dir)
        state, reason, url = "completed", "", None
        try:
            url = self._build_and_publish(run, prompt, stack, a, usage)
        except (CapReached, AuthError, McpError, ToolFailed) as e:
            state, reason = stopped(e, system)
        finally:
            run.client.close()
        artifacts, deviations, final, captured_at = [], [], None, None
        if url:
            page, note = capture_page(url, workdir, raw_dir, a)
            captured_at = utcnow()
            final = f"Published app: {url}\n"
            if page is None:
                state, reason = "product_error", note
            else:
                artifacts.append((page, captured_at))
                if note:
                    deviations.append(note)
        files = files_needed(task)
        if state == "completed" and files:
            state, reason = "unsupported_capability", (f"operator step needed: export {', '.join(files)} from Replit app "
                                                       f"{usage['repl_id']} (MCP returns no files); the published page was captured")
        return RawResult(submit, utcnow(), state, reason, final_message=final, final_message_utc=captured_at, artifacts=artifacts,
                         raw_dir=raw_dir, events=run.events[-200:], usage=usage | run_usage(run), deviations=deviations,
                         pins=run_pins(system, "replit-mcp", []))

    @staticmethod
    def _build_and_publish(run: McpRun, prompt: str, stack: str, a: dict, usage: dict) -> str:
        """Create the app, wait for Agent, publish, wait for the deployment; the public URL."""
        created = run.call("create_app_from_prompt", {"appDescription": prompt, "app_stack": stack})
        repl = created.get("replId")
        if not repl:
            raise McpError("create_app_from_prompt answered without a replId")
        usage["repl_id"] = repl
        method = usage["completion_method"]
        field = STATUS_FIELDS[method]
        args = {"replId": repl, "question": STATUS_QUESTION} if method == "ask_question" else {"replId": repl}
        interval, max_polls = float(a.get("poll_interval_s", 30)), int(a.get("max_polls", 120))
        _, usage["build_polls"], ready = run.poll(method, args, lambda p: p.get(field) in READY, interval_s=interval, max_polls=max_polls)
        if not ready:
            raise CapReached(f"Agent was still building app {repl} after {max_polls} status polls")
        run.call("publish_app", {"replId": repl})
        status, usage["publish_polls"], live = run.poll("get_publish_status", {"replId": repl}, _published,
                                                        interval_s=interval, max_polls=max_polls)
        if not live:
            raise CapReached(f"app {repl} was not published after {max_polls} status polls")
        usage["published_url"] = str(status["url"])
        return usage["published_url"]
