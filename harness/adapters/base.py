from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ..models import Intervention, Pins, SystemManifest, Task

if TYPE_CHECKING:
    from ..contracts import UxTelemetry


@dataclass
class RawResult:
    submit_utc: datetime
    end_utc: datetime
    state: str  # completed | timed_out | product_error | budget_exhausted | unsupported_capability | evaluator_invalid
    reason: str = ""
    final_message: str | None = None
    final_message_utc: datetime | None = None
    artifacts: list[tuple[Path, datetime | None]] = field(default_factory=list)
    raw_dir: Path | None = None
    events: list[dict] = field(default_factory=list)
    interventions: list[Intervention] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    extra_sources_text: str | None = None
    setup_seconds: float = 0.0
    deviations: list[str] = field(default_factory=list)
    operator: str | None = None
    pins: Pins | None = None  # what was in force for the run, as the adapter observed it (eval v2)
    settings_observed: dict[str, Any] = field(default_factory=dict)  # what the product showed (eval v2)
    ux: "UxTelemetry | None" = None  # timings for ux.json (eval v2)


class Adapter:
    name = "base"
    #: The per-run cap that governs this adapter's spend (a key of budgets.yaml ``per_run``);
    #: None for adapters that spend no metered money (operator, browser, mock).
    spend: str | None = None
    #: True when the money is spent outside the meter's transport (inside Decover, by the Codex
    #: CLI): the run's own usage report is recorded as an external cost after the run.
    external_cost: bool = False

    def spend_key(self, system: SystemManifest) -> str | None:
        """The shared API key this system's runs are paid with, for the weekly per-key cap."""
        return None

    def preflight(self, system: SystemManifest) -> list[str]:
        """Return a list of problems. Empty means ready."""
        return []

    def prepare(self, system: SystemManifest, interactive: bool = True) -> None:
        """Run once before the first run of an invocation, never on the clock. Raise RuntimeError if not ready.

        The browser adapter uses this to get a person to sign in. Other adapters need nothing.
        """

    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        raise NotImplementedError
