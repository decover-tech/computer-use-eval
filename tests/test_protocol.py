import json
from datetime import timedelta
from pathlib import Path

import pytest
import yaml

from harness import runner
from harness.adapters.mock import MockAdapter
from harness.adapters.operator import load_capture, operator_sheet
from harness.models import InputFile, SystemManifest
from harness.util import iso, parse_iso
from cueval_helpers import research_rubric


def system(mode="good", **kw):
    return SystemManifest(id="mock", display_name="Mock", surface="offline", mode="adapter", adapter="mock", model_family=["mockA"],
                          verified=True, adapter_args={"mode": mode}, **kw)


def test_draft_task_is_refused_without_allow_draft(tasks, tmp_path):
    with pytest.raises(RuntimeError, match="admission"):
        runner.run_live(tasks["L1"], research_rubric(), system(), MockAdapter(), "long", 1, tmp_path / "runs", tmp_path)


def test_unverified_system_is_refused(tasks, tmp_path):
    s = system()
    s.verified = False
    with pytest.raises(RuntimeError, match="not verified"):
        runner.run_live(tasks["L1"], research_rubric(), s, MockAdapter(), "long", 1, tmp_path / "runs", tmp_path, allow_draft=True)


def test_held_out_runs_only_in_long(tasks, tmp_path):
    t = tasks["L1"].model_copy(update={"split": "held_out"})
    with pytest.raises(RuntimeError, match="Long campaign"):
        runner.run_live(t, research_rubric(), system(), MockAdapter(), "standard", 1, tmp_path / "runs", tmp_path, allow_draft=True)


def test_ineligible_tier_is_refused(tasks, tmp_path):
    with pytest.raises(RuntimeError, match="not eligible"):
        runner.run_live(tasks["L6"], research_rubric(), system(), MockAdapter(), "long", 1, tmp_path / "runs", tmp_path, allow_draft=True)


def test_good_run_builds_bundle_and_records_draft_deviation(tasks, tmp_path):
    rec = runner.run_live(tasks["L1"], research_rubric(), system(), MockAdapter(), "standard", 1, tmp_path / "runs", tmp_path, allow_draft=True)
    d = tmp_path / "runs" / rec.run_id
    assert rec.terminal_state == "completed" and rec.final_message_available and rec.cap_min == 10
    assert (d / "bundle/final_message.md").exists() and (d / "bundle/sources.json").exists() and (d / "raw/prompt.txt").exists()
    assert any(x.startswith("admission:") for x in rec.deviations)
    assert (d / "raw/prompt.txt").read_text() == tasks["L1"].prompt  # exact prompt, byte for byte
    srcs = json.loads((d / "bundle/sources.json").read_text())
    assert {"https://example.org/source-1", "doi:10.1000/xyz123"} <= {s["identifier"] for s in srcs}
    assert parse_iso(rec.deadline_utc) - parse_iso(rec.submit_utc) == timedelta(minutes=10)
    assert rec.blind_id and "mock" not in (d / "bundle/final_message.md").read_text().lower()


def test_timeout_keeps_late_artifact_out_of_bundle(tasks, tmp_path):
    rec = runner.run_live(tasks["L1"], research_rubric(), system("timeout"), MockAdapter(), "standard", 1, tmp_path / "runs", tmp_path, allow_draft=True)
    d = tmp_path / "runs" / rec.run_id
    assert rec.terminal_state == "timed_out" and not rec.final_message_available
    assert [a.late for a in rec.artifacts] == [True] and not list((d / "bundle/artifacts").glob("*"))
    assert (d / "late/partial.md").exists() and "no answer or artifact" in rec.terminal_reason


def test_product_error_stays_in_record(tasks, tmp_path):
    rec = runner.run_live(tasks["L1"], research_rubric(), system("error"), MockAdapter(), "standard", 1, tmp_path / "runs", tmp_path, allow_draft=True)
    assert rec.terminal_state == "product_error"


def test_xlsx_requirement_task_produces_artifact(tasks, tmp_path):
    rec = runner.run_live(tasks["F4"], research_rubric(), system(), MockAdapter(), "standard", 1, tmp_path / "runs", tmp_path, allow_draft=True)
    assert [a.path for a in rec.artifacts] == ["bundle/artifacts/model.xlsx"] and rec.artifacts[0].graded


def test_input_staging_requires_matching_hash(tasks, tmp_path):
    t = tasks["F3"].model_copy(deep=True)
    (tmp_path / "inputs" / "F3").mkdir(parents=True)
    (tmp_path / "inputs" / "F3" / "a.csv").write_text("x")
    t.data_sources.files = [InputFile(name="a.csv", sha256="deadbeef")]
    w = tmp_path / "w"
    w.mkdir()
    assert runner.stage_inputs(t, tmp_path, w) == ["input hash mismatch a.csv"]


