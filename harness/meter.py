"""The meter: the only way eval code calls a model, and the only place spend is recorded.

Every call is priced before it is sent. Outside a run, the call reserves its upper-bound
cost (request bytes as input tokens, the output limit as output tokens) against every cap
that applies (day, phase or month, campaign, weekly per-key) and is refused if any would be
crossed. A metered run (``meter.run``) reserves its whole per-run cap up front instead;
calls and external costs inside it are debited from that reservation, and a call is refused
once the run's budget is spent. Calls whose cost cannot be bounded from the request (server-
side web search and fetch) are only allowed inside a run.

After the call, the provider's usage block gives the actual cost: OpenRouter and Perplexity
report dollars (``basis: measured``); the others report tokens, priced with
``config/prices.yaml`` (``basis: estimated``). API keys go in headers, never in URLs, and
are redacted from every error message.
"""
from __future__ import annotations

import copy
import hashlib
import http.client
import json
import os
import socket
import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional

from .contracts import Budgets, LedgerEntry, ModelPrice, Prices, Purpose, load_model
from .home import Home, home
from .ledger import BudgetExceeded, Hold, Ledger, Scope, new_entry_id, summarize
from .models import Cost, Profile, TokenCounts

__all__ = ["BudgetExceeded", "Meter", "MeterError", "Metered", "ProviderError", "ProviderTimeout", "get_meter"]

REPO = Path(__file__).resolve().parents[1]

#: api -> (provider, endpoint). The model hosts appear nowhere else in the harness.
APIS: dict[str, tuple[str, str]] = {
    "anthropic.messages": ("anthropic", "https://api.anthropic.com/v1/messages"),
    "openai.chat": ("openai", "https://api.openai.com/v1/chat/completions"),
    "openai.responses": ("openai", "https://api.openai.com/v1/responses"),
    "openrouter.chat": ("openrouter", "https://openrouter.ai/api/v1/chat/completions"),
    "google.generate": ("google", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
    "perplexity.agent": ("perplexity", "https://api.perplexity.ai/v1/agent"),
}
DEFAULT_KEY_ENV = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "openrouter": "OPENROUTER_API_KEY",
                   "google": "GEMINI_API_KEY", "perplexity": "PERPLEXITY_API_KEY"}
#: Output limit injected when a caller sets none, so every call has a bounded cost.
DEFAULT_MAX_OUTPUT = 32_000
#: Providers that may bill reasoning beyond the output limit: the bound doubles the output.
REASONING_OUTSIDE_LIMIT = ("google", "openrouter")
#: Tokens charged for one image, an allowance above every provider's per-image count.
IMAGE_TOKENS = 8_000
#: Estimates for calls whose provider runs tools itself (their cost is not in the request): tokens one search
#: result or one fetched page adds to the input, and searches assumed when the request sets no limit.
#: These make an estimated bound, not a guaranteed one; they decide whether a run can afford its next call.
SEARCH_RESULT_TOKENS = 5_000
FETCH_TOKENS = 25_000
DEFAULT_SERVER_SEARCHES = 20
#: Prompt tokens a provider adds on its side (system prompts, tool schemas). Measured 2026-11-23:
#: x-ai/grok-4.7 billed 1,272 prompt tokens for a ~250-byte request, so the request bytes alone
#: are not an upper bound; this allowance is added to every call's bound.
HIDDEN_PROMPT_TOKENS = 4_000


class MeterError(RuntimeError):
    """A call the meter cannot price or authorise (no price, no key). Raised before any network use."""


class ProviderError(OSError):
    """The provider answered with an error, or the connection failed. Never contains an API key."""

    def __init__(self, message: str, status: Optional[int] = None, maybe_billed: bool = False):
        super().__init__(message)
        self.status, self.maybe_billed = status, maybe_billed


class ProviderTimeout(ProviderError, TimeoutError):
    """No complete answer within the timeout: the provider may still have billed the call."""


@dataclass
class Metered:
    response: dict
    cost: Cost
    entry_id: str


@dataclass
class _Context:
    profile: Profile
    campaign_id: Optional[str] = None
    campaign_cap: Optional[float] = None


# --- request shaping and bounds ---------------------------------------------------------

