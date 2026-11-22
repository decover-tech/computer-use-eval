"""The spend ledger and budget holds, shared safely by parallel processes.

``~/.cueval/ledger/ledger.jsonl`` is append-only: one ``LedgerEntry`` per model call or
external cost. A *hold* reserves money before it is spent: a call reserves its upper-bound
cost, a run reserves its per-run cap. Every cap check counts the ledger plus the unspent
part of every live hold, and the check and the reservation happen under one file lock,
so parallel processes can never jointly overspend a cap.

A hold that outlives its expiry (a crashed process) stops counting; ``cueval budget
status`` lists it as stale.
"""
from __future__ import annotations

import fcntl
import json
import os
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable, Iterator, Optional

from pydantic import Field

from .contracts import LedgerEntry, Phase
from .home import Home, ensure_dir
from .models import Profile, Strict


class BudgetExceeded(RuntimeError):
    """Raised before money is spent when a cap would be crossed."""

    def __init__(self, cap: str, limit: float, spent: float, requested: float):
        self.cap, self.limit, self.spent, self.requested = cap, limit, spent, requested
        super().__init__(f"budget: {cap} cap ${limit:,.2f} would be crossed (spent or held ${spent:,.4f}, "
                         f"this needs up to ${requested:,.4f})")


class Hold(Strict):
    hold_id: str
    usd: float = Field(ge=0)
    spent: float = Field(0, ge=0)
    purpose: str
    phase: Phase
    profile: Profile
    system_id: Optional[str] = None
    campaign_id: Optional[str] = None
    key: Optional[str] = None
    run_id: Optional[str] = None  # the eval run this reservation pays for; its spend is recorded under it
    created_utc: datetime
    expires_utc: datetime

    @property
    def unspent(self) -> float:
        return max(0.0, self.usd - self.spent)


