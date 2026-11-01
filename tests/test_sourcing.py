"""How each system sources its answers: labels, rates and the cache."""
import json
from types import SimpleNamespace

from harness.analysis import sourcing
from harness.models import RunSpec, Task


def _task():
    return Task(id="X1", persona="Legal", type="C", brief="b", prompt="What is the rule?",
                run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}))


class FakeJudge:
    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def version(self):
        return "fake:1"

    def complete(self, system, user):
        self.calls.append(user)
        return json.dumps(self.reply)


def _score(pairs, rate=0.9, fabricated=()):
    return SimpleNamespace(support={"pairs": pairs, "support_rate": rate, "suspected_fabricated": list(fabricated)})


PAIRS = [
    {"claim": "The statute sets a two-year limit.", "url": "https://leg.example/code/335"},
    {"claim": "The statute sets a two-year limit.", "url": "https://blog.example/limits"},
    {"claim": "Courts read the rule narrowly.", "url": "https://blog.example/limits"},
    {"claim": "The code was amended in 2025.", "url": "https://copies.example/code-335"},
]
REPLY = {
    "sources": [{"n": 1, "standing": "primary", "title_ok": True}, {"n": 2, "standing": "commentary", "title_ok": True},
                {"n": 3, "standing": "copy", "title_ok": False}],
    "claims": [{"i": 0, "primary_expected": True}, {"i": 1, "primary_expected": True},
               {"i": 2, "primary_expected": False}, {"i": 3, "primary_expected": True}],
    "gaps": 2,
}


def test_a_claim_sourced_from_any_primary_counts_as_primary_and_copies_do_not(tmp_path):
    run = SimpleNamespace(run_id="r1", task_id="X1", system_id="s")
    judge = FakeJudge(REPLY)
    labels = sourcing.judge_run(tmp_path, run, _score(PAIRS), _task(), judge)
    m = sourcing.metrics(labels, _score(PAIRS), {})
    assert m["sources"] == 3
    assert m["primary_share"] == round(1 / 3, 3) and m["weak_share"] == round(1 / 3, 3) and m["copy_share"] == round(1 / 3, 3)
    # Two claims expect a primary; the limit cites one beside a blog, the amendment only a copy.
    assert m["secondary_for_primary"] == 0.5
    assert m["gaps"] == 2 and m["support"] == 0.9 and m["fabricated"] == 0


def test_a_run_is_judged_once_and_its_labels_are_reused(tmp_path):
    run = SimpleNamespace(run_id="r1", task_id="X1", system_id="s")
    judge = FakeJudge(REPLY)
    sourcing.judge_run(tmp_path, run, _score(PAIRS), _task(), judge)
    sourcing.judge_run(tmp_path, run, _score(PAIRS), _task(), judge)
    assert len(judge.calls) == 1


def test_an_unknown_label_from_the_judge_is_unknown_and_a_run_without_pairs_is_left_out(tmp_path):
    run = SimpleNamespace(run_id="r2", task_id="X1", system_id="s")
    judge = FakeJudge({"sources": [{"n": 1, "standing": "official website"}], "claims": [], "gaps": 0})
    labels = sourcing.judge_run(tmp_path, run, _score(PAIRS[:1]), _task(), judge)
    assert labels["sources"]["https://leg.example/code/335"]["standing"] == "unknown"
    assert sourcing.judge_run(tmp_path, SimpleNamespace(run_id="r3", task_id="X1", system_id="s"), _score([]), _task(), judge) is None


def test_decover_reading_and_titles_come_from_its_own_run_record(tmp_path):
    raw = tmp_path / "runs" / "r1" / "raw"
    raw.mkdir(parents=True)
    citations = [
        {"origin": "web", "url": "https://leg.example/a", "displayName": "Civil Code section 335 — limitations", "snippet": "x" * 5000},
        {"origin": "web", "url": "https://leg.example/b", "displayName": "EN EN", "snippet": "short"},
        {"origin": "web", "url": "https://leg.example/c", "displayName": "Statute text", "readState": "read", "snippet": ""},
        {"origin": "matter", "displayName": "complaint.pdf"},
    ]
    record = {"run": {"checkpoint": {"citations": citations, "method": {"pagesRead": 7, "webSearches": 20}, "support": {"rate": 0.8}}}}
    (raw / "run.json").write_text(json.dumps(record))
    facts = sourcing._decover_facts(tmp_path / "runs" / "r1")
    assert facts["read_share"] == round(2 / 3, 3)
    assert facts["pages_read"] == 7 and facts["searches"] == 20 and facts["product_support"] == 0.8
    assert facts["poor_titles"] == round(1 / 3, 3)


def test_poor_titles_are_judged_by_shape():
    for title in ("", "EN EN", "https://x.example/a", "report.pdf", "12345", "leg.example", "Home"):
        assert sourcing.poor_title(title, "https://leg.example/a"), title
    for title in ("Civil Code § 1798.82 — breach notification", "FOMC statement, 29 October 2026"):
        assert not sourcing.poor_title(title, "https://leg.example/a"), title