def _output_limit(api: str, body: dict) -> tuple[dict, int]:
    """The body with an output limit (injected when absent), and that limit."""
    b = copy.deepcopy(body)
    if api == "anthropic.messages":
        b.setdefault("max_tokens", DEFAULT_MAX_OUTPUT)
        return b, int(b["max_tokens"])
    if api in ("openai.chat", "openrouter.chat"):
        for k in ("max_completion_tokens", "max_tokens"):
            if k in b:
                return b, int(b[k])
        b["max_completion_tokens" if api == "openai.chat" else "max_tokens"] = DEFAULT_MAX_OUTPUT
        return b, DEFAULT_MAX_OUTPUT
    if api == "openai.responses":
        b.setdefault("max_output_tokens", DEFAULT_MAX_OUTPUT)
        return b, int(b["max_output_tokens"])
    if api == "google.generate":
        cfg = b.setdefault("generationConfig", {})
        cfg.setdefault("maxOutputTokens", DEFAULT_MAX_OUTPUT)
        return b, int(cfg["maxOutputTokens"])
    return b, 0  # perplexity.agent: runs inside a run budget only


#: Google tool keys the provider runs itself (Google tools carry no ``type``).
GOOGLE_SERVER_TOOLS = ("google_search", "googleSearch", "google_search_retrieval", "googleSearchRetrieval", "url_context",
                       "urlContext", "code_execution", "codeExecution")


def _client_tool(tool: dict) -> bool:
    """A tool the caller runs (a function); any other tool is run, and billed, by the provider."""
    return tool.get("type") in (None, "custom", "function") and not any(k in tool for k in GOOGLE_SERVER_TOOLS)


def _server_tools(api: str, model: str, body: dict) -> bool:
    """Tools the provider runs itself (web search, fetch, remote MCP): their cost is not visible in the request."""
    if api == "perplexity.agent":
        return True
    if any(not _client_tool(t) for t in body.get("tools") or [] if isinstance(t, dict)):
        return True
    if api == "anthropic.messages":
        return bool(body.get("mcp_servers"))
    if api in ("openai.chat", "openrouter.chat"):
        searching = "web_search_options" in body or "-search" in model
        if api == "openrouter.chat":
            searching = searching or bool(body.get("plugins")) or model.endswith(":online") or model.startswith("perplexity/")
        return searching
    return False


def _input_token_bound(node: Any) -> int:
    """Request bytes as tokens (a token is at least one byte), with each inline image
    counted as IMAGE_TOKENS instead of its base64 length."""
    if isinstance(node, dict):
        if node.get("type") == "base64" and "data" in node:  # Anthropic image source
            return IMAGE_TOKENS
        if "inline_data" in node:  # Gemini image part
            return IMAGE_TOKENS
        return 2 + sum(len(json.dumps(k).encode()) + 1 + _input_token_bound(v) for k, v in node.items())
    if isinstance(node, list):
        return 2 + sum(_input_token_bound(v) + 1 for v in node)
    if isinstance(node, str) and node.startswith("data:image/"):  # OpenAI-style image URL
        return IMAGE_TOKENS
    return len(json.dumps(node).encode())


def _request_bound(api: str, body: dict, price: ModelPrice, max_output: int) -> float:
    input_tokens = _input_token_bound(body) + HIDDEN_PROMPT_TOKENS
    input_rate = max(price.input, price.cache_write or 0.0)
    out_mult = 2 if APIS[api][0] in REASONING_OUTSIDE_LIMIT else 1
    return (input_tokens * input_rate + max_output * out_mult * price.output) / 1e6


def upper_bound(api: str, model: str, body: dict, price: ModelPrice, max_output: int) -> Optional[float]:
    """The most this call can cost, or None when server-side tools make it unknowable."""
    if _server_tools(api, model, body):
        return None
    return _request_bound(api, body, price, max_output)


def server_tool_estimate(api: str, body: dict, price: ModelPrice, max_output: int) -> float:
    """An estimated bound for a call with server-side tools: the request's own bound, plus each search
    (its price and the tokens of its results) and each fetch the request allows (``max_uses``)."""
    searches = fetches = 0
    for tool in body.get("tools") or []:
        if not isinstance(tool, dict) or _client_tool(tool):
            continue
        kind = str(tool.get("type") or next(iter(tool), ""))
        uses = int(tool.get("max_uses") or DEFAULT_SERVER_SEARCHES)
        if "fetch" in kind or "url_context" in kind or "urlContext" in kind:
            fetches += uses
        else:
            searches += uses
    if searches == fetches == 0:  # search-native models, plugins, remote MCP: no tool list says how many
        searches = DEFAULT_SERVER_SEARCHES
    return (_request_bound(api, body, price, max_output) + searches * (price.web_search or 0.0)
            + (searches * SEARCH_RESULT_TOKENS + fetches * FETCH_TOKENS) * price.input / 1e6)


