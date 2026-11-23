"""M2.4: codex-cli (v2) against a fake `codex` executable: pinned version and model, live search, a clean
child environment, artifacts, cost from usage, kill at the cap."""
import json

import pytest

from fakes.codex_cli import APP_FILES, USAGE, write_fake_codex
from harness.adapters.codex import CodexAdapter
from harness.meter import get_meter
from harness.models import RunSpec, SystemManifest, Task, load_system

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]


def _system(exe, **kw):
    base = load_system(ROOT / "systems/codex-cli.yaml").model_dump()
    base["adapter_args"] = {**base["adapter_args"], "executable": str(exe)}
    return SystemManifest(**{**base, **kw})


def _task(prompt="Build a loan calculator as one HTML file."):
    return Task(id="X1", persona="Eng", type="A", brief="b", prompt=prompt, data_class="public", schema_version=3,
                run=RunSpec(eligible_tiers=["long"], caps_min={"long": 30}))


@pytest.fixture
def fake(tmp_path):
    return write_fake_codex(tmp_path / "bin")


def _run(fake, tmp_path, cap_s=60, **kw):
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    with get_meter().run(15, system_id="codex-cli"):
        return CodexAdapter().execute(_task(), _system(fake.path, **kw), work, cap_s, tmp_path / "raw", _task().prompt)


def test_the_command_pins_the_model_and_turns_on_live_search_without_stale_flags(fake, tmp_path, fake_keys):
    result = _run(fake, tmp_path)
    assert result.state == "completed" and result.final_message
    [call] = fake.calls()
    argv = call["argv"]
    assert "--search" not in argv and argv[argv.index("-c") + 1] == 'web_search="live"'
    assert argv[argv.index("-m") + 1] == "gpt-6.2-sol" and argv[argv.index("-s") + 1] == "workspace-write"
    assert {"--ephemeral", "--ignore-user-config", "--ignore-rules", "--json"} <= set(argv)


def test_the_child_sees_only_codex_api_key_and_a_fresh_codex_home(fake, tmp_path, fake_keys):
    _run(fake, tmp_path)
    [call] = fake.calls()
    assert call["key_set"] == {"CODEX_API_KEY": True, "OPENAI_API_KEY": False}
    assert call["codex_home"] and "cueval-codex-home-" in call["codex_home"]
    assert fake_keys["OPENAI_API_KEY"] not in (tmp_path / "raw" / "command.json").read_text()


def test_usage_is_priced_and_pins_are_recorded(fake, tmp_path, fake_keys):
    result = _run(fake, tmp_path)
    p = get_meter().prices.lookup("openai", "gpt-6.2-sol")
    cached, written = USAGE["cached_input_tokens"], USAGE["cache_write_input_tokens"]
    fresh = USAGE["input_tokens"] - cached - written
    assert fresh == 9  # every input token is priced once: cached, cache-written or fresh
    events = [json.loads(line) for line in (tmp_path / "raw" / "events.jsonl").read_text().splitlines()]
    searches = sum(1 for e in events if e["type"] == "item.completed" and e["item"]["type"] == "web_search")
    assert searches >= 1  # the fake searches once, as a research run does
    expected = (fresh * p.input + cached * p.cache_read + written * p.cache_write + USAGE["output_tokens"] * p.output) / 1e6 \
        + searches * p.web_search
    assert result.usage["web_searches"] == searches
    assert result.usage["cost_basis"] == "estimated" and result.usage["cost_usd"] == round(expected, 4)
    assert result.pins.cli_version == "codex-cli 0.171.0" and result.pins.model_routing == ["gpt-6.2-sol"]


def test_files_the_agent_creates_are_the_artifacts(tmp_path, fake_keys):
    fake = write_fake_codex(tmp_path / "bin", mode="app")
    result = _run(fake, tmp_path)
    names = {p.name for p, _ in result.artifacts}
    assert names == {__import__("pathlib").Path(n).name for n in APP_FILES}


def test_a_run_past_its_cap_is_killed_and_timed_out(tmp_path, fake_keys):
    fake = write_fake_codex(tmp_path / "bin", mode="slow", slow_s=30)
    result = _run(fake, tmp_path, cap_s=2)
    assert result.state == "timed_out" and "cap" in result.reason


def test_a_failed_turn_is_a_product_error_and_missing_usage_is_unknown_cost(tmp_path, fake_keys):
    fake = write_fake_codex(tmp_path / "bin", mode="error")
    assert _run(fake, tmp_path).state == "product_error"
    fake.set_mode("no_usage")
    assert _run(fake, tmp_path).usage["cost_basis"] == "unknown"


def test_preflight_fails_on_a_version_mismatch_or_a_missing_key(tmp_path, monkeypatch, fake_keys):
    fake = write_fake_codex(tmp_path / "bin", version="codex-cli 0.170.0")
    problems = CodexAdapter().preflight(_system(fake.path))
    assert any("is not the pinned 'codex-cli 0.171.0'" in p for p in problems)
    monkeypatch.delenv("OPENAI_API_KEY")
    assert any("OPENAI_API_KEY is not set" in p for p in CodexAdapter().preflight(_system(fake.path)))


def test_an_interrupted_run_leaves_no_codex_process_running(tmp_path, fake_keys, monkeypatch):
    import subprocess
    fake = write_fake_codex(tmp_path / "bin", mode="slow", slow_s=30)
    started = []

    def interrupted(self, *a, **kw):
        started.append(self)
        raise KeyboardInterrupt

    monkeypatch.setattr(subprocess.Popen, "communicate", interrupted)
    with pytest.raises(KeyboardInterrupt):
        _run(fake, tmp_path)
    [proc] = started
    assert proc.returncode is not None and proc.returncode < 0  # killed and reaped, not left to finish its 30 s
