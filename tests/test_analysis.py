import math

import pytest

from harness import budget
from harness.analysis import stats, agreement, report
from harness.analysis.aggregate import select, to_data


def synth(p_a, p_b, n_tasks=2, reps=3):
    """Two systems over 11 personas x 2 tasks x 3 repeats; deterministic pattern with given success counts."""
    d = {"A": {}, "B": {}}
    for pi in range(11):
        for s, p in (("A", p_a), ("B", p_b)):
            d[s][f"P{pi}"] = {f"T{pi}{t}": [1.0 if (r + t + pi) % 10 < p * 10 else 0.0 for r in range(reps)] for t in range(n_tasks)}
    return d


def test_macro_averages_repeats_then_tasks_then_personas():
    d = {"P1": {"t1": [1, 0], "t2": [1, 1]}, "P2": {"t3": [0, 0]}}
    assert stats.macro(d) == pytest.approx(((0.5 + 1) / 2 + 0) / 2)


def test_bootstrap_is_reproducible_and_detects_a_large_gap():
    d = synth(0.9, 0.2)
    a = stats.paired_hierarchical_bootstrap(d, "A", n=500, seed=3)
    b = stats.paired_hierarchical_bootstrap(d, "A", n=500, seed=3)
    assert a == b
    diff = a["differences"]["B"]
    assert diff["diff"] > 0.4 and diff["ci95"][0] > 0 and diff["p_boot"] < 0.05


def test_bootstrap_no_gap_gives_ci_covering_zero():
    d = synth(0.5, 0.5)
    r = stats.paired_hierarchical_bootstrap(d, "A", n=500, seed=1)["differences"]["B"]
    assert r["diff"] == 0 and r["ci95"][0] <= 0 <= r["ci95"][1]


def test_bootstrap_only_uses_tasks_every_system_has():
    d = synth(0.5, 0.5)
    del d["B"]["P0"]["T00"]
    assert stats.paired_hierarchical_bootstrap(d, "A", n=50, seed=1)["tasks"] == 21


def test_holm_and_spearman_and_kappa_and_icc():
    assert stats.holm({"a": .01, "b": .02, "c": .04}) == pytest.approx({"a": .03, "b": .04, "c": .04})
    assert stats.spearman([1, 2, 3, 4, 5], [5, 6, 7, 8, 7]) == pytest.approx(0.8208, abs=1e-3)
    assert stats.weighted_kappa([0, 1, 2, 3, 4], [0, 1, 2, 3, 4]) == 1.0
    assert stats.weighted_kappa([0, 1, 2, 3, 4], [4, 3, 2, 1, 0]) < 0
    assert stats.icc_2_1([[1, 1], [2, 2], [3, 3]]) == pytest.approx(1.0)
    assert stats.icc_2_1([[1, 5], [2, 1], [3, 4], [4, 2]]) < 0.5


def test_calibration_gate():
    good = agreement.calibrate([(i % 5, i % 5) for i in range(30)], [(60 + i, 61 + i) for i in range(10)])
    assert good["passes"] and good["icc_variant"].startswith("ICC(2,1)")
    bad = agreement.calibrate([(i % 5, (i * 3) % 5) for i in range(30)], [(60 + i, 90 - i) for i in range(10)])
    assert not bad["passes"]


def test_budget_matches_design_section_9():
    b = budget.core_budget()
    assert b["core_runs"] == 440 and b["core_agent_hours"] == 190.67
    assert b["smoke_pass_hours_per_system"] == 2.75 and b["standard_pass_hours_per_system"] == 3.67
    assert budget.core_budget(systems=3)["core_runs"] == 330


def row(system, task, persona, shape, usable, quality, state="completed", rep=1, cost=None, **kw):
    r = {"run_id": f"{system}{task}{rep}", "system": system, "task": task, "persona": persona, "type": "R", "shape": shape, "split": "held_out",
         "tier": "long", "repeat": rep, "track": "core", "state": state, "excluded": state == "evaluator_invalid", "replaces": None, "scored": True,
         "quality": quality, "usable": usable, "critical": False, "provisional": False, "artifact_ok": True, "interventions": 0, "cost_usd": cost,
         "cost_basis": "usd", "minutes": 20.0, "items": {f"{task}-01": 0}, "late_artifacts": 0}
    r.update(kw)
    return r


def test_report_separates_depth_and_breadth_and_handles_costs():
    rows = []
    for pi in range(4):
        for shape in ("depth", "breadth"):
            for s, u in (("decover", 1.0), ("other", 0.0)):
                for rep in (1, 2):
                    rows.append(row(s, f"{shape[0]}{pi}", f"P{pi}", shape, u, 80 if u else 40, rep=rep, cost=2.0 if s == "decover" else None))
    rows.append(row("other", "x", "P0", "depth", None, None, state="evaluator_invalid", scored=False))
    text = report.build_report(rows, "decover", resamples=200, seed=1)
    assert "Depth tasks (headline)" in text and "Breadth tasks (reported beside it)" in text
    assert "Holm-adjusted" in text and "evaluator_invalid" in text
    assert "undefined" in text  # 'other' has zero usable runs: cost per usable is undefined, not zero
    assert "1 excluded" in text or "1 excluded as evaluator_invalid" in text


def test_report_flags_provisional_scores():
    rows = [row("decover", "a", "P0", "depth", 1.0, 90, provisional=True), row("other", "a", "P0", "depth", 0.0, 10)]
    assert "provisional" in report.build_report(rows, "decover", resamples=50, seed=1)


def test_tier_correlation_gate():
    rows = []
    for i, (q10, q30) in enumerate([(10, 20), (30, 40), (50, 60), (70, 80), (90, 95)]):
        rows += [row("s", f"t{i}", "P", "depth", 0.0, q10, tier="standard"), row("s", f"t{i}", "P", "depth", 0.0, q30, tier="long")]
    assert report.tier_correlation(rows)["s"]["passes"]
    rows = [r for r in rows]
    for r in rows:
        if r["tier"] == "long":
            r["quality"] = 100 - r["quality"]
    assert not report.tier_correlation(rows)["s"]["passes"]


def test_unscored_runs_cannot_slip_into_analysis():
    r = row("a", "t", "P", "depth", None, None, scored=False)
    with pytest.raises(ValueError, match="no score"):
        to_data([r], "usable")
