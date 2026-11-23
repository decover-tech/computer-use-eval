"""M2.6: v2 API reference runs state the metered cost (the ledger's figure), legacy runs keep their own."""
import pytest

from harness import meter
from harness.adapters import api_reference
from harness.models import RunSpec, SystemManifest, Task, load_system

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
REPLY = {"output": [{"type": "web_search_call"}, {"type": "message", "content": [{"type": "output_text", "text": "Six years."}]}],
         "usage": {"input_tokens": 10_000, "output_tokens": 500}}


def _task():
    return Task(id="X1", persona="Legal", type="C", brief="b", prompt="q", data_class="public", schema_version=3,
                run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}))


@pytest.fixture(autouse=True)
def _budget(fake_keys, monkeypatch):
    monkeypatch.setattr(meter, "_post", lambda *a, **k: REPLY)
    with meter.get_meter().run(15, system_id="openai-api"):
        yield


def test_a_v2_reference_reports_the_metered_cost(tmp_path):
    system = load_system(ROOT / "systems/openai-api.yaml")
    result = api_reference.OpenAIResponsesAdapter().execute(_task(), system, tmp_path, 60, tmp_path / "raw", "q")
    p = meter.get_meter().prices.lookup("openai", "gpt-6.2-astra")
    expected = (10_000 * p.input + 500 * p.output) / 1e6 + p.web_search
    assert result.usage["cost_usd"] == round(expected, 4) and result.usage["cost_basis"] == "estimated"
    [entry] = meter.get_meter().ledger.entries()
    assert entry.usd == pytest.approx(expected) and entry.model == "gpt-6.2-astra"


def test_a_legacy_reference_keeps_its_own_usage_report(tmp_path):
    legacy = SystemManifest(id="gpt-api", display_name="GPT API", surface="api", mode="adapter", adapter="openai_responses",
                            adapter_args={"model": "gpt-5.6-sol"})
    result = api_reference.OpenAIResponsesAdapter().execute(_task(), legacy, tmp_path, 60, tmp_path / "raw", "q")
    assert "cost_basis" not in result.usage and result.usage["basis"] == "API usage x OpenAI list price"
