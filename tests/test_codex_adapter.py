import os
import stat
import time

from harness.adapters.codex import CodexAdapter
from harness.models import SystemManifest
from harness import runner
from cueval_helpers import research_rubric

OK_STUB = """#!/bin/bash
[ "$1" = "--version" ] && { echo "codex-cli 9.9.9"; exit 0; }
out=""; dir="."
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift;; -C) dir="$2"; shift;; esac; shift; done
cd "$dir"; cat > prompt_seen.txt
echo '{"type":"turn.started"}'
echo '{"type":"item.completed","item":{"type":"web_search","url":"https://www.sec.gov/x"}}'
echo "# Answer\\nSee https://example.org/x" > "$out"
echo "ledger" > report.md
echo '{"type":"turn.completed","usage":{"input_tokens":10,"output_tokens":5}}'
"""
SLOW_STUB = """#!/bin/bash
cat > /dev/null
echo '{"type":"turn.started"}'
sleep 30
"""
FAIL_STUB = """#!/bin/bash
cat > /dev/null
echo "quota exceeded: insufficient credits" >&2
exit 3
"""


def stub(tmp_path, body, name="codex"):
    p = tmp_path / name
    p.write_text(body)
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


def system(exe, **kw):
    return SystemManifest(id="codex", display_name="Codex", surface="cli", mode="adapter", adapter="codex", model_family=["openai"],
                          model_routing="gpt-test", verified=True, adapter_args={"executable": exe, **kw})


def test_command_is_headless_json_with_search_and_stdin_prompt(tmp_path):
    cmd = CodexAdapter().command(system("codex"), tmp_path, tmp_path / "last.txt")
    assert cmd[:2] == ["codex", "--search"] and cmd[2:4] == ["exec", "--json"]
    assert "--ephemeral" in cmd and "--ignore-user-config" in cmd and cmd[-1] == "-" and ["-m", "gpt-test"] == cmd[cmd.index("-m"):cmd.index("-m") + 2]


def test_preflight_reports_missing_executable_and_unpinned_model(tmp_path):
    assert "not found" in CodexAdapter().preflight(system("definitely-not-codex"))[0]
    s = system(stub(tmp_path, "#!/bin/bash\necho codex-cli 9.9.9\n"))
    s.model_routing = "unknown"
    assert any("model not pinned" in p for p in CodexAdapter().preflight(s))


def test_successful_run_captures_message_artifacts_events_and_exact_prompt(tasks, tmp_path):
    w = tmp_path / "w"; w.mkdir()
    (w / "input.csv").write_text("a")
    r = CodexAdapter().execute(tasks["L1"], system(stub(tmp_path, OK_STUB)), w, 20, tmp_path / "raw", "EXACT PROMPT")
    assert r.state == "completed" and "https://example.org/x" in r.final_message
    assert sorted(p.name for p, _ in r.artifacts) == ["prompt_seen.txt", "report.md"]  # unchanged input is not an artifact
    assert (w / "prompt_seen.txt").read_text() == "EXACT PROMPT"
    assert r.usage["input_tokens"] == 10 and "www.sec.gov" in r.usage["source_access_domains"]
    assert [e["type"] for e in r.events][0] == "turn.started"


def test_cap_kills_the_process_group_and_records_timed_out(tasks, tmp_path):
    w = tmp_path / "w"; w.mkdir()
    t0 = time.monotonic()
    r = CodexAdapter().execute(tasks["L1"], system(stub(tmp_path, SLOW_STUB)), w, 2, tmp_path / "raw", "p")
    assert r.state == "timed_out" and time.monotonic() - t0 < 25 and r.final_message is None


def test_quota_failure_is_budget_exhausted_not_dropped(tasks, tmp_path):
    w = tmp_path / "w"; w.mkdir()
    r = CodexAdapter().execute(tasks["L1"], system(stub(tmp_path, FAIL_STUB)), w, 20, tmp_path / "raw", "p")
    assert r.state == "budget_exhausted"


def test_through_run_live_with_real_adapter_class(tasks, tmp_path):
    rec = runner.run_live(tasks["L1"], research_rubric(), system(stub(tmp_path, OK_STUB)), CodexAdapter(), "standard", 1,
                          tmp_path / "runs", tmp_path, allow_draft=True, allow_unverified=True)
    assert rec.terminal_state == "completed" and rec.final_message_available
    assert (tmp_path / "runs" / rec.run_id / "raw/events.jsonl").exists()
