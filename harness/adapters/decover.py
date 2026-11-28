"""Decover Computer adapter: the product's own run API, the route its web app uses.

  POST {base}/api/v1/plugins/computer/runs            {"goal", "effort", "web"}   -> the run
  GET  {base}/api/v1/plugins/computer/runs/{id}       polled until a terminal status
  POST .../runs/{id}/answer                           the scripted reply, once, if the run asks a question
  GET  .../runs/{id}/answer/export?format=markdown    the delivered answer, as the user would save it
  POST .../runs/{id}/cancel                           at the time limit, after the answer is captured

Nothing secret is in the repo. The environment supplies:
  DECOVER_BASE_URL   the deployment's API root, for example https://<host>/master
  DECOVER_TOKEN      the bearer token of a signed-in session of the dedicated eval account
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from ..models import Intervention, SystemManifest
from ..util import iso, utcnow
from .base import Adapter, RawResult
from .operator import DEFAULT_REPLY

PREFIX = "/api/v1/plugins/computer/runs"
TERMINAL = ("completed", "partially_completed", "failed", "cancelled")


class DecoverAdapter(Adapter):
    name = "decover"

    def preflight(self, system: SystemManifest) -> list[str]:
        return [f"{v} is not set" for v in ("DECOVER_BASE_URL", "DECOVER_TOKEN") if not os.environ.get(v)]

    def _call(self, method: str, path: str, body: dict | None = None, timeout: int = 60) -> tuple[int, bytes]:
        req = urllib.request.Request(os.environ["DECOVER_BASE_URL"].rstrip("/") + PREFIX + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {os.environ['DECOVER_TOKEN']}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def execute(self, task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        a = system.adapter_args
        submit = utcnow()
        t0 = time.monotonic()
        code, body = self._call("POST", "", {"goal": prompt, "effort": a.get("effort", "auto"), "web": a.get("web", "auto"),
                                             **({"skill": a["skill"]} if a.get("skill") else {})})
        if code in (401, 403):  # the evaluator's sign-in, not the product: nothing is recorded as a product failure
            raise RuntimeError(f"Decover refused the token (HTTP {code}): {body[:300].decode(errors='replace')}")
        if code != 200:
            return RawResult(submit, utcnow(), "product_error", f"create run: HTTP {code} {body[:300].decode(errors='replace')}", raw_dir=raw_dir)
        created = json.loads(body)
        (raw_dir / "created.json").write_text(json.dumps(created, indent=1))
        rid = created["run"]["id"]
        run, replied, interventions, deviations = created["run"], False, [], []
        state, reason = "completed", ""
        while run.get("status") not in TERMINAL:
            if time.monotonic() - t0 >= cap_s:
                state, reason = "timed_out", f"still {run.get('status')} at the {cap_s // 60} minute limit"
                break
            time.sleep(float(a.get("poll_s", 5)))
            code, body = self._call("GET", f"/{rid}")
            if code != 200:
                continue  # a deploy or a dropped connection: the run itself carries on
            run = json.loads(body)["run"]
            if run.get("status") == "waiting_input":
                q = ((run.get("checkpoint") or {}).get("question") or {})
                if replied:
                    state, reason = "completed", "asked a second question; ended as delivered"
                    break
                replied = True
                code, body = self._call("POST", f"/{rid}/answer", {"question_id": q.get("id", ""), "text": DEFAULT_REPLY})
                interventions.append(Intervention(utc=iso(utcnow()), kind="clarification_reply", text=DEFAULT_REPLY, delay_s=0))
                if code != 200:
                    deviations.append(f"scripted reply was refused (HTTP {code}); the run ended on its question")
                    state, reason = "completed", "asked a question that could not be answered through the API"
                    break
        end = utcnow()
        (raw_dir / "run.json").write_text(json.dumps(run, indent=1, ensure_ascii=False))
        code, body = self._call("GET", f"/{rid}/answer/export?format=markdown", timeout=120)  # captured before any cancel
        answer = body.decode() if code == 200 else None
        if answer:
            (raw_dir / "answer.md").write_text(answer)
        if run.get("status") not in TERMINAL:
            self._call("POST", f"/{rid}/cancel", {})
        if run.get("status") in ("failed", "cancelled"):
            state, reason = "product_error", f"{run['status']}: {run.get('errorMessage') or ''}"
        usage = {"wall_seconds": round(time.monotonic() - t0, 1), "basis": system.tier_plan, "run_id": rid,
                 "status": run.get("status"), "resolved_effort": run.get("resolvedEffort"), "ledger": run.get("ledger"), "budget": run.get("budget")}
        return RawResult(submit, end, state, reason, final_message=answer, final_message_utc=end if answer else None, raw_dir=raw_dir,
                         interventions=interventions, usage=usage, deviations=deviations)
