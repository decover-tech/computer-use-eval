"""The meter: priced calls, caps that hold under concurrency, honest records, no key leaks."""
import json
import threading

import pytest

from fake_providers import FakeProviders
from harness import meter as meter_mod
from harness.contracts import BudgetProfile, Budgets, PerRunCaps, Prices
from harness.home import Home
from harness.judges.clients import JudgeClient
from harness.ledger import BudgetExceeded
from harness.meter import Meter, MeterError, ProviderError, ProviderTimeout
from harness.models import Cost

PRICES = Prices.model_validate({"checked": "2026-11-23", "providers": {
    "anthropic": {"source": "test", "models": {"claude-test": {"input": 4, "output": 20, "cache_read": 0.2, "cache_write": 5, "web_search": 0.01}}},
    "openai": {"source": "test", "models": {"gpt-test": {"input": 4, "output": 20, "cache_read": 0.4, "web_search": 0.01}}},
    "openrouter": {"source": "test", "models": {"x-ai/grok-test": {"input": 2, "output": 6}}},
    "google": {"source": "test", "models": {"gemini-test": {"input": 2, "output": 12, "cache_read": 0.2}}},
    "perplexity": {"source": "test", "models": {"agent-test": {"input": 1, "output": 1}}},
}})
SMALL = {"messages": [{"role": "user", "content": "hi"}]}


def budgets(day=1000.0, phase1=1200.0, month=1500.0, phase="phase1", key_week=None) -> Budgets:
    p = BudgetProfile(phase1=phase1, phase2=3500, month=month, day=day, judging_per_output=3,
                      per_run=PerRunCaps(decover_computer=20, decover_chat=5, codex=15, api_reference=15))
    return Budgets(profiles={"lean": p, "standard": p}, current_phase=phase, key_week=key_week or {})


@pytest.fixture
def fake():
    f = FakeProviders()
    yield f
    f.close()


@pytest.fixture
def make(fake, tmp_path, fake_keys):
    def _make(**kw) -> Meter:
        return Meter(Home(tmp_path / "home"), budgets(**kw), PRICES, endpoints=fake.endpoints())
    return _make


def ledger_lines(m: Meter) -> list[dict]:
    return [json.loads(x) for x in m.ledger.path.read_text().splitlines()] if m.ledger.path.exists() else []


def or_body(max_tokens=20_000) -> dict:
    return {**SMALL, "max_tokens": max_tokens}


# --- pricing ----------------------------------------------------------------------------------

def test_each_api_is_priced_from_its_own_usage_block(make):
    m = make()
    assert m.call("anthropic.messages", "claude-test", {**SMALL, "max_tokens": 100}, purpose="test").cost.usd == pytest.approx(0.014)
    assert m.call("openai.chat", "gpt-test", SMALL, purpose="test").cost.usd == pytest.approx((800 * 4 + 200 * 0.4 + 500 * 20) / 1e6)
    c = m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test").cost
    assert (c.usd, c.basis, c.source) == (0.07, "measured", "openrouter usage.cost")
    assert m.call("google.generate", "gemini-test", {"contents": []}, purpose="test").cost.usd == pytest.approx(0.008)
    with m.run(5, system_id="ref"):
        # Server-side search: one web search priced on top of the tokens.
        assert m.call("openai.responses", "gpt-test", {"input": "q", "tools": [{"type": "web_search"}]},
                      purpose="system_run").cost.usd == pytest.approx(0.014 + 0.01)
        assert m.call("perplexity.agent", "agent-test", {"input": "q"}, purpose="system_run").cost.basis == "measured"
    rows = ledger_lines(m)
    assert [r["basis"] for r in rows] == ["estimated", "estimated", "measured", "estimated", "estimated", "measured"]
    assert rows[2]["key"] == "OPENROUTER_API_KEY" and rows[2]["provider"] == "openrouter" and rows[2]["tokens_in"] == 1000


def test_google_key_travels_in_a_header_never_in_the_url(make, fake, fake_keys):
    make().call("google.generate", "gemini-test", {"contents": []}, purpose="test")
    req = fake.requests[-1]
    assert "key=" not in req["path"] and req["headers"]["x-goog-api-key"] == fake_keys["GEMINI_API_KEY"]


