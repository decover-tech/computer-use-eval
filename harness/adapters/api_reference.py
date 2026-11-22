"""Frontier models answering through their own APIs, as reference systems.

These are not the products. "Claude" here is Opus 5.5 on the Anthropic API with
its server-side web search and web fetch; "Perplexity" is Sonar Deep Research
through OpenRouter; "GPT" is GPT-5.6 Sol on the OpenAI Responses API with its
web search tool. Each is its own system id and display name saying so
(DESIGN.md section 4: one configuration is never presented as another).

They get the task prompt and today's date, nothing else: no private matter, no
local folder, no files. A task that needs those is recorded as
unsupported_capability, so client documents never leave the firm. They write
text, not files: a task that requires a file is graded on the text and its file
checks fail, which the comparison report states.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from ..meter import BudgetExceeded, get_meter
from ..models import SystemManifest, Task
from ..util import utcnow
from .base import Adapter, RawResult

#: OpenAI list prices, USD per million tokens in and out.
OPENAI_PRICES = {"gpt-5.6-sol": (4.0, 20.0)}
#: Anthropic list prices, USD: per million tokens in and out, per web search.
CLAUDE_PRICES = {"claude-opus-5-5": (4.0, 20.0)}
SEARCH_PRICE = 0.01
MAX_PAUSES = 12


class _Spend:
    """What this run's metered calls cost, so a v2 run record states the same figure as the ledger."""

    def __init__(self) -> None:
        self.usd, self.bases = 0.0, set()

    def usage(self, system: SystemManifest) -> dict:
        if system.schema_version < 3:
            return {}
        basis = "measured" if self.bases == {"measured"} else ("estimated" if self.bases else "unknown")
        return {"cost_usd": round(self.usd, 4), "cost_basis": basis, "basis": "meter: provider usage x config/prices.yaml"}


def _post(api: str, model: str, system: SystemManifest, body: dict, timeout: float, spend: _Spend,
          extra_headers: dict | None = None) -> dict:
    """One metered call for this reference system. Runs inside the run's budget (``meter.run``):
    server-side search and fetch make a single call's cost unknowable in advance."""
    m = get_meter().call(api, model, body, purpose="system_run", timeout=timeout, extra_headers=extra_headers, system_id=system.id)
    spend.usd += m.cost.usd or 0.0
    spend.bases.add(m.cost.basis)
    return m.response


def _budget_stop(e: BudgetExceeded) -> tuple[str, str]:
    return "budget_exhausted", str(e)[:300]


def _today(system: SystemManifest) -> str:
    zone = system.adapter_args.get("client_tz") or "UTC"
    day = datetime.now(ZoneInfo(zone))
    return f"Today is {day:%A}, {day.day} {day:%B %Y} ({zone})."


def _private(task: Task) -> bool:
    return bool(task.scope and (task.scope.matter_id or task.scope.fixture_folder))


def _unsupported(raw_dir: Path) -> RawResult:
    now = utcnow()
    return RawResult(now, now, "unsupported_capability",
                     "the task needs a private matter or local files, which are not sent to other tools",
                     raw_dir=raw_dir)


def render(answer: str, urls: list[str]) -> str:
    """The answer and its numbered sources, as the product lists them."""
    if not urls:
        return answer
    return answer.rstrip() + "\n\n## Sources\n" + "\n".join(f"- [{n}] {u}" for n, u in enumerate(urls, 1)) + "\n"