def make_capture(tmp_path, submit, late_artifact=False, final_utc=None, delay=0, state="completed"):
    cap = tmp_path / "cap"
    (cap / "artifacts").mkdir(parents=True)
    (cap / "final_message.md").write_text("Answer https://example.org/a")
    (cap / "artifacts" / "memo.docx").write_bytes(b"x")
    avail = submit + timedelta(minutes=11 if late_artifact else 5)
    (cap / "capture.yaml").write_text(yaml.safe_dump({
        "task_id": "L1", "system_id": "mock", "tier": "standard", "repeat": 1, "operator": "op1",
        "submit_utc": iso(submit), "end_utc": iso(submit + timedelta(minutes=12 if late_artifact else 6)),
        "final_message_file": "final_message.md", "final_message_utc": iso(final_utc or submit + timedelta(minutes=6)),
        "artifacts": [{"file": "memo.docx", "available_utc": iso(avail)}],
        "interventions": [{"utc": iso(submit + timedelta(minutes=1)), "kind": "clarification_reply", "text": "ok", "delay_s": delay}],
        "terminal_state": state, "usage": {"cost_usd": 1.5, "basis": "credits"}}))
    return cap


def test_operator_import_excludes_late_work_and_flags_slow_reply(tasks, tmp_path):
    from harness.util import utcnow
    submit = utcnow()
    cap = make_capture(tmp_path, submit, late_artifact=True, final_utc=submit + timedelta(minutes=12), delay=75, state="ran_to_cap")
    c, raw = load_capture(cap)
    rec = runner.finalize(tasks["L1"], system(), c["tier"], 1, raw, tmp_path / "runs")
    assert rec.terminal_state == "timed_out" and not rec.final_message_available
    assert rec.artifacts[0].late and not rec.artifacts[0].graded
    assert any("exceeds 60s" in d for d in rec.deviations) and rec.operator == "op1"
    assert (tmp_path / "runs" / rec.run_id / "late/final_message.md").exists()


def test_operator_import_on_time_run_is_graded(tasks, tmp_path):
    from harness.util import utcnow
    cap = make_capture(tmp_path, utcnow())
    c, raw = load_capture(cap)
    rec = runner.finalize(tasks["L1"], system(), "standard", 1, raw, tmp_path / "runs")
    assert rec.terminal_state == "completed" and rec.artifacts[0].graded and rec.usage["cost_usd"] == 1.5


def test_evaluator_invalid_records_reason(tasks, tmp_path):
    from harness.util import utcnow
    cap = make_capture(tmp_path, utcnow(), state="evaluator_invalid")
    c, raw = load_capture(cap)
    rec = runner.finalize(tasks["L1"], system(), "standard", 1, raw, tmp_path / "runs")
    assert rec.terminal_state == "evaluator_invalid" and rec.invalidation_reason


def test_capture_requires_known_state(tmp_path):
    cap = tmp_path / "c"
    cap.mkdir()
    (cap / "capture.yaml").write_text(yaml.safe_dump({"task_id": "L1", "system_id": "m", "tier": "long", "submit_utc": "2026-01-01T00:00:00Z", "end_utc": "2026-01-01T00:01:00Z", "terminal_state": "great"}))
    with pytest.raises(ValueError, match="terminal_state"):
        load_capture(cap)


def test_operator_sheet_contains_exact_prompt_and_rules(tasks):
    sheet, template = operator_sheet(tasks["L1"], system(), "long", 1, Path("."))
    assert tasks["L1"].prompt in sheet and "30 minutes" in sheet and "Do not suggest sources" in sheet
    assert "Use the assumptions stated in the task" in sheet and yaml.safe_load(template)["task_id"] == "L1"


class _RaisingPaidAdapter(MockAdapter):
    """A run paid outside the meter (like Codex or Decover) that fails before it can report its cost."""
    spend, external_cost = "codex", True

    def execute(self, *a, **kw):
        raise ConnectionError("the vendor went away mid-run")


def test_a_paid_run_that_raises_is_charged_its_unspent_reservation(tasks, tmp_path):
    from harness.meter import get_meter
    with pytest.raises(ConnectionError):
        runner.run_live(tasks["L1"], research_rubric(), system(), _RaisingPaidAdapter(), "standard", 1, tmp_path / "runs",
                        tmp_path, allow_draft=True)
    meter = get_meter()
    [e] = meter.ledger.entries()
    assert e.basis == "estimated" and e.usd == runner.run_cap(_RaisingPaidAdapter(), system()) > 0
    assert "ConnectionError" in e.source and not meter.ledger.holds()
