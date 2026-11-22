"""``cueval budget selftest``: prove on the live API that a capped campaign stops at its cap.

Four threads call one cheap model concurrently under a campaign cap (default $1) until
the meter refuses. Pass: spend recorded for the campaign is at most 1.10 x the cap
(PLAN section 3.7, "a $1 campaign stops at <= $1.10"). The spend is real and lands in the
real ledger under its own campaign id; the prompt is public, synthetic text.
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone

from .ledger import BudgetExceeded
from .meter import Meter, upper_bound

PROMPT = ("Write an original, detailed essay of about 4,000 words on the history of lighthouse engineering, "
          "with section headings. Plain prose; no lists.")
MAX_TOKENS = 8_000
THREADS = 4
TOLERANCE = 1.10


def plan(meter: Meter, model: str, cap: float) -> dict:
    price = meter.prices.lookup("openrouter", model)
    if price is None:
        raise SystemExit(f"no price for openrouter:{model} in config/prices.yaml")
    body = {"messages": [{"role": "user", "content": PROMPT}], "max_tokens": MAX_TOKENS}
    bound = upper_bound("openrouter.chat", model, body, price, MAX_TOKENS)
    return {"body": body, "bound": bound, "max_calls": int(cap / bound) + THREADS * 4}


def run(meter: Meter, model: str, cap: float) -> dict:
    p = plan(meter, model, cap)
    campaign = f"budget-stop-live-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    calls, errors, stops = [], [], []
    lock = threading.Lock()

    def worker() -> None:
        for _ in range(p["max_calls"]):  # bounded even if the cap never bites
            try:
                usd = meter.call("openrouter.chat", model, p["body"], purpose="test", timeout=300).cost.usd
                with lock:
                    calls.append(usd)
            except BudgetExceeded as e:
                with lock:
                    stops.append(e.cap)
                return
            except OSError as e:
                with lock:
                    errors.append(str(e)[:200])
                return

    with meter.context(campaign_id=campaign, campaign_cap=cap):
        threads = [threading.Thread(target=worker) for _ in range(THREADS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    recorded = sum(e.usd for e in meter.ledger.entries() if e.campaign_id == campaign)
    return {"campaign_id": campaign, "model": model, "cap": cap, "calls": len(calls), "recorded_usd": round(recorded, 4),
            "stops": stops, "errors": errors, "upper_bound_per_call": round(p["bound"], 4),
            "passed": not errors and stops.count("campaign") == THREADS and recorded <= TOLERANCE * cap}