def test_every_call_gets_an_output_limit(make, fake):
    m = make()
    m.call("openai.chat", "gpt-test", SMALL, purpose="test")
    m.call("openrouter.chat", "x-ai/grok-test", SMALL, purpose="test")
    m.call("google.generate", "gemini-test", {"contents": []}, purpose="test")
    limits = [r["body"].get("max_completion_tokens") or r["body"].get("max_tokens")
              or r["body"].get("generationConfig", {}).get("maxOutputTokens") for r in fake.requests]
    assert limits == [meter_mod.DEFAULT_MAX_OUTPUT] * 3


# --- caps -------------------------------------------------------------------------------------

def test_a_one_dollar_campaign_stops_at_or_below_one_dollar(make):
    m = make()
    spent, calls = 0.0, 0
    with m.context(campaign_id="c-stop", campaign_cap=1.0):
        with pytest.raises(BudgetExceeded) as stop:
            while True:
                spent += m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test").cost.usd
                calls += 1
    assert stop.value.cap == "campaign"
    assert spent <= 1.0 and calls >= 10
    assert sum(r["usd"] for r in ledger_lines(m)) == pytest.approx(spent)


def test_the_cap_holds_when_four_threads_spend_at_once(make):
    m = make()
    stops = []

    def worker():
        try:
            while True:
                m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")
        except BudgetExceeded as e:
            stops.append(e.cap)

    with m.context(campaign_id="c-par", campaign_cap=1.0):
        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    assert stops == ["campaign"] * 4
    assert sum(r["usd"] for r in ledger_lines(m)) <= 1.0
    assert not m.ledger.holds()


@pytest.mark.parametrize("kw,cap", [({"day": 0.3}, "day"), ({"phase1": 0.3}, "phase1"),
                                    ({"key_week": {"OPENROUTER_API_KEY": 0.3}}, "key_week"),
                                    ({"phase": "monthly", "month": 0.3}, "month")])
def test_each_cap_refuses_with_its_name(make, kw, cap):
    m = make(**kw)
    m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")
    with pytest.raises(BudgetExceeded) as e:
        for _ in range(10):
            m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")
    assert e.value.cap == cap


def test_the_month_cap_does_not_apply_during_a_build_phase(make):
    m = make(month=0.01)
    m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")
    m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")


def test_a_run_budget_is_reserved_up_front_and_never_overspent(make):
    m = make(day=1.0)
    with m.run(0.5, system_id="ref") as hold:
        with pytest.raises(BudgetExceeded) as e:
            m.run(0.6, system_id="other").__enter__()  # the first run's reservation counts against the day cap
        assert e.value.cap == "day"
        calls = 0
        with pytest.raises(BudgetExceeded) as e:
            while True:  # each call costs $0.07 but may cost up to its bound (~$0.25): refused once it no longer fits
                m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="system_run")
                calls += 1
        assert e.value.cap == "run" and e.value.requested > hold.unspent
        assert hold.spent == pytest.approx(0.07 * calls) and hold.spent <= hold.usd
    assert not m.ledger.holds() and len(ledger_lines(m)) == calls


def test_a_crashed_process_hold_stops_counting_once_it_expires(make):
    m = make(day=1.0)
    scope = m.scope("OPENROUTER_API_KEY")
    m.ledger.reserve(0.9, scope, purpose="test", system_id=None, expires_s=-1)  # already expired
    m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")
    assert len(m.ledger.holds(include_stale=True)) == 1 and not m.ledger.holds()


# --- refusals before any network use --------------------------------------------------------

def test_unpriced_models_and_unbounded_calls_are_refused_before_sending(make, fake):
    m = make()
    with pytest.raises(MeterError, match="no price"):
        m.call("openrouter.chat", "unknown/model", SMALL, purpose="test")
    with pytest.raises(MeterError, match="server-side tools"):
        m.call("anthropic.messages", "claude-test", {**SMALL, "tools": [{"type": "web_search_20260209", "name": "web_search"}]},
               purpose="test")
    with pytest.raises(MeterError, match="server-side tools"):
        m.call("perplexity.agent", "agent-test", {"input": "q"}, purpose="test")
    assert fake.requests == []


