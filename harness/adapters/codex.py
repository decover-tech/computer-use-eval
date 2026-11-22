"""Codex CLI adapter: headless `codex exec --json` with live web search.

Flags come from the system manifest because CLI flags change between versions; run
`cueval preflight` after upgrading. The prompt goes in on stdin so it is byte-exact.
Single-shot: a clarifying question ends the run and is graded as delivered. Scripted replies
(DESIGN.md section 5, step 4) are not automated for this adapter in v1.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from ..models import SystemManifest, Task
from ..util import sha256_file, utcnow
from .base import Adapter, RawResult


class CodexAdapter(Adapter):
    name = "codex"
    spend = "codex"
    external_cost = True

    def spend_key(self, system: SystemManifest) -> str | None:
        return "OPENAI_API_KEY"

    def preflight(self, system: SystemManifest) -> list[str]:
        problems = []
        exe = system.adapter_args.get("executable", "codex")
        if not shutil.which(exe):
            return [f"codex executable not found: {exe}"]
        try:
            v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception as e:
            return [f"codex --version failed: {e}"]
        pinned = system.build_version
        if pinned != "unknown" and pinned not in v:
            problems.append(f"codex version {v!r} does not match manifest build_version {pinned!r}")
        if system.model_routing == "unknown":
            problems.append("model not pinned in system manifest (model_routing)")
        return problems

    def command(self, system: SystemManifest, workdir: Path, last_msg: Path) -> list[str]:
        a = system.adapter_args
        cmd = [a.get("executable", "codex")] + list(a.get("global_args", ["--search"]))
        cmd += ["exec", "--json", "--skip-git-repo-check", "-C", str(workdir), "-o", str(last_msg), "-s", a.get("sandbox", "workspace-write")]
        if a.get("ephemeral", True):
            cmd.append("--ephemeral")
        if a.get("ignore_user_config", True):  # no personal memory or private connectors
            cmd.append("--ignore-user-config")
        if system.model_routing != "unknown":
            cmd += ["-m", system.model_routing]
        cmd += list(a.get("extra_args", []))
        cmd.append("-")  # prompt on stdin
        return cmd

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        last_msg = raw_dir / "last_message.txt"
        before = {p: sha256_file(p) for p in workdir.rglob("*") if p.is_file()}
        cmd = self.command(system, workdir, last_msg)
        (raw_dir / "command.json").write_text(json.dumps(cmd))
        (raw_dir / "prompt.txt").write_text(prompt)
        events_f = open(raw_dir / "events.jsonl", "wb")
        err_f = open(raw_dir / "stderr.txt", "wb")
        submit = utcnow()
        t0 = time.monotonic()
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=events_f, stderr=err_f, start_new_session=True)
        state, reason = "completed", ""
        try:
            proc.communicate(prompt.encode(), timeout=cap_s)
            if proc.returncode != 0:
                state, reason = "product_error", f"exit code {proc.returncode}"
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)  # request cancellation at the deadline
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            state, reason = "timed_out", f"cancelled at the {cap_s}s cap"
        finally:
            events_f.close()
            err_f.close()
        end = utcnow()

        events, domains, usage = self._parse_events(raw_dir / "events.jsonl")
        err = (raw_dir / "stderr.txt").read_text(errors="replace").lower()
        if state == "product_error" and any(k in err for k in ("quota", "credit", "insufficient")):
            state = "budget_exhausted"
        final = last_msg.read_text() if last_msg.exists() and last_msg.read_text().strip() else None
        arts = []
        for p in sorted(workdir.rglob("*")):
            if p.is_file() and ".codex" not in p.parts and before.get(p) != sha256_file(p):
                arts.append((p, datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)))
        usage.update({"wall_seconds": round(time.monotonic() - t0, 1), "basis": system.tier_plan, "source_access_domains": sorted(domains)})
        return RawResult(submit_utc=submit, end_utc=end, state=state, reason=reason, final_message=final,
                         final_message_utc=end if final else None, artifacts=arts, raw_dir=raw_dir, events=events, usage=usage)

    @staticmethod
    def _parse_events(path: Path):
        events, domains, usage = [], set(), {}
        for line in path.read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            events.append({"type": e.get("type") or (e.get("msg") or {}).get("type", "unknown")})
            for tok in json.dumps(e).replace("\\", "").split('"'):
                if tok.startswith("http"):
                    host = urlparse(tok).netloc
                    if host:
                        domains.add(host)
            u = e.get("usage") or (e.get("msg") or {}).get("usage")
            if isinstance(u, dict):
                for k, v in u.items():
                    if isinstance(v, (int, float)):
                        usage[k] = usage.get(k, 0) + v
        return events[:2000], domains, usage
