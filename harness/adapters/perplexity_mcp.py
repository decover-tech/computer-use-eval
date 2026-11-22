"""Perplexity Computer through Perplexity's official Computer MCP server: the M2.5b probe ``perplexity-computer-mcp``.

One ``call_perplexity_computer`` with the task prompt and a mode (never a model with it: the server refuses the
pair). Computer keeps working after the call's synchronous wait (about two minutes), which then ends in a
``timeout`` event, so ``read_thread`` is polled at a bounded interval until ``web_state.task_status`` leaves
``working``. The final message is the answer followed by the thread's sources, numbered. Files the thread
produced are listed, and each is downloaded through ``create_asset_download`` (a short-lived link, fetched
without the MCP token and never recorded) as an artifact. Every read is kept with the time it was seen, so at the
cap the last read before it is the visible draft, demonstrably there by the cutoff, and the task is cancelled
(DESIGN section 5, step 5).

Uploads (``create_attachment_upload``) are not driven: a task with inputs is ``unsupported_capability`` before
anything is sent. The answer is the last ``## Assistant`` section of the transcript (the offline fake's shape,
to be confirmed live). Credits are the account's (``cost_basis: credits``, amount unknown). The label stays
"App (MCP)" and D-05 (operator) stands until the owner's CP1 decision.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from ..mcp_client import CapReached, McpError, McpRun, ToolFailed, http_request
from ..models import SystemManifest, Task
from ..targets import AuthError
from ..util import sha256_bytes, utcnow
from .base import Adapter, RawResult
from .replit_mcp import inputs_needed, mcp_preflight, open_run, run_pins, run_usage, stopped

COMPUTER_MODES = ("light", "standard", "high", "ultra")
ASSET_MAX_BYTES = 50_000_000
MAX_ASSETS = 50
MAX_ASSET_PAGES = 10


def assistant_text(transcript: str) -> str:
    """The last assistant turn of a ``read_thread`` transcript."""
    _, heading, answer = transcript.rpartition("## Assistant")
    return (answer if heading else transcript).strip()


def unique_sources(sources: Iterable[object]) -> list[dict]:
    """Sources with a URL, first mention first."""
    seen: set[str] = set()
    out = []
    for s in sources:
        if isinstance(s, dict) and s.get("url") and s["url"] not in seen:
            seen.add(s["url"])
            out.append(s)
    return out


def render(answer: str, sources: list[dict]) -> str | None:
    """The answer and its sources, numbered, as the thread lists them; None when there is no answer."""
    if not answer.strip():
        return None
    if not sources:
        return answer
    listed = "\n".join(f"{n}. [{s.get('title') or s['url']}]({s['url']})" for n, s in enumerate(sources, 1))
    return f"{answer.rstrip()}\n\n## Sources\n{listed}\n"


def safe_name(name: object, taken: set[str], fallback: str) -> str:
    """A vendor-chosen file name made safe for the exports folder and unique within it."""
    base = re.sub(r"[^\w.\- ]+", "_", Path(str(name or "")).name).strip(" .")[:120] or fallback
    candidate, n = base, 1
    while candidate in taken:
        n += 1
        candidate = f"{n}-{base}"
    taken.add(candidate)
    return candidate


def _available(asset: dict) -> datetime:
    """When the file existed: the server's ``created_at`` (Unix seconds), else now."""
    created = asset.get("created_at")
    if isinstance(created, (int, float)) and not isinstance(created, bool):
        return datetime.fromtimestamp(created, tz=timezone.utc)
    return utcnow()


@dataclass
class _Thread:
    """What the probe last saw of its Computer thread, and when (the cutoff grades only what was seen in time)."""
    thread_id: str | None = None
    status: str = "working"  # documented task_status values: working, completed, cancelled
    answer: str = ""
    sources: list[dict] = field(default_factory=list)
    seen_at: datetime | None = None
    reads: int = 0
    cancelled: bool = False

    def saw(self, status: str, answer: str, sources: Iterable[object]) -> None:
        self.status, self.answer, self.sources, self.seen_at = status, answer, unique_sources(sources), utcnow()

    def read(self, state: dict) -> bool:
        """Keep a ``read_thread`` reply (at the cap the last one is the visible draft); True once Computer stopped working."""
        web = state.get("web_state") or {}
        self.reads += 1
        self.saw(str(web.get("task_status") or self.status), assistant_text(str(state.get("text") or "")),
                 (s for step in web.get("steps") or [] for s in step.get("sources") or []))
        return self.status != "working"