def test_a_missing_key_is_refused_before_sending(make, fake, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(MeterError, match="OPENAI_API_KEY is not set"):
        make().call("openai.chat", "gpt-test", SMALL, purpose="test")
    assert fake.requests == []


# --- failures are recorded honestly ----------------------------------------------------------

def test_an_http_error_costs_nothing_and_leaves_no_hold(make, fake):
    m = make()
    fake.mode["openai.chat"] = "http401_echo"
    with pytest.raises(ProviderError) as e:
        m.call("openai.chat", "gpt-test", SMALL, purpose="test")
    assert e.value.status == 401 and not e.value.maybe_billed
    assert ledger_lines(m) == [] and not m.ledger.holds(include_stale=True)


@pytest.mark.parametrize("mode", ["slow", "drop", "no_usage"])
def test_an_unanswered_call_is_charged_its_upper_bound(make, fake, mode):
    m = make()
    fake.mode["openrouter.chat"] = mode
    if mode == "no_usage":
        m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test")
    else:
        with pytest.raises(ProviderError) as e:
            m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="test", timeout=0.5)
        assert e.value.maybe_billed
        if mode == "slow":
            assert isinstance(e.value, ProviderTimeout) and isinstance(e.value, TimeoutError)
    [row] = ledger_lines(m)
    assert row["basis"] == "estimated" and row["usd"] >= 20_000 * 6 * 2 / 1e6 and "upper bound" in row["source"]
    assert not m.ledger.holds(include_stale=True)


def test_no_key_appears_in_errors_ledger_holds_or_output(make, fake, fake_keys, capsys):
    m = make()
    seen = []
    for api, model, body in (("openai.chat", "gpt-test", SMALL), ("anthropic.messages", "claude-test", {**SMALL, "max_tokens": 10}),
                             ("google.generate", "gemini-test", {"contents": []}), ("openrouter.chat", "x-ai/grok-test", or_body())):
        fake.mode[api] = "http401_echo"
        with pytest.raises(ProviderError) as e:
            m.call(api, model, body, purpose="test")
        seen.append(str(e.value))
        fake.mode[api] = "ok"
        m.call(api, model, body, purpose="test")
    assert all("[redacted]" in s for s in seen)  # the fake echoed each key back; the meter removed it
    out = capsys.readouterr()
    blobs = seen + [out.out, out.err, m.ledger.path.read_text()]
    blobs += [p.read_text() for p in m.ledger.holds_dir.glob("*")]
    for key in fake_keys.values():
        assert not any(key in b for b in blobs), key


# --- the ledger --------------------------------------------------------------------------------

