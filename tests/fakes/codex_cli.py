"""A fake ``codex`` executable for Codex CLI adapter tests (no network, no key, no spend).

The M2 adapter runs ``codex exec --json … -o <file> -`` as a subprocess, so the fake is a real executable
file (a small Python script, chmod +x) rather than a mock: argv, stdin, environment, exit codes, timeouts
and process-group kills all behave as they will in production.

Shapes follow the CLI's JSONL stream (learn.chatgpt.com/docs/non-interactive-mode and
codex-rs/exec/src/exec_events.rs, checked 2026-11-23): ``thread.started {thread_id}``, ``turn.started``,
``item.started`` / ``item.completed`` carrying ``{id, type, …}`` items (``reasoning``, ``web_search``,
``command_execution``, ``file_change``, ``todo_list``, ``agent_message``), ``turn.completed {usage}`` and, on
failure, ``error {message}`` then ``turn.failed {error: {message}}``. Exec flags are the ones
``codex exec --help`` lists (CLI 0.142.4); an unknown exec flag exits 2 the way clap does, which is how a stale
flag such as ``exec --search`` gets caught.

Every invocation appends one JSON line to ``codex.calls.jsonl`` beside the script: argv, the parsed exec
options, the prompt, ``CODEX_HOME`` and whether ``CODEX_API_KEY`` / ``OPENAI_API_KEY`` were set — never
their values. Modes (``codex.config.json`` beside the script, overridden by ``$FAKE_CODEX_MODE``): ok, app
(writes ``APP_FILES`` into the ``-C`` directory), slow (sleeps ``slow_s`` after ``turn.started`` so the
caller's timeout fires), error (``turn.failed`` and exit 1) and no_usage (``turn.completed`` without usage).
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

MODES = ("ok", "app", "slow", "error", "no_usage")
MODE_ENV = "FAKE_CODEX_MODE"
VERSION = "codex-cli 0.171.0"
THREAD_ID = "0199a213-81c0-7800-8aa1-bbab2a035a53"  # the docs' example id
# The shape of a live 0.171.0 run (2026-11-23): input_tokens includes the cached and the cache-written tokens.
USAGE = {"input_tokens": 60329, "cached_input_tokens": 37110, "cache_write_input_tokens": 23210,
         "output_tokens": 1266, "reasoning_output_tokens": 64}
ERROR_MESSAGE = "unexpected status 500 Internal Server Error: fake upstream failure"
SOURCE_URL = "https://example.org/fake-codex-source"  # only ever printed, never fetched
APP_FILES = {
    "index.html": '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Fake app</title></head>'
                  '<body><h1>Fake app</h1><script src="app.js"></script></body></html>\n',
    "app.js": 'document.body.insertAdjacentHTML("beforeend", "<p>ready</p>");\n',
    "README.md": "# Fake app\n\nOpen index.html.\n",
}

_SCRIPT = r'''
"""Fake codex CLI written by tests/fakes/codex_cli.py; that module documents the contract."""
import itertools
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "codex.config.json").read_text())
VALUE_FLAGS = {"-c": "config", "--config": "config", "--enable": "enable", "--disable": "disable", "-i": "image", "--image": "image",
               "-m": "model", "--model": "model", "--local-provider": "local_provider", "-p": "profile", "--profile": "profile",
               "-s": "sandbox", "--sandbox": "sandbox", "-C": "cd", "--cd": "cd", "--add-dir": "add_dir",
               "--output-schema": "output_schema", "--color": "color", "-o": "output_last_message", "--output-last-message": "output_last_message"}
BOOL_FLAGS = {"--oss": "oss", "--strict-config": "strict_config", "--skip-git-repo-check": "skip_git_repo_check",
              "--ephemeral": "ephemeral", "--ignore-user-config": "ignore_user_config", "--ignore-rules": "ignore_rules",
              "--json": "json", "--dangerously-bypass-approvals-and-sandbox": "dangerously_bypass_approvals_and_sandbox",
              "--dangerously-bypass-hook-trust": "dangerously_bypass_hook_trust"}
REPEATED = ("config", "enable", "disable", "image", "add_dir")
SANDBOXES = ("read-only", "workspace-write", "danger-full-access")


def parse(argv):
    """(options, error) for `codex [top-level options] exec [options] [PROMPT]`, the way clap would split it."""
    opts = {"top_level": [], "prompt": None, **{k: [] for k in REPEATED}}
    i = 0
    while i < len(argv) and argv[i] != "exec":  # top-level flags were not checked against the real CLI: kept as given
        step = 2 if argv[i] in VALUE_FLAGS else 1
        if VALUE_FLAGS.get(argv[i]) == "config" and i + 1 < len(argv):
            opts["config"].append(argv[i + 1])  # `-c` is accepted before the subcommand too
        opts["top_level"] += argv[i:i + step]
        i += step
    if i == len(argv):
        return None, "fake codex models only `--version` and `exec`"
    i += 1
    while i < len(argv):
        arg = argv[i]
        name, eq, inline = arg.partition("=") if arg.startswith("--") else (arg, "", "")
        if name in VALUE_FLAGS:
            if not eq and i + 1 == len(argv):
                return None, f"error: a value is required for '{name}' but none was supplied"
            value, i = (inline, i + 1) if eq else (argv[i + 1], i + 2)
            key = VALUE_FLAGS[name]
            if key in REPEATED:
                opts[key].append(value)
            else:
                opts[key] = value
        elif arg in BOOL_FLAGS:
            opts[BOOL_FLAGS[arg]] = True
            i += 1
        elif (arg == "-" or not arg.startswith("-")) and opts["prompt"] is None:
            opts["prompt"] = arg
            i += 1
        else:
            return None, f"error: unexpected argument '{arg}' found"
    if opts.get("sandbox", "read-only") not in SANDBOXES:
        return None, f"error: invalid value '{opts['sandbox']}' for '--sandbox <SANDBOX_MODE>'"
    return opts, None


def emit(event):
    print(json.dumps(event), flush=True)  # flushed per line: a caller that kills us at the cap still has the events


def run(mode, opts, prompt):
    if not opts.get("json"):
        print("fake codex models only the --json event stream", file=sys.stderr)
        return 2
    ids = (f"item_{n}" for n in itertools.count())
    emit({"type": "thread.started", "thread_id": CONFIG["thread_id"]})
    emit({"type": "turn.started"})
    if mode == "slow":
        time.sleep(CONFIG["slow_s"])
    emit({"type": "item.completed", "item": {"id": next(ids), "type": "reasoning", "text": "**Planning** the answer"}})
    if mode == "error":
        emit({"type": "error", "message": CONFIG["error_message"]})
        emit({"type": "turn.failed", "error": {"message": CONFIG["error_message"]}})
        print(CONFIG["error_message"], file=sys.stderr)
        return 1
    search = {"id": next(ids), "type": "web_search", "query": "fake query", "action": {"type": "search", "query": "fake query"}}
    emit({"type": "item.started", "item": search})
    emit({"type": "item.completed", "item": search})
    emit({"type": "item.completed", "item": {"id": next(ids), "type": "web_search", "query": "fake query",
                                             "action": {"type": "open_page", "url": CONFIG["source_url"]}}})
    command = {"id": next(ids), "type": "command_execution", "command": "bash -lc ls", "aggregated_output": "",
               "exit_code": None, "status": "in_progress"}
    emit({"type": "item.started", "item": command})
    workdir = Path(opts.get("cd") or ".")
    listing = "".join(f"{p.name}\n" for p in sorted(workdir.iterdir()))
    emit({"type": "item.completed", "item": {**command, "aggregated_output": listing, "exit_code": 0, "status": "completed"}})
    first_line = (prompt.strip().splitlines() or [""])[0][:80]
    final = f"# Answer\n\nPrompt received: {first_line}\n\nSource: {CONFIG['source_url']}\n"
    if mode == "app":
        todo = {"id": next(ids), "type": "todo_list", "items": [{"text": f"Write {name}", "completed": True} for name in CONFIG["app_files"]]}
        emit({"type": "item.completed", "item": todo})
        for name, text in CONFIG["app_files"].items():
            (workdir / name).write_text(text)
        changes = [{"path": str((workdir / name).resolve()), "kind": "add"} for name in CONFIG["app_files"]]
        emit({"type": "item.completed", "item": {"id": next(ids), "type": "file_change", "changes": changes, "status": "completed"}})
        final = f"Built the app: {', '.join(CONFIG['app_files'])}.\n"
    emit({"type": "item.completed", "item": {"id": next(ids), "type": "agent_message", "text": final}})
    if opts.get("output_last_message"):
        Path(opts["output_last_message"]).write_text(final)
    emit({"type": "turn.completed", **({} if mode == "no_usage" else {"usage": CONFIG["usage"]})})
    return 0


def main():
    argv = sys.argv[1:]
    mode = os.environ.get("FAKE_CODEX_MODE") or CONFIG["mode"]
    record = {"argv": argv, "cwd": os.getcwd(), "mode": mode, "codex_home": os.environ.get("CODEX_HOME"),
              "key_set": {k: bool(os.environ.get(k)) for k in ("CODEX_API_KEY", "OPENAI_API_KEY")}}  # presence only, never values
    opts, error = (None, None) if argv in (["--version"], ["-V"]) else parse(argv)
    prompt = None
    if opts is not None:
        prompt = sys.stdin.read() if opts["prompt"] in (None, "-") else opts["prompt"]
    with open(HERE / "codex.calls.jsonl", "a") as f:  # written before any work, so a killed run is still recorded
        f.write(json.dumps({**record, "options": opts, "prompt": prompt}) + "\n")
    if error:
        print(error, file=sys.stderr)
        return 2
    if opts is None:
        print(CONFIG["version"])
        return 0
    return run(mode, opts, prompt)


sys.exit(main())
'''


@dataclass
class FakeCodex:
    """Handle on a generated fake: the executable, and the files it reads its mode from and records calls to."""

    path: Path
    config_path: Path
    calls_path: Path

    def set_mode(self, mode: str) -> None:
        """Switch mode for later invocations (the env var still wins when set)."""
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.config_path.write_text(json.dumps(json.loads(self.config_path.read_text()) | {"mode": mode}))

    def calls(self) -> list[dict]:
        """One record per invocation, oldest first."""
        if not self.calls_path.exists():
            return []
        return [json.loads(line) for line in self.calls_path.read_text().splitlines()]


def write_fake_codex(directory: Path, *, mode: str = "ok", version: str = VERSION, slow_s: float = 30.0,
                     error_message: str = ERROR_MESSAGE) -> FakeCodex:
    """Write an executable ``codex`` (plus its config) into ``directory``, which should hold nothing else of note.

    ``slow_s`` bounds the slow mode's sleep, so a caller that forgets to kill it still finishes. The script runs
    on this interpreter with ``-I`` (isolated: no PYTHONPATH, user site or script-directory imports).
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if any(c.isspace() for c in sys.executable):
        raise ValueError(f"interpreter path {sys.executable!r} cannot go on a shebang line")
    directory.mkdir(parents=True, exist_ok=True)
    fake = FakeCodex(directory / "codex", directory / "codex.config.json", directory / "codex.calls.jsonl")
    fake.config_path.write_text(json.dumps({"mode": mode, "version": version, "slow_s": slow_s, "error_message": error_message,
                                            "thread_id": THREAD_ID, "usage": USAGE, "source_url": SOURCE_URL, "app_files": APP_FILES}))
    fake.path.write_text(f"#!{sys.executable} -I" + _SCRIPT)
    fake.path.chmod(0o755)
    return fake
