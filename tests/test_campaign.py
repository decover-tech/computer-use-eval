import json

from harness import campaign
from harness.adapters.base import RawResult
from harness.adapters.mock import MockAdapter
from harness.models import SystemManifest
from harness.util import utcnow
from cueval_helpers import research_rubric


def system(sid="mock", **kw):
    return SystemManifest(id=sid, display_name=sid, surface="offline", mode=kw.pop("mode", "adapter"), adapter=kw.pop("adapter", "mock"),
                          model_family=["mockA"], verified=True, **kw)


class Invalid(MockAdapter):
    def execute(self, task, system, workdir, cap_s, raw_dir, prompt):
        now = utcnow()
        return RawResult(submit_utc=now, end_utc=now, state="evaluator_invalid", reason="session expired", raw_dir=raw_dir)


def plan(*systems, n=2):
    return {"seed": 1, "blocks": [{"task": "L1", "repeat": i + 1, "tier": "standard", "system_order": list(systems)} for i in range(n)]}


def go(tasks, tmp_path, monkeypatch, plan_, systems, adapters, **kw):
    monkeypatch.setattr(campaign, "find_rubric", lambda t, d: research_rubric())
    return campaign.run_campaign(plan_, tasks, [], systems, adapters, tmp_path, tmp_path / "out", allow_draft=True, **kw)


def test_auth_states(mock_system):
    assert campaign.check_auth(mock_system, MockAdapter()).state == "ready"
    assert campaign.check_auth(system("op", mode="operator", adapter="operator"), None).state == "operator"
    codex = system("c", adapter="codex", adapter_args={"executable": "definitely-not-installed"})
    assert campaign.check_auth(codex, None).state == "not_configured"


def test_browser_auth_separates_login_from_config(tmp_path):
    class Fake:
        def __init__(self, problems, valid):
            self.problems, self.valid = problems, valid
        def preflight(self, s): return self.problems
        def session_valid(self, s): return self.valid
    s = system("p", adapter="browser")
    assert campaign.check_auth(s, Fake(["browser.selectors.submit is not set"], True)).state == "not_configured"
    assert campaign.check_auth(s, Fake(["no saved login; run `cueval browser-login`"], False)).state == "needs_login"
    assert campaign.check_auth(s, Fake([], False)).state == "needs_login"
    assert campaign.check_auth(s, Fake([], True)).state == "ready"


def test_runs_automated_systems_and_writes_operator_packs(tasks, tmp_path, monkeypatch):
    systems = {"mock": system(), "op": system("op", mode="operator", adapter="operator")}
    res = go(tasks, tmp_path, monkeypatch, plan("op", "mock"), systems, {"mock": MockAdapter()})
    assert [r["status"] for r in res["runs"]] == ["ran", "ran"]
    assert len(res["operator_packs"]) == 2 and (tmp_path / "out/operator/L1__op__standard__r1/OPERATOR_SHEET.md").exists()
    assert json.loads((tmp_path / "out/campaign_results.json").read_text())["parallel"] is False
    got = campaign.collect(tmp_path / "runs", [r["run_id"] for r in res["runs"]], tmp_path / "out/collected")
    assert len(got) == 2 and all((d / "bundle/final_message.md").exists() for d in got)


def test_evaluator_invalid_halts_that_system_only(tasks, tmp_path, monkeypatch):
    systems = {"mock": system(), "bad": system("bad", adapter="invalid")}
    res = go(tasks, tmp_path, monkeypatch, plan("bad", "mock", n=3), systems, {"mock": MockAdapter(), "invalid": Invalid()})
    bad = [r for r in res["runs"] if r["system"] == "bad"]
    assert [r["status"] for r in bad] == ["ran", "not_run", "not_run"] and "halted" in bad[1]["reason"]
    assert all(r["status"] == "ran" for r in res["runs"] if r["system"] == "mock")


def test_unready_run_is_recorded_not_raised(tasks, tmp_path, monkeypatch):
    s = system()
    s.verified = False  # run_live refuses without allow_unverified
    res = go(tasks, tmp_path, monkeypatch, plan("mock", n=1), {"mock": s}, {"mock": MockAdapter()})
    assert res["runs"][0]["status"] == "not_run" and "not verified" in res["runs"][0]["reason"]


def test_parallel_flag_is_recorded(tasks, tmp_path, monkeypatch):
    systems = {"a": system("a"), "b": system("b")}
    res = go(tasks, tmp_path, monkeypatch, plan("a", "b", n=1), systems, {"mock": MockAdapter()}, parallel=True)
    assert res["parallel"] is True and {r["system"] for r in res["runs"]} == {"a", "b"}