def test_parallel_writers_never_corrupt_the_ledger(make):
    m = make()

    def writer():
        for _ in range(25):
            m.record_external(Cost(usd=0.01, basis="estimated", source="test"), purpose="test", provider="decover_api", model="x")

    threads = [threading.Thread(target=writer) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(m.ledger.entries()) == 200


def test_a_malformed_ledger_line_is_an_error_not_skipped(make):
    m = make()
    m.record_external(Cost(basis="unknown", source="chat"), purpose="test", provider="decover_chat", model="x")
    with open(m.ledger.path, "a") as f:
        f.write("{not json\n")
    with pytest.raises(RuntimeError, match="line 2 is malformed"):
        m.ledger.entries()


def test_external_spend_inside_a_run_debits_the_run(make):
    m = make()
    with m.run(1.0, system_id="decover-computer-local") as hold:
        m.record_external(Cost(usd=0.4, basis="estimated", source="usage x prices"), purpose="system_run",
                          provider="decover_api", model="anthropic/claude-opus-5.5", system_id="decover-computer-local")
        assert hold.spent == pytest.approx(0.4)
    [row] = ledger_lines(m)
    assert row["hold_id"] == hold.hold_id and row["usd"] == 0.4


# --- legacy callers go through the meter -------------------------------------------------------

def test_judge_clients_are_metered(fake_keys, monkeypatch):
    monkeypatch.setattr(meter_mod, "_post", lambda url, headers, body, timeout, secret: {
        "choices": [{"message": {"content": '{"ok": 1}'}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.0002}})
    judge = JudgeClient(id="grok", family="xai", provider="openrouter", model="x-ai/grok-4.7", api_key_env="OPENROUTER_API_KEY")
    assert judge.complete("sys", "user") == '{"ok": 1}'
    [entry] = meter_mod.get_meter().ledger.entries()
    assert (entry.purpose, entry.model, entry.key, entry.basis, entry.usd) == ("judge", "x-ai/grok-4.7", "OPENROUTER_API_KEY", "measured", 0.0002)


def test_estimate_sums_a_plan():
    assert Meter.estimate([("decover runs", 24, 5.4), ("judging", 154, 0.7)]) == pytest.approx(24 * 5.4 + 154 * 0.7)


def test_budget_status_shows_caps_groups_and_unknown_costs(make, capsys):
    m = make(key_week={"OPENROUTER_API_KEY": 150})
    m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="judge", system_id=None)
    m.record_external(Cost(basis="unknown", source="chat stream"), purpose="system_run", provider="decover_chat", model="x",
                      system_id="decover-chat")
    text = m.status("purpose")
    assert "phase1" in text and "key_week (OPENROUTER_API_KEY)" in text and "$      0.07 of $150.00" in text
    assert "judge" in text and "system_run" in text
    assert "1 with an unknown cost, not in the totals" in text


def test_legacy_budget_command_is_unchanged(capsys):
    """`cueval budget` with no action prints exactly what the branch-point code printed."""
    from pathlib import Path
    from harness import cli
    cli.main(["budget"])
    assert capsys.readouterr().out == (Path(__file__).parent / "fixtures" / "legacy_budget.txt").read_text()


def test_the_model_priced_is_the_model_called(make, fake):
    m = make()
    m.call("openrouter.chat", "x-ai/grok-test", SMALL, purpose="test")
    assert fake.requests[-1]["body"]["model"] == "x-ai/grok-test"
    with pytest.raises(MeterError, match="priced as"):
        m.call("openrouter.chat", "x-ai/grok-test", {**SMALL, "model": "openai/gpt-6.2-astra"}, purpose="test")
    assert len(fake.requests) == 1


def test_the_bound_covers_provider_side_prompt_tokens():
    """Grok billed 1,272 prompt tokens for a ~250-byte request (live selftest, 2026-11-23)."""
    price = PRICES.lookup("openrouter", "x-ai/grok-test")
    body = {"model": "x-ai/grok-test", "messages": [{"role": "user", "content": "x" * 200}], "max_tokens": 8000}
    bound = meter_mod.upper_bound("openrouter.chat", "x-ai/grok-test", body, price, 8000)
    billed = (1272 * price.input + 8925 * price.output) / 1e6  # what the live call was charged in tokens
    assert bound >= billed


def test_a_correction_supersedes_an_entry_in_every_total(make):
    m = make(day=1.0)
    first = m.record_external(Cost(usd=0.12, basis="estimated", source="old formula"), purpose="system_run",
                              provider="codex", model="gpt-6.2-sol")
    second = m.correct(first, Cost(usd=0.23, basis="estimated", source="fixed formula"), "cache writes double-counted")
    third = m.correct(second, Cost(usd=0.21, basis="estimated", source="fixed again"), "search price")
    assert [e.entry_id for e in m.ledger.effective()] == [third]
    assert sum(e.usd for e in m.ledger.effective()) == pytest.approx(0.21) and len(m.ledger.entries()) == 3
    assert "correction: search price" in m.ledger.effective()[0].source
    with pytest.raises(MeterError):
        m.correct("missing", Cost(usd=1, basis="estimated", source="x"), "r")


def test_a_server_tool_call_needs_its_estimated_bound_to_fit_in_the_run(make, fake):
    m = make()
    body = {"input": "q", "tools": [{"type": "web_search", "max_uses": 20}], "max_output_tokens": 1000}
    estimate = meter_mod.server_tool_estimate("openai.responses", body, PRICES.lookup("openai", "gpt-test"), 1000)
    assert estimate > 0.2  # 20 searches at $0.01 plus their result tokens
    with m.run(estimate / 2, system_id="ref"):
        with pytest.raises(BudgetExceeded):
            m.call("openai.responses", "gpt-test", body, purpose="system_run")
    assert fake.requests == []


def test_an_unanswered_server_tool_call_is_charged_its_estimate_not_zero(make, fake):
    m = make()
    fake.mode["openai.responses"] = "slow"
    body = {"input": "q", "tools": [{"type": "web_search", "max_uses": 5}], "max_output_tokens": 1000}
    with m.run(5, system_id="ref"):
        with pytest.raises(ProviderTimeout):
            m.call("openai.responses", "gpt-test", body, purpose="system_run", timeout=0.5)
    [row] = ledger_lines(m)
    assert row["basis"] == "estimated" and row["usd"] > 0 and "estimated bound" in row["source"]


def test_anthropic_attempts_in_usage_iterations_are_all_priced():
    """With a server-side step the top-level usage covers only the last attempt; ``iterations`` holds every one."""
    price = PRICES.lookup("anthropic", "claude-test")
    last = {"input_tokens": 1000, "output_tokens": 100}
    one = meter_mod.cost_of("anthropic.messages", {"model": "claude-test", "usage": last}, price, "claude-test")
    both = meter_mod.cost_of("anthropic.messages", {"model": "claude-test", "usage": {
        **last, "iterations": [{"type": "message", "input_tokens": 3000, "output_tokens": 50, "model": "claude-test"},
                               {"type": "fallback_message", "input_tokens": 1000, "output_tokens": 100, "model": "claude-other"}]}},
        price, "claude-test")
    assert one.usd == pytest.approx((1000 * 4 + 100 * 20) / 1e6)
    assert both.usd == pytest.approx((4000 * 4 + 150 * 20) / 1e6) and both.tokens.input == 4000
    assert "2 attempts summed" in both.source and "claude-other" in both.source


def test_a_runs_cost_sums_its_entries_and_an_unknown_entry_makes_it_unknown(make):
    m = make()
    with m.run(1.0, system_id="ref", run_id="R1"):
        m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="system_run")
        m.call("openrouter.chat", "x-ai/grok-test", or_body(), purpose="system_run")
    assert m.run_cost("R1").usd == pytest.approx(0.14) and m.run_cost("R1").basis == "measured"
    assert {e.run_id for e in m.ledger.entries()} == {"R1"} and m.run_cost("other") is None
    with m.run(1.0, system_id="ext", run_id="R2"):
        m.record_external(Cost(usd=0.3, basis="estimated", source="x"), purpose="system_run", provider="p", model="m")
        m.record_external(Cost(basis="unknown", source="y"), purpose="system_run", provider="p", model="m")
    total = m.run_cost("R2")
    assert total.basis == "unknown" and total.usd is None and "$0.3000" in total.source


