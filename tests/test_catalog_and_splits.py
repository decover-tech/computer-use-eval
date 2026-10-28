from collections import Counter

import pytest

from harness import catalog, splits
from harness.models import default_tiers


def test_catalog_has_66_core_tasks(tasks):
    assert len(tasks) == 66
    assert Counter(t.type for t in tasks.values()) == {k: 11 for k in "RMFATC"}


def test_one_breadth_task_per_persona(tasks):
    b = Counter(t.persona for t in tasks.values() if t.work_shape == "breadth")
    assert len(b) == 11 and set(b.values()) == {1}
    assert all(t.work_shape is None for t in tasks.values() if t.type in "TC")


def test_tier_caps():
    assert default_tiers("C") == (["smoke"], {"smoke": 5})
    assert default_tiers("T")[1] == {"smoke": 10, "long": 30}
    assert default_tiers("R")[1] == {"standard": 10, "long": 30}


def test_placeholders_listed_and_drafts_are_not_admitted(tasks):
    assert "[drug]" in tasks["H6"].placeholders
    assert all(t.status == "draft" and t.prompt_status == "auto_drafted" for t in tasks.values())


def test_prompts_carry_as_of_ledger_and_final_message(tasks):
    p = tasks["L1"].prompt
    assert "As of 2026-10-27" in p and "source ledger" in p and "final message" in p
    assert "source ledger" not in tasks["L6"].prompt  # controls do not require a ledger


def test_spreadsheet_tasks_require_xlsx(tasks):
    assert [a.kind for a in tasks["F4"].required_artifacts][:1] == ["xlsx"]


@pytest.mark.parametrize("seed", [1, 7, 20261027, 99999])
def test_allocation_constraints(tasks, seed):
    a = splits.allocate(list(tasks.values()), seed)
    held = [tasks[i] for i in a["held_out"]]
    assert len(held) == 22 and Counter(t.type for t in held) == {"R": 6, "M": 5, "F": 5, "A": 6}
    assert Counter(t.persona for t in held) == {p: 2 for p in {t.persona for t in tasks.values()}}
    assert sum(t.work_shape == "breadth" for t in held) >= 6
    assert len(a["dev_research_pilot"]) == 22 and len(a["dev_smoke"]) == 22
    assert not set(a["held_out"]) & set(a["dev_research_pilot"])
    assert splits.check_family_leakage(list(tasks.values()), a) == []


def test_allocation_is_reproducible(tasks):
    ts = list(tasks.values())
    assert splits.allocate(ts, 5) == splits.allocate(ts, 5)
    assert splits.allocate(ts, 5)["held_out"] != splits.allocate(ts, 6)["held_out"]