class ClaudeApiAdapter(Adapter):
    """Opus 5.5 with web search and web fetch, resuming each paused server-tool turn."""

    name = "claude_api"
    spend = "api_reference"

    def spend_key(self, system: SystemManifest) -> str | None:
        return "ANTHROPIC_API_KEY"

    def preflight(self, system: SystemManifest) -> list[str]:
        return [] if os.environ.get("ANTHROPIC_API_KEY") else ["ANTHROPIC_API_KEY is not set"]

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        if _private(task):
            return _unsupported(raw_dir)
        a = system.adapter_args
        model = a.get("model", "claude-opus-5-5")
        body = {
            "model": model,
            "max_tokens": int(a.get("max_tokens", 32000)),
            "system": _today(system) + " Cite the sources you rely on, with their links.",
            "output_config": {"effort": a.get("effort", "high")},
            "tools": [
                {"type": "web_search_20260209", "name": "web_search", "max_uses": int(a.get("max_searches", 20))},
                {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": int(a.get("max_fetches", 20))},
            ],
            "messages": [{"role": "user", "content": prompt}],
            # Long research fetches many pages; as the Claude app does, the API
            # summarises earlier context rather than overflowing the window.
            "context_management": {"edits": [{"type": "compact_20260112", "trigger": {
                "type": "input_tokens", "value": int(a.get("compact_at", 300_000))}}]},
        }
        submit, started = utcnow(), time.monotonic()
        spend = _Spend()
        content: list = []
        usage = {"input": 0, "output": 0, "cache_read": 0, "searches": 0, "fetches": 0}
        state, reason, stop = "completed", "", ""
        try:
            for _ in range(MAX_PAUSES):
                left = cap_s - (time.monotonic() - started)
                if left <= 0:
                    state, reason = "timed_out", "the cap ran out between turns"
                    break
                resp = _post("anthropic.messages", model, system, body, left, spend, {"anthropic-beta": "compact-2026-01-12"})
                (raw_dir / f"response_{len(list(raw_dir.glob('response_*.json')))}.json").write_text(json.dumps(resp))
                content += resp.get("content") or []
                u = resp.get("usage") or {}
                usage["input"] += int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0)
                usage["cache_read"] += int(u.get("cache_read_input_tokens") or 0)
                usage["output"] += int(u.get("output_tokens") or 0)
                tools = u.get("server_tool_use") or {}
                usage["searches"] += int(tools.get("web_search_requests") or 0)
                usage["fetches"] += int(tools.get("web_fetch_requests") or 0)
                stop = resp.get("stop_reason") or ""
                if stop != "pause_turn":
                    break
                # A paused server-tool turn resumes from the content it returned.
                body["messages"] = [body["messages"][0], {"role": "assistant", "content": content}]
            if stop == "refusal":
                state, reason = "product_error", "the model declined"
        except BudgetExceeded as e:
            state, reason = _budget_stop(e)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            state, reason = ("timed_out" if isinstance(e, TimeoutError) else "product_error"), str(e)[:300]
        urls: list[str] = []
        parts: list[str] = []
        for block in content:
            if block.get("type") != "text":
                continue
            marks = []
            for c in block.get("citations") or []:
                url = c.get("url")
                if url:
                    if url not in urls:
                        urls.append(url)
                    marks.append(urls.index(url) + 1)
            parts.append(block.get("text", "") + "".join(f" [{n}]" for n in dict.fromkeys(marks)))
        answer = "".join(parts).strip()
        if not urls and not re.search(r"https?://", answer):
            # With the dynamic-filtering web tools the text may carry no
            # citation blocks: list the pages it read, as the app shows them.
            for block in content:
                if block.get("type") == "web_fetch_tool_result":
                    url = (block.get("content") or {}).get("url")
                    if url and url not in urls:
                        urls.append(url)
        p_in, p_out = CLAUDE_PRICES.get(model, (0.0, 0.0))
        cost = (usage["input"] * p_in + usage["cache_read"] * p_in * 0.05 + usage["output"] * p_out) / 1e6 + usage["searches"] * SEARCH_PRICE
        end = utcnow()
        return RawResult(
            submit, end, state if answer or state != "completed" else "product_error", reason or ("" if answer else "no answer text"),
            final_message=render(answer, urls) if answer else None, final_message_utc=end if answer else None,
            raw_dir=raw_dir,
            usage={"basis": "API usage x Anthropic list price", "cost_usd": round(cost, 4),
                   "tokens": {"prompt": usage["input"] + usage["cache_read"], "completion": usage["output"], "reasoning": 0},
                   "searches": usage["searches"], "sources_read": usage["fetches"],
                   "wall_seconds": round(time.monotonic() - started, 1), "models": [model], **spend.usage(system)},
        )


