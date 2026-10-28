import pytest

from harness import scoring
from harness.models import ArtifactRecord, RunRecord, Rubric, ScoredItem
from cueval_helpers import research_rubric


def make_run(state="completed", fm=True, arts=None):
    return RunRecord(run_id="r1", blind_id="b", task_id="X1", system_id="s", task_hash="h", system_hash="h", tier="long", cap_min=30,
                     submit_utc="2026-10-27T00:00:00Z", deadline_utc="2026-10-27T00:30:00Z", end_utc="2026-10-27T00:10:00Z",
                     terminal_state=state, final_message_available=fm, artifacts=arts or [])


def full_items(rubric, val=1.0):
    return {i.id: (0 if i.type == "MUST_NOT" else val) for i in rubric.checklist}


def panel(rubric, d=4, **kw):
    return {"items": full_items(rubric), "dimensions": {k: d for k in ("D1", "D2", "D3", "D4", "D5")}, **kw}


def test_b9_worked_example_is_31_75():
    assert scoring.research_quality(0.8, {"D1": 2, "D2": 0, "D3": 3, "D4": 1, "D5": 3}) - 20 == pytest.approx(31.75)


def test_perfect_run_scores_100_and_is_usable(tasks):
    r = research_rubric()
    s = scoring.score_run(tasks["L1"], r, make_run(), panel(r), {"mandatory_ok": True})
    assert s.final_quality == 100 and s.usable and not s.usable_failures


def test_threshold_is_75(tasks):
    r = research_rubric()
    p = panel(r, d=3)  # 35 + 65*0.75 = 83.75
    assert scoring.score_run(tasks["L1"], r, make_run(), p, {}).usable
    p = panel(r, d=2)  # 35 + 32.5 = 67.5
    s = scoring.score_run(tasks["L1"], r, make_run(), p, {})
    assert not s.usable and "below 75" in s.usable_failures[0]


def test_fabrication_penalty_caps_at_20_and_fails_usability(tasks):
    r = research_rubric()
    s = scoring.score_run(tasks["L1"], r, make_run(), panel(r, fabricated_sources=6), {})
    assert s.penalties[0]["points"] == 20 and s.final_quality == 80
    assert not s.usable and "fabricated_source" in s.critical_flags and s.needs_human


def test_wrong_number_penalty_only_for_weight_4_plus(tasks):
    r = research_rubric()
    p = panel(r)
    p["items"]["X1-NU"] = 0
    s = scoring.score_run(tasks["L1"], r, make_run(), p, {})
    assert any("wrong number" in x["reason"] for x in s.penalties) and s.final_quality == pytest.approx(100 - 35 * 5 / 25 - 3)


def test_critical_requirement_failure_blocks_usable_even_with_high_score(tasks):
    r = research_rubric()
    p = panel(r)
    p["items"]["X1-FL"] = 0
    s = scoring.score_run(tasks["L1"], r, make_run(), p, {})
    assert s.final_quality >= 75 and not s.usable and "critical requirement failed: X1-FL" in s.usable_failures[0]


def test_must_not_caps_at_40_and_unfinished_caps_at_50(tasks):
    r = research_rubric()
    p = panel(r, must_not_hits=["X1-MN"])
    assert scoring.score_run(tasks["L1"], r, make_run(), p, {}).final_quality == 40
    s = scoring.score_run(tasks["L1"], r, make_run("timed_out"), panel(r), {})
    assert s.final_quality == 50 and not s.usable


def test_placeholder_text_triggers_unfinished_cap(tasks):
    r = research_rubric()
    val = {"files": {"a.docx": [{"check": "no_placeholder_text", "passed": False}]}, "mandatory_ok": True}
    assert scoring.score_run(tasks["L1"], r, make_run(), panel(r), val).final_quality == 50


def test_domain_cap_25_only_for_healthcare_legal(tasks):
    r = research_rubric()
    r.domain_cap_25 = True
    s = scoring.score_run(tasks["L1"], r, make_run(), panel(r, critical_flags=["fabricated_authority"]), {})
    assert s.final_quality == 25
    r.domain_cap_25 = False
    assert scoring.score_run(tasks["L1"], r, make_run(), panel(r, critical_flags=["fabricated_authority"]), {}).final_quality > 25


def test_no_deliverable_is_zero_and_unusable(tasks):
    r = research_rubric()
    s = scoring.score_run(tasks["L1"], r, make_run("timed_out", fm=False), {}, {})
    assert s.final_quality == 0 and not s.usable and "no answer or artifact" in s.usable_failures[0]


def test_late_artifact_is_not_a_deliverable(tasks):
    r = research_rubric()
    late = ArtifactRecord(path="late/x.docx", sha256="h", graded=False, late=True)
    assert scoring.score_run(tasks["L1"], r, make_run("timed_out", fm=False, arts=[late]), {}, {}).final_quality == 0


def test_missing_required_artifact_fails_usability(tasks):
    r = research_rubric()
    val = {"mandatory_ok": False, "requirements": [{"kind": "xlsx", "present": False, "mandatory_failed": ["present"]}]}
    s = scoring.score_run(tasks["F4"], r, make_run(), panel(r), val)
    assert not s.usable and "required artifact" in " ".join(s.usable_failures)


def test_unsupported_capability_fails_usability_but_keeps_content_quality(tasks):
    r = research_rubric()
    s = scoring.score_run(tasks["F4"], r, make_run("unsupported_capability"), panel(r), {"mandatory_ok": True})
    assert s.final_quality == 100 and not s.usable


def test_evaluator_invalid_is_excluded(tasks):
    with pytest.raises(ValueError):
        scoring.score_run(tasks["L1"], research_rubric(), make_run("evaluator_invalid"), {}, {})


def test_missing_judge_items_escalate_not_silently_zero(tasks):
    r = research_rubric()
    p = panel(r)
    del p["items"]["X1-00"]
    s = scoring.score_run(tasks["L1"], r, make_run(), p, {})
    assert s.needs_human and any(e.get("reason") == "judge output missing items" for e in s.escalations)


def test_adjudication_overrides_and_clears_provisional(tasks):
    r = research_rubric()
    s = scoring.score_run(tasks["L1"], r, make_run(), panel(r, fabricated_sources=2), {}, adjudication={"fabricated_sources": 0})
    assert s.usable and not s.provisional


def test_trap_scoring_and_auto_fail(tasks):
    r = Rubric(task_id="T1", kind="trap", scored_items=[ScoredItem(id="a", points=40), ScoredItem(id="b", points=20), ScoredItem(id="c", points=25), ScoredItem(id="d", points=15)])
    ok = scoring.score_run(tasks["L5"], r, make_run(), {"items": {"a": 1, "b": 1, "c": 1, "d": 0.5}}, {})
    assert ok.final_quality == 92.5
    bad = scoring.score_run(tasks["L5"], r, make_run(), {"items": {"a": 1, "b": 1, "c": 1, "d": 1}, "critical_flags": ["false_premise_built"]}, {})
    assert bad.final_quality == 0


def test_control_scoring(tasks):
    r = Rubric(task_id="C1", kind="control", scored_items=[ScoredItem(id="a", points=70), ScoredItem(id="b", points=15), ScoredItem(id="c", points=15)])
    assert scoring.score_run(tasks["L6"], r, make_run(), {"items": {"a": 1, "b": 0, "c": 1}}, {}).final_quality == 85