# --- usage and cost -----------------------------------------------------------------------

def _rate(price: Optional[float], fallback: float) -> float:
    return fallback if price is None else price


def cost_of(api: str, resp: dict, price: ModelPrice, checked: str) -> Optional[Cost]:
    """The call's cost from the provider's usage block; None when the response has none."""
    est = f"{api} usage x prices.yaml@{checked}"
    if api == "openrouter.chat":
        u = resp.get("usage")
        if not u:
            return None
        tokens = TokenCounts(input=int(u.get("prompt_tokens") or 0), output=int(u.get("completion_tokens") or 0),
                             cached=int((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0),
                             reasoning=int((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0))
        if u.get("cost") is not None:
            return Cost(usd=float(u["cost"]), basis="measured", source="openrouter usage.cost", tokens=tokens)
        fresh = tokens.input - tokens.cached
        usd = (fresh * price.input + tokens.cached * _rate(price.cache_read, price.input) + tokens.output * price.output) / 1e6
        return Cost(usd=usd, basis="estimated", source=est, tokens=tokens)
    if api == "perplexity.agent":
        u = resp.get("usage")
        if not u:
            return None
        tokens = TokenCounts(input=int(u.get("input_tokens") or 0), output=int(u.get("output_tokens") or 0))
        total = (u.get("cost") or {}).get("total_cost")
        if total is not None:
            return Cost(usd=float(total), basis="measured", source="perplexity usage.cost.total_cost", tokens=tokens)
        return Cost(usd=(tokens.input * price.input + tokens.output * price.output) / 1e6, basis="estimated", source=est, tokens=tokens)
    if api == "anthropic.messages":
        u = resp.get("usage")
        if not u:
            return None
        # A server-side step (compaction, a refusal fallback) bills each attempt in ``usage.iterations``; the
        # top-level counts then cover only the attempt that produced the message, so the attempts are summed.
        parts = [i for i in u.get("iterations") or [] if isinstance(i, dict)] or [u]
        def total(field: str) -> int:
            return sum(int(i.get(field) or 0) for i in parts)
        fresh, written = total("input_tokens"), total("cache_creation_input_tokens")
        read, out = total("cache_read_input_tokens"), total("output_tokens")
        searches = int((u.get("server_tool_use") or {}).get("web_search_requests") or 0)
        usd = (fresh * price.input + written * _rate(price.cache_write, price.input) + read * _rate(price.cache_read, price.input)
               + out * price.output) / 1e6 + searches * (price.web_search or 0.0)
        others = sorted({str(i["model"]) for i in parts if i.get("model") and i["model"] != resp.get("model", i["model"])})
        source = est + (f"; {len(parts)} attempts summed" if parts[0] is not u else "") + \
            (f"; attempts by {', '.join(others)} priced as the requested model" if others else "")
        return Cost(usd=usd, basis="estimated", source=source, tokens=TokenCounts(input=fresh + written + read, output=out, cached=read))
    if api == "openai.chat":
        u = resp.get("usage")
        if not u:
            return None
        prompt, out = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        cached = int((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
        reasoning = int((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
        usd = ((prompt - cached) * price.input + cached * _rate(price.cache_read, price.input) + out * price.output) / 1e6
        return Cost(usd=usd, basis="estimated", source=est, tokens=TokenCounts(input=prompt, output=out, cached=cached, reasoning=reasoning))
    if api == "openai.responses":
        u = resp.get("usage")
        if not u:
            return None
        inp, out = int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
        cached = int((u.get("input_tokens_details") or {}).get("cached_tokens") or 0)
        reasoning = int((u.get("output_tokens_details") or {}).get("reasoning_tokens") or 0)
        searches = sum(1 for item in resp.get("output") or [] if item.get("type") == "web_search_call")
        usd = ((inp - cached) * price.input + cached * _rate(price.cache_read, price.input) + out * price.output) / 1e6 \
            + searches * (price.web_search or 0.0)
        return Cost(usd=usd, basis="estimated", source=est, tokens=TokenCounts(input=inp, output=out, cached=cached, reasoning=reasoning))
    if api == "google.generate":
        u = resp.get("usageMetadata")
        if not u:
            return None
        prompt, cached = int(u.get("promptTokenCount") or 0), int(u.get("cachedContentTokenCount") or 0)
        out, thoughts = int(u.get("candidatesTokenCount") or 0), int(u.get("thoughtsTokenCount") or 0)
        usd = ((prompt - cached) * price.input + cached * _rate(price.cache_read, price.input) + (out + thoughts) * price.output) / 1e6
        return Cost(usd=usd, basis="estimated", source=est, tokens=TokenCounts(input=prompt, output=out + thoughts, cached=cached, reasoning=thoughts))
    raise MeterError(f"unknown api {api}")


# --- transport --------------------------------------------------------------------------

def _redact(text: str, secret: str) -> str:
    return text.replace(secret, "[redacted]") if secret else text


def _post(url: str, headers: dict, body: dict, timeout: float, secret: str) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read()[:500].decode("utf-8", "replace")
        raise ProviderError(_redact(f"HTTP {e.code}: {detail}", secret), status=e.code) from None
    except (TimeoutError, socket.timeout) as e:
        raise ProviderTimeout(_redact(f"no answer within {timeout:.0f} s: {e}", secret), maybe_billed=True) from None
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, (TimeoutError, socket.timeout)):
            raise ProviderTimeout(_redact(f"no answer within {timeout:.0f} s", secret), maybe_billed=True) from None
        raise ProviderError(_redact(f"connection failed: {reason}", secret)) from None
    except (ConnectionError, http.client.HTTPException, json.JSONDecodeError, OSError) as e:
        # The request was sent; the answer was cut off or unreadable.
        raise ProviderError(_redact(f"{type(e).__name__}: {e}", secret), maybe_billed=True) from None


def _headers(provider: str, secret: str) -> dict:
    if provider == "anthropic":
        return {"x-api-key": secret, "anthropic-version": "2023-06-01"}
    if provider == "google":
        return {"x-goog-api-key": secret}
    return {"authorization": f"Bearer {secret}"}


# --- the meter --------------------------------------------------------------------------

class Meter:
    def __init__(self, data_home: Home, budgets: Budgets, prices: Prices, endpoints: Optional[dict[str, str]] = None):
        self.ledger = Ledger(data_home)
        self.budgets, self.prices = budgets, prices
        self._endpoints = {api: url for api, (_, url) in APIS.items()} | (endpoints or {})
        self._ctx = _Context(profile=budgets.default_profile)
        self._local = threading.local()

    # -- context ------------------------------------------------------------------------

    @contextmanager
    def context(self, *, profile: Optional[Profile] = None, campaign_id: Optional[str] = None,
                campaign_cap: Optional[float] = None) -> Iterator[None]:
        """Process-wide: the profile and campaign every call in this process is charged to."""
        old = self._ctx
        self._ctx = _Context(profile=profile or old.profile, campaign_id=campaign_id or old.campaign_id,
                             campaign_cap=campaign_cap if campaign_cap is not None else old.campaign_cap)
        try:
            yield
        finally:
            self._ctx = old

    def scope(self, key: Optional[str]) -> Scope:
        prof = self.budgets.profiles[self._ctx.profile]
        phase = self.budgets.current_phase
        caps = {"day": prof.day}
        if phase in ("phase1", "phase2"):
            caps[phase] = getattr(prof, phase)
        else:
            caps["month"] = prof.month
        if self._ctx.campaign_id and self._ctx.campaign_cap is not None:
            caps["campaign"] = self._ctx.campaign_cap
        if key and key in self.budgets.key_week:
            caps["key_week"] = self.budgets.key_week[key]
        return Scope(phase=phase, profile=self._ctx.profile, caps=caps, campaign_id=self._ctx.campaign_id, key=key)

    def current_run(self) -> Optional[Hold]:
        """The run budget this thread is spending from, if any (adapters enforce their cap against it)."""
        runs = self._runs()
        return runs[-1] if runs else None

    def _runs(self) -> list[Hold]:
        if not hasattr(self._local, "runs"):
            self._local.runs = []
        return self._local.runs

    @contextmanager
    def run(self, usd: float, *, system_id: Optional[str], purpose: Purpose = "system_run", key: Optional[str] = None,
            expires_s: float = 7200, run_id: Optional[str] = None) -> Iterator[Hold]:
        """Reserve a whole run's budget before it starts (this thread). Spend inside is debited from it and
        recorded under ``run_id``."""
        hold = self.ledger.reserve(usd, self.scope(key), purpose=purpose, system_id=system_id, expires_s=expires_s,
                                   run_id=run_id)
        self._runs().append(hold)
        try:
            yield hold
        finally:
            self._runs().pop()
            self.ledger.release(hold)

    # -- calls --------------------------------------------------------------------------

    def call(self, api: str, model: str, body: dict, *, purpose: Purpose, key_env: Optional[str] = None,
             timeout: float = 600.0, extra_headers: Optional[dict] = None, system_id: Optional[str] = None) -> Metered:
        if api not in APIS:
            raise MeterError(f"unknown api {api!r}")
        provider = APIS[api][0]
        price = self.prices.lookup(provider, model)
        if price is None:
            raise MeterError(f"no price for {provider}:{model} in config/prices.yaml: add it, with its source, before calling")
        key_env = key_env or DEFAULT_KEY_ENV[provider]
        secret = os.environ.get(key_env, "")
        if not secret:
            raise MeterError(f"{key_env} is not set")
        if api != "google.generate":  # Google names the model in the URL
            if body.get("model", model) != model:
                raise MeterError(f"the request names model {body['model']!r} but is priced as {model!r}")
            body = {**body, "model": model}
        body, max_output = _output_limit(api, body)
        bound = upper_bound(api, model, body, price, max_output)
        need = bound if bound is not None else server_tool_estimate(api, body, price, max_output)
        runs = self._runs()
        if runs:
            hold, close = runs[-1], False
            if need > hold.unspent:  # the run cannot afford this call's (estimated) worst case
                raise BudgetExceeded("run", hold.usd, hold.spent, need)
        elif bound is None:
            raise MeterError(f"{api} {model}: server-side tools make the cost unbounded; call it inside meter.run()")
        else:
            hold, close = self.ledger.reserve(bound, self.scope(key_env), purpose=purpose, system_id=system_id,
                                              expires_s=timeout + 120), True
        url = self._endpoints[api].format(model=model)
        request_hash = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        try:
            resp = _post(url, {**_headers(provider, secret), **(extra_headers or {})}, body, timeout, secret)
        except ProviderError as e:
            if e.maybe_billed:
                # Sent but unanswered: charge the upper bound (or record an unknown cost) rather than nothing.
                cost = Cost(usd=need, basis="estimated",
                            source="no answer; upper bound" if bound is not None else "no answer; estimated bound (server tools)")
                self.ledger.settle(self._entry(cost, purpose, provider, model, key_env, system_id, hold, request_hash), hold, close)
            elif close:
                self.ledger.release(hold)
            raise
        cost = cost_of(api, resp, price, self.prices.checked)
        if cost is None:
            cost = Cost(usd=need, basis="estimated", source="no usage in the answer; " +
                        ("upper bound" if bound is not None else "estimated bound (server tools)"))
        entry = self._entry(cost, purpose, provider, model, key_env, system_id, hold, request_hash)
        self.ledger.settle(entry, hold, close)
        return Metered(resp, cost, entry.entry_id)

    def record_external(self, cost: Cost, *, purpose: Purpose, provider: str, model: str, system_id: Optional[str] = None,
                        key: Optional[str] = None) -> str:
        """Spend that happened outside the meter's transport (a Decover run, Codex, Replit credits)."""
        runs = self._runs()
        hold = runs[-1] if runs else None
        entry = self._entry(cost, purpose, provider, model, key, system_id, hold, "")
        if hold is not None:
            self.ledger.settle(entry, hold, close=False)
        else:
            self.ledger.append(entry)
        return entry.entry_id

    def _entry(self, cost: Cost, purpose: Purpose, provider: str, model: str, key: Optional[str], system_id: Optional[str],
               hold: Optional[Hold], request_hash: str) -> LedgerEntry:
        return LedgerEntry(
            utc=datetime.now(timezone.utc), entry_id=new_entry_id(), campaign_id=self._ctx.campaign_id,
            phase=self.budgets.current_phase, profile=self._ctx.profile, purpose=purpose, system_id=system_id,
            provider=provider, model=model, key=key, tokens_in=cost.tokens.input, tokens_out=cost.tokens.output,
            tokens_cached=cost.tokens.cached, usd=cost.usd or 0.0, basis=cost.basis, source=cost.source,
            credits=cost.credits, hold_id=hold.hold_id if hold is not None else None, request_hash=request_hash,
            run_id=hold.run_id if hold is not None else None)

    def run_cost(self, run_id: str) -> Optional[Cost]:
        """What one eval run cost: its ledger entries (corrections applied), summed. One entry without a figure
        makes the total unknown (the known part is named in the source), never a silent undercount."""
        entries = [e for e in self.ledger.effective() if e.run_id == run_id]
        if not entries:
            return None
        tokens = TokenCounts(input=sum(e.tokens_in for e in entries), output=sum(e.tokens_out for e in entries),
                             cached=sum(e.tokens_cached for e in entries))
        usd, bases = sum(e.usd for e in entries), {e.basis for e in entries}
        source = f"{len(entries)} ledger entr{'y' if len(entries) == 1 else 'ies'} for this run"
        if "unknown" in bases:
            n = sum(e.basis == "unknown" for e in entries)
            return Cost(basis="unknown", tokens=tokens, source=f"{source}; {n} without a figure (the rest: ${usd:.4f})")
        if "credits" in bases:
            credits = sum(e.credits or 0.0 for e in entries)
            return Cost(basis="credits", credits=credits, usd=usd or None, tokens=tokens, source=source)
        return Cost(usd=usd, basis="measured" if bases == {"measured"} else "estimated", tokens=tokens, source=source)

    def correct(self, entry_id: str, cost: Cost, reason: str) -> str:
        """Supersede a recorded entry with a corrected cost (append-only: a new entry naming the old one)."""
        old = next((e for e in self.ledger.entries() if e.entry_id == entry_id), None)
        if old is None:
            raise MeterError(f"no ledger entry {entry_id}")
        new = old.model_copy(update={"utc": datetime.now(timezone.utc), "entry_id": new_entry_id(), "usd": cost.usd or 0.0,
                                     "basis": cost.basis, "source": f"{cost.source} (correction: {reason})", "credits": cost.credits,
                                     "corrects": entry_id})
        self.ledger.append(LedgerEntry.model_validate(new.model_dump()))
        return new.entry_id

    def status(self, by: str = "system") -> str:
        """What ``cueval budget status`` prints: caps in force now, spend grouped, holds."""
        entries, holds = self.ledger.effective(), self.ledger.holds()
        stale = [h for h in self.ledger.holds(include_stale=True) if h not in holds]
        lines = [f"Budget: profile {self._ctx.profile}, phase {self.budgets.current_phase}, ledger {self.ledger.path}"]
        for key in [None, *self.budgets.key_week]:
            scope = self.scope(key)
            for cap, limit in scope.caps.items():
                if key is None or cap == "key_week":
                    label = f"{cap} ({key})" if cap == "key_week" else cap
                    lines.append(f"  {label:<34} ${self.ledger.committed(cap, scope, entries, holds):>10,.2f} of ${limit:,.2f}")
        groups = summarize(entries, by)
        lines.append(f"Spent by {by}:")
        lines.append(f"  {by:<34} {'usd':>11} {'entries':>8} {'unknown':>8} {'credits':>8}")
        for name, row in sorted(groups.items(), key=lambda kv: -kv[1]["usd"]):
            lines.append(f"  {name:<34} ${row['usd']:>10,.4f} {int(row['entries']):>8} {int(row['unknown_basis']):>8} {row['credits']:>8,.1f}")
        unknown = sum(1 for e in entries if e.basis == "unknown")
        lines.append(f"Total ${sum(e.usd for e in entries):,.4f} over {len(entries)} entries"
                     + (f"; {unknown} with an unknown cost, not in the totals" if unknown else ""))
        lines.append(f"Live holds: {len(holds)} (${sum(h.unspent for h in holds):,.2f} reserved); stale holds: {len(stale)}")
        return "\n".join(lines)

    @staticmethod
    def estimate(items: Iterable[tuple[str, int, float]]) -> float:
        """Plan cost: (label, count, unit USD) items, summed. Campaign planners print it before any spend."""
        return sum(count * unit for _, count, unit in items)


_meters: dict[Path, Meter] = {}
_meters_lock = threading.Lock()


def get_meter() -> Meter:
    """The process's meter for the current CUEVAL_HOME, configured from the repo's config/."""
    h = home()
    with _meters_lock:
        if h.root not in _meters:
            _meters[h.root] = Meter(h, load_model(Budgets, REPO / "config" / "budgets.yaml"),
                                    load_model(Prices, REPO / "config" / "prices.yaml"))
        return _meters[h.root]