@dataclass(frozen=True)
class Scope:
    """Which caps a reservation is checked against (all that apply)."""
    phase: Phase
    profile: Profile
    caps: dict[str, float]  # "day", "phase1"/"phase2"/"month", "campaign", "key_week"
    campaign_id: Optional[str] = None
    key: Optional[str] = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Ledger:
    def __init__(self, home: Home):
        self.dir = home.ledger
        self.path = home.ledger / "ledger.jsonl"
        self.holds_dir = home.ledger / "holds"
        self.lock_path = home.locks / "ledger.lock"
        self._home = home

    @contextmanager
    def locked(self) -> Iterator[None]:
        ensure_dir(self.holds_dir)
        ensure_dir(self._home.locks)
        with open(self.lock_path, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    # --- reading -------------------------------------------------------------------------

    def entries(self) -> list[LedgerEntry]:
        """Every entry. A malformed line is an error, never skipped: the ledger is evidence."""
        if not self.path.exists():
            return []
        out = []
        for n, line in enumerate(self.path.read_text().splitlines(), 1):
            if line.strip():
                try:
                    out.append(LedgerEntry.model_validate_json(line))
                except ValueError as e:
                    raise RuntimeError(f"ledger line {n} is malformed: {str(e).splitlines()[0]}") from e
        return out

    def effective(self) -> list[LedgerEntry]:
        """The entries that count: an entry superseded by a later correction is left out."""
        entries = self.entries()
        superseded = {e.corrects for e in entries if e.corrects}
        return [e for e in entries if e.entry_id not in superseded]

    def holds(self, include_stale: bool = False) -> list[Hold]:
        if not self.holds_dir.exists():
            return []
        now, out = _now(), []
        for p in sorted(self.holds_dir.glob("*.json")):
            h = Hold.model_validate_json(p.read_text())
            if include_stale or h.expires_utc > now:
                out.append(h)
        return out

    # --- totals --------------------------------------------------------------------------

    @staticmethod
    def _counted(cap: str, scope: Scope, utc: datetime, phase: str, campaign_id: Optional[str], key: Optional[str],
                 now: datetime) -> bool:
        if cap == "day":
            return utc.astimezone(timezone.utc).date() == now.date()
        if cap in ("phase1", "phase2"):
            return phase == cap
        if cap == "month":
            u = utc.astimezone(timezone.utc)
            return phase == "monthly" and (u.year, u.month) == (now.year, now.month)
        if cap == "campaign":
            return campaign_id is not None and campaign_id == scope.campaign_id
        if cap == "key_week":
            return key is not None and key == scope.key and utc > now - timedelta(days=7)
        raise ValueError(f"unknown cap {cap}")

    def committed(self, cap: str, scope: Scope, entries: Iterable[LedgerEntry], holds: Iterable[Hold]) -> float:
        """Spent plus held against one cap."""
        now = _now()
        total = sum(e.usd for e in entries if self._counted(cap, scope, e.utc, e.phase, e.campaign_id, e.key, now))
        total += sum(h.unspent for h in holds if self._counted(cap, scope, h.created_utc, h.phase, h.campaign_id, h.key, now))
        return total

    # --- writing -------------------------------------------------------------------------

    def reserve(self, usd: float, scope: Scope, *, purpose: str, system_id: Optional[str], expires_s: float,
                run_id: Optional[str] = None) -> Hold:
        """Check every applicable cap and reserve ``usd`` atomically, or raise BudgetExceeded."""
        with self.locked():
            entries, holds = self.effective(), self.holds()
            for cap, limit in scope.caps.items():
                committed = self.committed(cap, scope, entries, holds)
                if committed + usd > limit + 1e-12:
                    raise BudgetExceeded(cap, limit, committed, usd)
            hold = Hold(hold_id=uuid.uuid4().hex, usd=usd, purpose=purpose, phase=scope.phase, profile=scope.profile,
                        system_id=system_id, campaign_id=scope.campaign_id, key=scope.key, run_id=run_id, created_utc=_now(),
                        expires_utc=_now() + timedelta(seconds=expires_s))
            self._write_hold(hold)
            return hold

    def settle(self, entry: LedgerEntry, hold: Optional[Hold], close: bool) -> None:
        """Append ``entry``; debit ``hold`` (closing it when the reservation was for this one call)."""
        with self.locked():
            self._append(entry)
            if hold is not None:
                if close:
                    self._drop_hold(hold.hold_id)
                else:
                    # Re-read under the lock: another thread may have debited the same run budget.
                    on_disk = self.holds_dir / f"{hold.hold_id}.json"
                    current = Hold.model_validate_json(on_disk.read_text()) if on_disk.exists() else hold
                    current.spent += entry.usd
                    self._write_hold(current)
                    hold.spent = current.spent

    def release(self, hold: Hold) -> None:
        with self.locked():
            self._drop_hold(hold.hold_id)

    def append(self, entry: LedgerEntry) -> None:
        with self.locked():
            self._append(entry)

    def _append(self, entry: LedgerEntry) -> None:
        line = entry.model_dump_json() + "\n"
        with open(self.path, "a") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())

    def _write_hold(self, hold: Hold) -> None:
        tmp = self.holds_dir / f".{hold.hold_id}.tmp"
        tmp.write_text(hold.model_dump_json())
        tmp.replace(self.holds_dir / f"{hold.hold_id}.json")

    def _drop_hold(self, hold_id: str) -> None:
        (self.holds_dir / f"{hold_id}.json").unlink(missing_ok=True)


def summarize(entries: list[LedgerEntry], by: str) -> dict[str, dict[str, float]]:
    """Spend grouped for ``cueval budget status``; unknown-basis entries are counted, not priced."""
    out: dict[str, dict[str, float]] = {}
    for e in entries:
        key = {"system": e.system_id or "-", "phase": e.phase, "month": e.utc.strftime("%Y-%m"), "purpose": e.purpose,
               "key": e.key or "-", "model": f"{e.provider}:{e.model}", "campaign": e.campaign_id or "-"}[by]
        row = out.setdefault(key, {"usd": 0.0, "entries": 0, "unknown_basis": 0, "credits": 0.0})
        row["usd"] += e.usd
        row["entries"] += 1
        row["unknown_basis"] += e.basis == "unknown"
        row["credits"] += e.credits or 0.0
    return out


def new_entry_id() -> str:
    return uuid.uuid4().hex
