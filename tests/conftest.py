import sys
from pathlib import Path

import pytest

from harness import catalog
from harness.models import SystemManifest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def tasks():
    return {t.id: t for t in (catalog.make_task(r) for r in catalog.parse_catalog(ROOT / "DESIGN.md"))}


@pytest.fixture
def mock_system():
    return SystemManifest(id="mock", display_name="Mock", surface="offline", mode="adapter", adapter="mock", model_family=["mockA"], verified=True)
