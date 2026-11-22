"""M2.7: operator packs, import with completeness checks, qualification packs, and the locked app driver."""
import json

import pytest
import yaml

from harness import cli, operator_pack as op
from harness.home import home
from harness.models import InputFile, RunSpec, SystemManifest, Task, load_system
from harness.runner import finalize

ROOT = op.REPO
PROMPT = "Compare the two policies line by line.\n\nAs of 2026-10-27. Cite a locator for every claim. ünïcode ok"


@pytest.fixture
def perplexity():
    return load_system(ROOT / "systems/perplexity-computer.yaml")


@pytest.fixture
def task(tmp_path):
    (tmp_path / "tasks" / "inputs" / "OP-1").mkdir(parents=True)
    (tmp_path / "tasks" / "inputs" / "OP-1" / "policy-a.txt").write_text("Policy A")
    t = Task(id="OP-1", persona="Legal", type="F", brief="b", prompt=PROMPT, data_class="synthetic", schema_version=3,
             run=RunSpec(eligible_tiers=["long"], caps_min={"long": 30}))
    t.data_sources.files = [InputFile(name="policy-a.txt")]
    return t


def _pack(task, system, tmp_path):
    return op.make_pack(task, system, tmp_path / "packs", tasks_dir=tmp_path / "tasks", tier="long")


def _fill(pack, **overrides):
    cap = pack / "capture"
    (cap / "final_message.md").write_text("Policy A is stricter [1].\n\nSources\n[1] https://example.org/a")
    (cap / "sources.txt").write_text("https://example.org/a\n")
    (cap / "screens" / "finished.png").write_bytes(b"\x89PNG")
    (cap / "recording.mp4").write_bytes(b"\x00")
    form = yaml.safe_load((cap / "import.yaml").read_text())
    form.update({"operator": "op-1", "submit_utc": "2026-12-01T10:00:00Z", "first_progress_utc": "2026-12-01T10:00:04Z",
                 "first_content_utc": "2026-12-01T10:02:00Z", "end_utc": "2026-12-01T10:09:30Z", "plan_shown": "Max",
                 "mode_shown": "Computer", "model_shown": "not shown", "app_version": "web 2026.11",
                 "replies": [{"utc": "2026-12-01T10:01:00Z", "question": "Which policy?", "reply": "Both.", "delay_s": 12}]})
    form.update(overrides)
    (cap / "import.yaml").write_text(yaml.safe_dump(form))


def test_a_pack_holds_the_exact_prompt_inputs_and_script(task, perplexity, tmp_path):
    pack = _pack(task, perplexity, tmp_path)
    assert (pack / "PROMPT.txt").read_bytes() == PROMPT.encode()
    run = yaml.safe_load((pack / "RUN.yaml").read_text())
    assert run["cap_minutes"] == 30 and run["inputs"][0]["name"] == "policy-a.txt" and len(run["inputs"][0]["sha256"]) == 64
    assert (pack / "inputs" / "policy-a.txt").read_text() == "Policy A"
    assert run["default_reply"] == op.DEFAULT_REPLY and run["capture"] == op.CAPTURE_CHECKLIST
    assert yaml.safe_load((pack / "capture" / "import.yaml").read_text())["uploaded"] == ["policy-a.txt"]


def test_a_competitor_pack_refuses_decover_only_material(task, perplexity, tmp_path):
    task.data_class = "decover_only"
    with pytest.raises(op.OperatorError, match="receives only public or synthetic"):
        _pack(task, perplexity, tmp_path)


def test_a_complete_capture_imports_as_a_bundle_with_ux_and_settings(task, perplexity, tmp_path):
    pack = _pack(task, perplexity, tmp_path)
    _fill(pack)
    raw = op.import_pack(pack, task, perplexity)
    rec = finalize(task, perplexity, "long", 1, raw, tmp_path / "runs")
    run_dir = tmp_path / "runs" / rec.run_id
    ux = json.loads((run_dir / "bundle" / "ux.json").read_text())
    assert (ux["t_first_progress_s"], ux["t_first_content_s"], ux["t_deliverable_s"]) == (4.0, 120.0, 570.0)
    assert ux["source"] == "operator" and ux["clarifications"] == 1 and ux["precision_s"] == 2.0
    run = json.loads((run_dir / "run.json").read_text())
    assert run["settings_observed"]["plan_shown"] == "Max" and run["ux_ref"] == "bundle/ux.json"
    assert run["pins"]["app_version"] == "web 2026.11" and run["pins"]["model_routing"] == []
    assert rec.terminal_state == "completed" and "example.org/a" in (run_dir / "bundle" / "final_message.md").read_text()