@pytest.mark.parametrize("api,model,body,server", [
    ("anthropic.messages", "claude-test", {"tools": [{"name": "f", "input_schema": {}}]}, False),  # a client tool has no type
    ("anthropic.messages", "claude-test", {"mcp_servers": [{"type": "url", "url": "https://x"}]}, True),
    ("openai.chat", "gpt-test", {"web_search_options": {}}, True),
    ("openai.chat", "gpt-test", {"tools": [{"type": "function", "function": {"name": "f"}}]}, False),
    ("google.generate", "gemini-test", {"tools": [{"google_search": {}}]}, True),
    ("google.generate", "gemini-test", {"tools": [{"functionDeclarations": [{"name": "f"}]}]}, False),
    ("openrouter.chat", "x-ai/grok-test", {"web_search_options": {"search_context_size": "high"}}, True),
])
def test_every_provider_side_tool_is_detected(api, model, body, server):
    assert meter_mod._server_tools(api, model, body) is server


def test_the_server_tool_estimate_counts_searches_and_fetches_not_client_tools():
    price = PRICES.lookup("anthropic", "claude-test")
    base = meter_mod.server_tool_estimate("anthropic.messages", {"tools": [{"type": "web_search_20260209", "max_uses": 1}]},
                                          price, 1000)
    more = meter_mod.server_tool_estimate("anthropic.messages", {"tools": [
        {"type": "web_search_20260209", "max_uses": 1}, {"type": "web_fetch_20260209", "max_uses": 2},
        {"name": "client_fn", "input_schema": {}}]}, price, 1000)
    fetch_cost = 2 * meter_mod.FETCH_TOKENS * price.input / 1e6
    assert more - base == pytest.approx(fetch_cost, rel=0.05)  # plus a few bytes of request; the client tool adds no search
