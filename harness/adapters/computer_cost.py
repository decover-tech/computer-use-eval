"""What a Decover Computer run costs.

Measured first: ``GET …/runs/{id}`` carries ``checkpoint.usageTotals.costUsd``, the sum of the
cost OpenRouter billed for each call, and ``uncostedCalls`` for calls billed without a figure
(``bach/computer/runtime/gateway.py`` _usage_of / add_usage). When every call has a figure, that
is the run's model cost (``basis: measured``). Web searches go to Parallel, not OpenRouter, so they
are not in that figure: when a run searched, its searches are added at Parallel's list price and the
total is ``basis: estimated`` (the billed part stays in ``billed_usd``). Otherwise the estimate
below is used.

Estimated from ``GET …/runs/{id}/usage``, which reports tokens and never money.

The usage route splits tokens into uncached input, cached input, cache writes and output
(reasoning included) (``computer_usage_controller.py`` TokenSplit), plus searches; it has no
per-model split. Two prices follow:

- the **bound** used to stop a run at its cap prices every token at the dearest model the run
  is known to use (the dearest listed model when any model is unknown), so the guard can only
  stop early, never late;
- the **estimate** recorded for reports prices every token at the run's writer model (the
  dearest model seen), with ``basis: estimated`` and a source that says so. Auxiliary models
  are cheaper, so the estimate leans high.
"""
from __future__ import annotations

from typing import Iterable

from ..contracts import ModelPrice, Prices

PROVIDER = "openrouter"  # Decover names models by their OpenRouter ids (anthropic/claude-opus-5.5, …)


def models_seen(effort_models: Iterable[str], stored_run: dict) -> set[str]:
    """Models the run is known to have used: its effort events plus the coordinator's model audit."""
    audit = (((stored_run or {}).get("run") or {}).get("checkpoint") or {}).get("modelAudit") or []
    seen = {m for m in effort_models if m}
    seen |= {e.get("model_used") or e.get("model_requested") for e in audit if e.get("model_used") or e.get("model_requested")}
    return seen


def measured(stored_run: dict) -> tuple[float | None, int]:
    """(billed USD, calls billed without a figure) from the run record; (None, 0) when absent."""
    totals = (((stored_run or {}).get("run") or {}).get("checkpoint") or {}).get("usageTotals") or {}
    usd = totals.get("costUsd")
    return (float(usd) if isinstance(usd, (int, float)) and not isinstance(usd, bool) else None), int(totals.get("uncostedCalls") or 0)


def _dearest(prices: Iterable[ModelPrice]) -> ModelPrice:
    return max(prices, key=lambda p: (p.output, p.input))


def rate(models: set[str], prices: Prices, *, bound: bool) -> ModelPrice:
    known = [p for p in (prices.lookup(PROVIDER, m) for m in models) if p is not None]
    if known and (not bound or len(known) == len(models)):
        return _dearest(known)
    return _dearest(prices.providers[PROVIDER].models.values())


def searches_usd(usage: dict, prices: Prices) -> float:
    """What the run's Parallel searches cost at list price (they are billed outside OpenRouter)."""
    return int((usage or {}).get("searches") or 0) * prices.external.get("parallel_search", 0.0)


def cost(usage: dict, models: set[str], prices: Prices, *, bound: bool) -> float:
    p = rate(models, prices, bound=bound)
    fresh, cached = int(usage.get("inputTokens") or 0), int(usage.get("cachedInputTokens") or 0)
    written, out = int(usage.get("cacheWriteTokens") or 0), int(usage.get("outputTokens") or 0)
    in_rate = max(p.input, p.cache_write or 0) if bound else p.input
    usd = (fresh * in_rate + cached * (p.input if bound else (p.cache_read if p.cache_read is not None else p.input))
           + written * (p.cache_write if p.cache_write is not None else p.input) + out * p.output) / 1e6
    return usd + searches_usd(usage, prices)


def source(usage: dict, models: set[str]) -> str:
    partial = "; the run's own record (search, reading, OCR and fact-check work not included)" \
        if usage.get("source") == "record" else ""
    return f"computer usage route x writer-model list price ({', '.join(sorted(models)) or 'model unknown'}){partial}"
