"""Codex CLI adapter: headless `codex exec --json` with live web search.

Flags come from the system manifest because CLI flags change between versions; run
`cueval preflight` after upgrading. The prompt goes in on stdin so it is byte-exact.
Single-shot: a clarifying question ends the run and is graded as delivered. Scripted replies
(DESIGN.md section 5, step 4) are not automated for this adapter.

Eval v2 systems (schema 3, `codex-cli`): the CLI version and model are pinned and preflight
fails on a mismatch; live search is `-c web_search="live"` (`exec` has no `--search`); each run
gets a fresh CODEX_HOME (no saved login, user config, rules or memory) and a child environment
holding only CODEX_API_KEY, so no other key reaches the process; cost is the usage of every
`turn.completed` priced with config/prices.yaml (`basis: estimated`).
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from ..meter import get_meter
from ..models import Pins, SystemManifest, Task
from ..util import sha256_file, utcnow
from .base import Adapter, RawResult

REPO = Path(__file__).resolve().parents[2]
#: The CLI pinned inside this worktree (npm install --prefix .tools @openai/codex@<version>).
PINNED_EXE = REPO / ".tools" / "node_modules" / ".bin" / "codex"


class CodexAdapter(Adapter):
    name = "codex"
    spend = "codex"
    external_cost = True

    def spend_key(self, system: SystemManifest) -> str | None:
        return "OPENAI_API_KEY"

    @staticmethod
    def _v2(system: SystemManifest) -> bool:
        return system.schema_version >= 3

    def _exe(self, system: SystemManifest) -> str:
        default = str(PINNED_EXE) if self._v2(system) else "codex"
        return system.adapter_args.get("executable", default)

    def preflight(self, system: SystemManifest) -> list[str]:
        problems = []
        if self._v2(system) and not os.environ.get("OPENAI_API_KEY"):
            problems.append("OPENAI_API_KEY is not set (Codex receives it as CODEX_API_KEY only)")
        exe = self._exe(system)
        if not shutil.which(exe):
            return [f"codex executable not found: {exe}"]
        try:
            v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception as e:
            return [f"codex --version failed: {e}"]
        pinned = system.build_version
        if self._v2(system) and v != pinned:
            problems.append(f"codex version {v!r} is not the pinned {pinned!r}")
        elif pinned != "unknown" and pinned not in v:
            problems.append(f"codex version {v!r} does not match manifest build_version {pinned!r}")
        if system.model_routing == "unknown":
            problems.append("model not pinned in system manifest (model_routing)")
        return problems

    def command(self, system: SystemManifest, workdir: Path, last_msg: Path) -> list[str]:
        a = system.adapter_args
        v2 = self._v2(system)
        cmd = [self._exe(system)] + list(a.get("global_args", [] if v2 else ["--search"]))
        cmd += ["exec", "--json", "--skip-git-repo-check", "-C", str(workdir), "-o", str(last_msg), "-s", a.get("sandbox", "workspace-write")]
        if a.get("ephemeral", True):
            cmd.append("--ephemeral")
        if a.get("ignore_user_config", True):  # no personal memory or private connectors
            cmd.append("--ignore-user-config")
        if v2:
            cmd += ["--ignore-rules", "-c", f'web_search="{a.get("web_search", "live")}"']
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
        home = tempfile.TemporaryDirectory(prefix="cueval-codex-home-") if self._v2(system) else None
        env = None
        if home is not None:
            # Only what the CLI needs: no saved login, no user config, no other provider's key.
            env = {"PATH": os.environ.get("PATH", ""), "HOME": home.name, "CODEX_HOME": home.name, "LANG": "en_US.UTF-8",
                   "CODEX_API_KEY": os.environ.get("OPENAI_API_KEY", "")}
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=events_f, stderr=err_f, start_new_session=True, env=env)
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
        except BaseException:  # interrupted (Ctrl-C, an error here): never leave a paid process running
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise
        finally:
            events_f.close()
            err_f.close()
            if home is not None:
                home.cleanup()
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
        pins = None
        if self._v2(system):
            usage.update(self._cost(system, usage))
            pins = Pins(cli_version=system.build_version, model_routing=[system.model_routing], plan=system.tier_plan,
                        effort=system.adapter_args.get("reasoning", "cli default"), adapter_version=system.adapter_version)
        return RawResult(submit_utc=submit, end_utc=end, state=state, reason=reason, final_message=final,
                         final_message_utc=end if final else None, artifacts=arts, raw_dir=raw_dir, events=events, usage=usage,
                         pins=pins)

    @staticmethod
    def _cost(system: SystemManifest, usage: dict) -> dict:
        """Tokens of every turn.completed, plus each completed web search, x the model's list prices.

        input_tokens includes the cached and the cache-written tokens (a live run: 60,329 = 37,110 cached
        + 23,210 written + 9 fresh), so each part is priced once; reasoning is part of output_tokens (the
        documented example: 64 reasoning within 122 output tokens), as in OpenAI's usage."""
        price = get_meter().prices.lookup("openai", system.model_routing)
        if price is None or "output_tokens" not in usage:
            return {"cost_basis": "unknown", "basis": f"codex usage {'missing' if price else 'unpriced model'}"}
        cached, written = int(usage.get("cached_input_tokens", 0)), int(usage.get("cache_write_input_tokens", 0))
        fresh = max(0, int(usage.get("input_tokens", 0)) - cached - written)
        searches = int(usage.get("web_searches", 0))
        usd = (fresh * price.input + cached * (price.cache_read if price.cache_read is not None else price.input)
               + written * (price.cache_write if price.cache_write is not None else price.input)
               + int(usage["output_tokens"]) * price.output) / 1e6 + searches * (price.web_search or 0.0)
        return {"cost_usd": round(usd, 4), "cost_basis": "estimated",
                "basis": f"codex turn.completed usage + {searches} web searches x prices.yaml openai:{system.model_routing}"}

    @staticmethod
    def _parse_events(path: Path):
        events, domains, usage = [], set(), {}
        for line in path.read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            events.append({"type": e.get("type") or (e.get("msg") or {}).get("type", "unknown")})
            if e.get("type") == "item.completed" and (e.get("item") or {}).get("type") == "web_search":
                usage["web_searches"] = usage.get("web_searches", 0) + 1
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
