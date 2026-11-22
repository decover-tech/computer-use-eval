"""External run costs reach the ledger with an honest basis: dollars, credits, or unknown."""
from datetime import datetime, timezone

import pytest

from harness.adapters.base import RawResult
from harness.adapters.replit_mcp import ReplitMcpAdapter
from harness.meter import get_meter
from harness.models import SystemManifest
from harness.runner import record_run_cost

NOW = datetime(2026, 11, 23, tzinfo=timezone.utc)
SYSTEM = SystemManifest(id="replit-agent", display_name="Replit", surface="mcp", mode="adapter", adapter="replit_mcp")


@pytest.mark.parametrize("usage,basis,usd,credits,source_has", [
    ({"cost_basis": "credits", "credits": 12.5, "basis": "replit credits"}, "credits", 0.0, 12.5, "replit credits"),
    ({"cost_basis": "credits", "basis": "replit credits"}, "unknown", 0.0, None, "credits used but not reported"),
    ({"cost_basis": "measured", "cost_usd": 0.73, "basis": "usageTotals"}, "measured", 0.73, None, "usageTotals"),
    ({}, "unknown", 0.0, None, "replit_mcp"),
])
def test_external_cost_bases(usage, basis, usd, credits, source_has):
    with get_meter().run(15, system_id="replit-agent"):
        record_run_cost(ReplitMcpAdapter(), SYSTEM, RawResult(NOW, NOW, "completed", usage=usage))
    [e] = get_meter().ledger.entries()
    assert (e.basis, e.usd, e.credits) == (basis, usd, credits) and source_has in e.source
