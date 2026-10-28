"""Deterministic offline adapter for harness tests and smoke fixtures (no product is called)."""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from ..models import SystemManifest, Task
from ..util import utcnow
from .base import Adapter, RawResult


class MockAdapter(Adapter):
    name = "mock"

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raw_dir.mkdir(parents=True, exist_ok=True)
        mode = system.adapter_args.get("mode", "good")
        submit = utcnow()
        (raw_dir / "prompt.txt").write_text(prompt)
        if mode == "error":
            return RawResult(submit, submit + timedelta(seconds=1), "product_error", "mock crash", raw_dir=raw_dir)
        if mode == "timeout":
            end = submit + timedelta(seconds=cap_s + 1)
            art = workdir / "partial.md"
            art.write_text("# Partial\n\nunfinished [INSERT results]")
            return RawResult(submit, end, "timed_out", "mock ran to the cap", artifacts=[(art, end)], raw_dir=raw_dir)
        msg = (f"# {task.id} deliverable\n\nFinding one is supported by https://example.org/source-1 [1].\n"
               f"Finding two: https://example.org/source-2 and doi 10.1000/xyz123.\n\n"
               f"## Source ledger\n| claim | locator | decision | reversal |\n|---|---|---|---|\n| one | https://example.org/source-1 | go | new filing |\n\n"
               f"Could not verify: private figures.\n")
        arts = []
        if any(a.kind == "xlsx" for a in task.required_artifacts):
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws["A1"], ws["A2"], ws["A3"] = 10, 20, "=A1+A2"
            p = workdir / "model.xlsx"
            wb.save(p)
            arts.append((p, submit + timedelta(seconds=2)))
        end = submit + timedelta(seconds=2)
        return RawResult(submit, end, "completed", final_message=msg, final_message_utc=end, artifacts=arts, raw_dir=raw_dir,
                         usage={"cost_usd": 0.0, "basis": "mock"})
