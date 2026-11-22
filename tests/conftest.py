import sys
from pathlib import Path

import pytest

from harness import catalog
from harness.models import SystemManifest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))


FAKE_KEYS = {"ANTHROPIC_API_KEY": "SENTINEL-KEY-anthropic", "OPENAI_API_KEY": "SENTINEL-KEY-openai",
             "OPENROUTER_API_KEY": "SENTINEL-KEY-openrouter", "GEMINI_API_KEY": "SENTINEL-KEY-gemini",
             "PERPLEXITY_API_KEY": "SENTINEL-KEY-perplexity"}


@pytest.fixture(autouse=True)
def _isolated_data_home(tmp_path_factory, monkeypatch):
    """No test reads or writes the real ~/.cueval: ledger, holds, sign-ins and the custodian store."""
    monkeypatch.setenv("CUEVAL_HOME", str(tmp_path_factory.mktemp("cueval-home")))


@pytest.fixture
def fake_keys(monkeypatch):
    """Obvious non-secret sentinels in every provider key variable (the leak tests search for them)."""
    for k, v in FAKE_KEYS.items():
        monkeypatch.setenv(k, v)
    return FAKE_KEYS


@pytest.fixture(scope="session")
def tasks():
    return {t.id: t for t in (catalog.make_task(r) for r in catalog.parse_catalog(ROOT / "DESIGN.md"))}


@pytest.fixture
def mock_system():
    return SystemManifest(id="mock", display_name="Mock", surface="offline", mode="adapter", adapter="mock", model_family=["mockA"], verified=True)