@pytest.mark.parametrize("damage,expected", [
    (lambda p: (p / "capture" / "recording.mp4").unlink(), "screen recording is missing"),
    (lambda p: (p / "capture" / "final_message.md").write_text(""), "final_message.md is missing or empty"),
    (lambda p: (p / "capture" / "sources.txt").unlink(), "sources.txt is missing"),
    (lambda p: (p / "capture" / "screens" / "finished.png").unlink(), "screens/ needs at least"),
])
def test_an_incomplete_capture_is_refused_with_the_reason(task, perplexity, tmp_path, damage, expected):
    pack = _pack(task, perplexity, tmp_path)
    _fill(pack)
    damage(pack)
    with pytest.raises(op.OperatorError) as e:
        op.import_pack(pack, task, perplexity)
    assert any(expected in p for p in e.value.problems)


def test_every_form_problem_is_listed_at_once(task, perplexity, tmp_path):
    pack = _pack(task, perplexity, tmp_path)
    _fill(pack, operator="", first_content_utc="2026-12-01T09:00:00Z", uploaded=[], terminal_state="done")
    with pytest.raises(op.OperatorError) as e:
        op.import_pack(pack, task, perplexity)
    text = " | ".join(e.value.problems)
    for needle in ("operator is required", "times must run", "uploaded must list exactly", "terminal_state must be one of"):
        assert needle in text


def test_a_slow_reply_and_off_script_actions_become_deviations(task, perplexity, tmp_path):
    pack = _pack(task, perplexity, tmp_path)
    _fill(pack, outside_script_actions=1,
          replies=[{"utc": "2026-12-01T10:01:00Z", "question": "Which?", "reply": "Both.", "delay_s": 95}])
    raw = op.import_pack(pack, task, perplexity)
    assert any("95s exceeds 60s" in d for d in raw.deviations) and any("outside the script" in d for d in raw.deviations)


def test_stopped_at_cap_is_a_timeout_with_its_captured_answer(task, perplexity, tmp_path):
    pack = _pack(task, perplexity, tmp_path)
    _fill(pack, terminal_state="stopped_at_cap")
    assert op.import_pack(pack, task, perplexity).state == "timed_out"


def test_qualification_writes_six_practice_packs(perplexity, tmp_path):
    packs = op.make_qualification(perplexity, tmp_path / "qualify")
    assert [p.name.split("__")[0] for p in packs] == [t.id for t in op.practice_tasks()]
    assert (packs[4] / "inputs" / "broken.pdf").exists() and (packs[5] / "inputs" / "WRONG-FILE.txt").exists()
    assert all("practice" in yaml.safe_load((p / "RUN.yaml").read_text()) for p in packs)


def test_the_cli_imports_a_pack_into_the_data_home(task, perplexity, tmp_path, capsys, monkeypatch):
    pack = _pack(task, perplexity, tmp_path)
    _fill(pack, operator="")
    monkeypatch.setattr(cli, "load_tasks", lambda dirs: {"OP-1": task})
    assert cli.main(["operator", "import", str(pack)]) == 1
    assert "not imported; fix these" in capsys.readouterr().out
    _fill(pack)
    assert cli.main(["operator", "import", str(pack)]) == 0
    assert any((home().data / "runs").iterdir())


def test_an_agent_may_drive_decover_but_not_a_competitor_without_permission(tmp_path):
    competitor = SystemManifest(id="perplexity-computer", display_name="P", surface="app", mode="adapter", adapter="browser",
                                adapter_args={"browser": {"start_url": "https://www.perplexity.ai/"}})
    assert op.driving_allowed(competitor, tmp_path / "none.yaml")[0] is False
    granted = tmp_path / "permissions.yaml"
    granted.write_text(yaml.safe_dump({"permissions": [{"vendor": "Perplexity", "system_ids": ["perplexity-computer"],
                                                        "granted_by": "Vendor counsel", "date": "2026-12-01", "evidence": "mail"}]}))
    assert op.driving_allowed(competitor, granted)[0] is True
    ours = SystemManifest(id="decover-web-ui", display_name="D", surface="web", mode="adapter", adapter="browser", label="Decover",
                          adapter_args={"browser": {"start_url": "https://staging.decover.ai/"}})
    assert op.driving_allowed(ours, tmp_path / "none.yaml")[0] is True
    # The label is not trusted: a vendor's app labelled "Decover", or a Decover label with no start page, is a competitor.
    for start in ("https://www.perplexity.ai/", "https://decover.ai.example.com/", None):
        mislabelled = SystemManifest(id="x", display_name="X", surface="web", mode="adapter", adapter="browser", label="Decover",
                                     adapter_args={"browser": {"start_url": start}} if start else {})
        assert op.driving_allowed(mislabelled, tmp_path / "none.yaml")[0] is False, start
    fixture = SystemManifest(id="fake", display_name="F", surface="x", mode="adapter", adapter="browser",
                             adapter_args={"browser": {"start_url": "http://127.0.0.1:8000/chat.html"}})
    assert op.driving_allowed(fixture, tmp_path / "none.yaml")[0] is True