class OpenRouterResearchAdapter(Adapter):
    """A search-native research model through OpenRouter (Perplexity Sonar Deep Research)."""

    name = "openrouter_research"
    spend = "api_reference"

    def spend_key(self, system: SystemManifest) -> str | None:
        return "OPENROUTER_API_KEY"

    def preflight(self, system: SystemManifest) -> list[str]:
        return [] if os.environ.get("OPENROUTER_API_KEY") else ["OPENROUTER_API_KEY is not set"]

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        if _private(task):
            return _unsupported(raw_dir)
        a = system.adapter_args
        model = a.get("model", "perplexity/sonar-deep-research")
        body = {
            "model": model,
            "messages": [{"role": "system", "content": _today(system)}, {"role": "user", "content": prompt}],
            "usage": {"include": True},
            **({"reasoning": {"effort": a["effort"]}} if a.get("effort") else {}),
        }
        submit, started = utcnow(), time.monotonic()
        spend = _Spend()
        state, reason, resp = "completed", "", {}
        try:
            resp = _post("openrouter.chat", model, system, body, cap_s, spend)
            (raw_dir / "response.json").write_text(json.dumps(resp))
        except BudgetExceeded as e:
            state, reason = _budget_stop(e)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            state, reason = ("timed_out" if isinstance(e, TimeoutError) else "product_error"), str(e)[:300]
        message = ((resp.get("choices") or [{}])[0].get("message") or {})
        answer = re.sub(r"(?s)<think>.*?</think>", "", str(message.get("content") or "")).strip()
        urls = [u for u in resp.get("citations") or [] if isinstance(u, str)]
        for note in message.get("annotations") or []:
            url = ((note or {}).get("url_citation") or {}).get("url")
            if url and url not in urls:
                urls.append(url)
        u = resp.get("usage") or {}
        end = utcnow()
        return RawResult(
            submit, end, state if answer or state != "completed" else "product_error", reason or ("" if answer else "no answer text"),
            final_message=render(answer, urls) if answer else None, final_message_utc=end if answer else None,
            raw_dir=raw_dir,
            usage={"basis": "OpenRouter reported cost", **({"cost_usd": round(float(u["cost"]), 4)} if u.get("cost") is not None else {}),
                   "tokens": {"prompt": int(u.get("prompt_tokens") or 0), "completion": int(u.get("completion_tokens") or 0),
                              "reasoning": int((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)},
                   "searches": int(u.get("num_search_queries") or 0) or None,
                   "wall_seconds": round(time.monotonic() - started, 1), "models": [model], **spend.usage(system)},
        )


class OpenAIResponsesAdapter(Adapter):
    """GPT on the Responses API with its web search tool, at high reasoning effort."""

    name = "openai_responses"
    spend = "api_reference"

    def spend_key(self, system: SystemManifest) -> str | None:
        return "OPENAI_API_KEY"

    def preflight(self, system: SystemManifest) -> list[str]:
        return [] if os.environ.get("OPENAI_API_KEY") else ["OPENAI_API_KEY is not set"]

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        if _private(task):
            return _unsupported(raw_dir)
        a = system.adapter_args
        model = a.get("model", "gpt-5.6-sol")
        body = {
            "model": model,
            "instructions": _today(system),
            "input": prompt,
            "tools": [{"type": "web_search"}],
            "reasoning": {"effort": a.get("effort", "high")},
            "max_output_tokens": int(a.get("max_tokens", 32000)),
        }
        submit, started = utcnow(), time.monotonic()
        spend = _Spend()
        state, reason, resp = "completed", "", {}
        try:
            resp = _post("openai.responses", model, system, body, cap_s, spend)
            (raw_dir / "response.json").write_text(json.dumps(resp))
        except BudgetExceeded as e:
            state, reason = _budget_stop(e)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            state, reason = ("timed_out" if isinstance(e, TimeoutError) else "product_error"), str(e)[:300]
        urls: list[str] = []
        parts: list[str] = []
        searches = 0
        for item in resp.get("output") or []:
            if item.get("type") == "web_search_call":
                searches += 1
            if item.get("type") != "message":
                continue
            for c in item.get("content") or []:
                if c.get("type") != "output_text":
                    continue
                parts.append(c.get("text", ""))
                for note in c.get("annotations") or []:
                    url = note.get("url")
                    if note.get("type") == "url_citation" and url and url not in urls:
                        urls.append(url)
        answer = "".join(parts).strip()
        u = resp.get("usage") or {}
        p_in, p_out = OPENAI_PRICES.get(model, (0.0, 0.0))
        tokens_in, tokens_out = int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
        end = utcnow()
        return RawResult(
            submit, end, state if answer or state != "completed" else "product_error", reason or ("" if answer else "no answer text"),
            final_message=render(answer, urls) if answer else None, final_message_utc=end if answer else None,
            raw_dir=raw_dir,
            usage={"basis": "API usage x OpenAI list price", "cost_usd": round((tokens_in * p_in + tokens_out * p_out) / 1e6 + searches * SEARCH_PRICE, 4),
                   "tokens": {"prompt": tokens_in, "completion": tokens_out,
                              "reasoning": int((u.get("output_tokens_details") or {}).get("reasoning_tokens") or 0)},
                   "searches": searches, "wall_seconds": round(time.monotonic() - started, 1), "models": [model], **spend.usage(system)},
        )
