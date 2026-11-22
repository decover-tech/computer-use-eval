"""Where Decover Eval keeps its data: one home outside git.

The legacy harness keeps code and data under one ``--root`` (the checkout), so
results, sign-ins and caches sit next to the code. Eval v2 writes everything it
produces under ``CUEVAL_HOME`` (default ``~/.cueval``) instead: a worktree never
holds results, the main checkout is never written, and sign-in tokens and the
custodian store live in private directories.
"""
from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path

ENV = "CUEVAL_HOME"
DEFAULT = "~/.cueval"


@dataclass(frozen=True)
class Home:
    root: Path

    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def ledger(self) -> Path:
        return self.root / "ledger"

    @property
    def corpora(self) -> Path:
        return self.root / "corpora"

    @property
    def locks(self) -> Path:
        return self.root / "locks"

    @property
    def auth(self) -> Path:
        return self.root / "auth"

    @property
    def custodian(self) -> Path:
        """The frontier-v1 held-out store. Only custodian commands open it."""
        return self.root / "custodian" / "frontier-v1"

    @property
    def legacy(self) -> Path:
        """Frozen, read-only copy of the legacy runs, scores and judgments."""
        return self.data / "legacy"

    @property
    def legacy_root(self) -> Path:
        """A ``--root`` for legacy commands: the worktree's tasks plus the frozen data."""
        return self.data / "legacy-root"

    @property
    def legacy_golden(self) -> Path:
        """V1 scoreboards captured from the branch-point code on the frozen data."""
        return self.data / "legacy-golden"


#: Directories that hold secrets or held-out material: owner-only access.
PRIVATE = ("auth", "custodian")


def home() -> Home:
    return Home(Path(os.environ.get(ENV) or DEFAULT).expanduser())


def ensure_dir(path: Path, private: bool = False) -> Path:
    """Create ``path`` if needed; private directories are forced to mode 700."""
    path.mkdir(parents=True, exist_ok=True)
    if private:
        path.chmod(0o700)
    return path


def _state(path: Path, private: bool, missing: str = "missing (created on first use)") -> str:
    if not path.exists():
        return missing
    mode = stat.S_IMODE(path.stat().st_mode)
    if private and mode & 0o077:
        return f"WARNING mode {mode:o}: must be 700"
    return f"ok (mode {mode:o})"


def describe(h: Home) -> list[tuple[str, Path, str]]:
    """What ``cueval paths`` prints: directory metadata plus the two legacy
    manifests. It never opens anything under auth or the custodian store."""
    rows = [("home", h.root, "from $" + ENV if os.environ.get(ENV) else f"default ({DEFAULT})")]
    for name in ("data", "ledger", "corpora", "locks", "auth"):
        rows.append((name, getattr(h, name), _state(getattr(h, name), name in PRIVATE)))
    rows.append(("custodian", h.custodian, _state(h.custodian, True, "missing (the custodian creates it)")))
    manifest = h.legacy / "MANIFEST.json"
    if manifest.exists():
        info = json.loads(manifest.read_text())
        legacy = f"ok, {len(info.get('files', {}))} files, manifest sha256 {info.get('sha256', '')[:16]}"
    else:
        legacy = "missing (M1.1 snapshot)"
    rows.append(("legacy", h.legacy, legacy))
    golden = h.legacy_golden / "SHA256SUMS"
    rows.append(("legacy-golden", h.legacy_golden, f"ok, {len(golden.read_text().splitlines())} scoreboards" if golden.exists() else "missing"))
    return rows