class PerplexityComputerMcpAdapter(Adapter):
    name = "perplexity_mcp"
    spend = None  # Computer spends the account's Perplexity credits, outside the meter
    external_cost = True  # recorded after the run; the amount is unknown (the server reports no credits)

    def preflight(self, system: SystemManifest) -> list[str]:
        problems = mcp_preflight(system)
        a = system.adapter_args
        if a.get("mode", "standard") not in COMPUTER_MODES:
            problems.append(f"mode {a.get('mode')!r} is not one of {', '.join(COMPUTER_MODES)}")
        if "model" in a:
            problems.append("adapter_args.model is not sent: Computer takes a mode or a model, and this probe sends the mode")
        return problems

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "prompt.txt").write_text(prompt)
        submit = utcnow()
        needed = inputs_needed(task)
        if needed:
            return RawResult(submit, utcnow(), "unsupported_capability",
                             f"operator step needed: attach {', '.join(needed)} (this probe sends no uploads)", raw_dir=raw_dir)
        a = system.adapter_args
        mode = a.get("mode", "standard")
        run = open_run(system, cap_s, raw_dir)
        thread, route, artifacts = _Thread(), {}, []
        try:
            route = self._route(run, mode)
            state, reason = self._work(run, prompt, mode, a, thread)
            if thread.thread_id:
                artifacts = self._assets(run, thread.thread_id, workdir, raw_dir, a)
        except (CapReached, AuthError, McpError, ToolFailed) as e:
            state, reason = stopped(e, system)
        finally:
            run.client.close()
        end = utcnow()
        final = render(thread.answer, thread.sources)
        usage = {"cost_basis": "credits", "credits": None, "basis": "Perplexity account credits; the MCP server reports none",
                 "mode": mode, "mode_routes_to": route, "thread_id": thread.thread_id, "task_status": thread.status,
                 "reads": thread.reads, "cancelled_at_cap": thread.cancelled, "sources": len(thread.sources),
                 "assets": len(artifacts)}
        routing = [str(route["model"])] if route.get("model") else []
        return RawResult(submit, end, state, reason, final_message=final, final_message_utc=thread.seen_at if final else None,
                         artifacts=artifacts, raw_dir=raw_dir, events=run.events[-200:], usage=usage | run_usage(run),
                         pins=run_pins(system, "perplexity-computer-mcp", routing, effort=f"mode {mode}"))

    @staticmethod
    def _route(run: McpRun, mode: str) -> dict:
        """The model and effort the mode runs on, as ``models_list`` reports it ({} when it does not say)."""
        try:
            listed = run.call("models_list", {})
        except ToolFailed:
            return {}
        return next((m for m in listed.get("modes") or [] if isinstance(m, dict) and m.get("mode") == mode), {})

    def _work(self, run: McpRun, prompt: str, mode: str, a: dict, t: _Thread) -> tuple[str, str]:
        """Start the task and wait for it; at the cap keep the last read (the visible draft) and cancel. The state and reason."""
        first = run.call("call_perplexity_computer", {"message": prompt, "mode": mode})
        t.thread_id = first.get("thread_id")
        if first.get("event") == "complete":
            t.saw(str(first.get("task_status") or "completed"), str(first.get("text") or ""), first.get("sources") or [])
        elif not t.thread_id:
            raise McpError("call_perplexity_computer answered without a thread_id")
        else:
            try:
                _, _, done = run.poll("read_thread", {"thread_id": t.thread_id}, t.read,
                                      interval_s=float(a.get("poll_interval_s", 15)), max_polls=int(a.get("max_polls", 240)))
                if not done:
                    raise CapReached(f"Computer was still working after {t.reads} reads")
            except CapReached as e:
                self._cancel(run, t)
                return "timed_out", f"{e}; the last read (the visible draft) was kept and the task cancelled"
        if t.status == "cancelled":
            return "product_error", "the task was cancelled before it finished"
        return "completed", "" if t.status == "completed" else f"Computer stopped with task_status {t.status!r}"

    @staticmethod
    def _cancel(run: McpRun, t: _Thread) -> None:
        """Best effort: stop Computer spending credits past the cap."""
        try:
            run.call("cancel_task", {"thread_id": t.thread_id}, capture=True)
            t.cancelled = True
        except (McpError, ToolFailed):
            pass

    @staticmethod
    def _assets(run: McpRun, thread_id: str, workdir: Path, raw_dir: Path, a: dict) -> list[tuple[Path, datetime]]:
        """Download the files the thread produced (bounded count and size) as artifacts; ``raw/assets.json`` records each."""
        listed, record, artifacts = [], [], []
        try:
            cursor = None
            for _ in range(MAX_ASSET_PAGES):
                page = run.call("list_thread_assets", {"thread_id": thread_id, **({"cursor": cursor} if cursor else {})}, capture=True)
                listed += [x for x in page.get("assets") or [] if isinstance(x, dict) and x.get("asset_id")]
                cursor = page.get("next_cursor")
                if not cursor:
                    break
        except (McpError, ToolFailed) as e:
            record.append({"problem": f"assets could not be listed: {str(e)[:300]}"})
        out, taken = workdir / "exports", set()
        limit = int(a.get("asset_max_bytes", ASSET_MAX_BYTES))
        for asset in listed[:MAX_ASSETS]:
            entry = {k: asset.get(k) for k in ("asset_id", "filename", "mime_type", "size_bytes", "created_at")}
            try:
                link = run.call("create_asset_download", {"thread_id": thread_id, "asset_id": asset["asset_id"]}, capture=True,
                                hide=("url",))
                reply = http_request("GET", str(link.get("url") or ""), timeout=float(a.get("download_timeout_s", 60)), max_bytes=limit)
            except (McpError, ToolFailed) as e:
                record.append({**entry, "problem": str(e)[:300]})
                continue
            if reply.status != 200 or reply.truncated:
                record.append({**entry, "problem": f"HTTP {reply.status}" if reply.status != 200 else f"larger than {limit} bytes"})
                continue
            out.mkdir(parents=True, exist_ok=True)
            path = out / safe_name(asset.get("filename"), taken, str(asset["asset_id"]))
            path.write_bytes(reply.body)
            artifacts.append((path, _available(asset)))
            record.append({**entry, "saved_as": path.name, "bytes": len(reply.body), "sha256": sha256_bytes(reply.body)})
        (raw_dir / "assets.json").write_text(json.dumps(record, indent=1))
        return artifacts
