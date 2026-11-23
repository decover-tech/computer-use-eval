"""M2.8: the capability matrix: every item answered with evidence or unknown with a reason; coverage; rendering."""
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from harness import capabilities as cap, cli
from harness.contracts import CapabilityCheck, Fact, SystemCapabilities

NOW = datetime(2026, 11, 23, tzinfo=timezone.utc)


def test_the_catalog_has_the_twelve_ux_checks_and_the_preflight_facts():
    c = cap.catalog()
    assert len(c.ux) == 12 and {"live_web", "upload_max_mb", "cancellation"} <= {f.id for f in c.facts}


def test_a_started_row_explains_every_item():
    row = cap.start_row("x", "not yet checked")
    assert not cap.missing(row, cap.catalog()) and set(row.unknown.values()) == {"not yet checked"}


def test_rows_refuse_unexplained_unknowns_and_double_answers():
    with pytest.raises(ValidationError, match="needs a reason"):
        SystemCapabilities(system_id="x", checked_utc=NOW, checked_by="t", unknown={"stop": " "})
    with pytest.raises(ValidationError, match="both answered and unknown"):
        SystemCapabilities(system_id="x", checked_utc=NOW, checked_by="t", ux={"stop": CapabilityCheck(value="yes", evidence="s.png")},
                           unknown={"stop": "later"})
    with pytest.raises(ValidationError):
        Fact(value="yes", evidence="")


def test_coverage_counts_yes_over_applicable():
    row = SystemCapabilities(system_id="x", checked_utc=NOW, checked_by="t", ux={
        "stop": CapabilityCheck(value="yes", evidence="a.png"), "queue_question": CapabilityCheck(value="no", evidence="b.png"),
        "plan_visible": CapabilityCheck(value="n/a", evidence="CLI")})
    assert cap.coverage(row) == (1, 11)
    row.ux["queue_question"] = CapabilityCheck(value="yes", evidence="tests/test_x.py", evidence_kind="fake")
    assert cap.coverage(row) == (1, 11)  # handled on a fake is not shown on the product


def test_render_marks_fake_only_evidence():
    row = cap.start_row("sys-f", "later")
    row.unknown.pop("cancellation")
    row.facts["cancellation"] = Fact(value="yes", evidence="tests/test_decover_v2.py", evidence_kind="fake")
    cap.save_row(row)
    text = cap.render(["sys-f"])
    assert "| yes (fake only) |" in text and "sys-f 0/12 (12 not yet known)" in text


def test_render_marks_unknowns_with_their_reasons():
    cap.save_row(cap.start_row("sys-a", "stage sign-in pending"))
    row = SystemCapabilities(system_id="sys-b", checked_utc=NOW, checked_by="t",
                             facts={"live_web": Fact(value="yes", evidence="run r1")},
                             unknown={i.id: "later" for i in cap.catalog().facts + cap.catalog().ux if i.id != "live_web"})
    cap.save_row(row)
    text = cap.render(["sys-a", "sys-b", "sys-c"])
    assert "| Searches and reads the live web | unknown* | yes | no row |" in text
    assert "- sys-a / live_web: stage sign-in pending" in text


def test_preflight_starts_a_row_for_an_operator_system(capsys):
    assert cli.main(["systems", "preflight", "--system", "claude-cowork"]) == 0
    row = cap.load_row("claude-cowork")
    assert row is not None and all("operator" in r for r in row.unknown.values())
