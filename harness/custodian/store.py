"""The encrypted held-out store and the custodian-only operations on it.

Layout of ``~/.cueval/custodian/frontier-v1/`` (mode 700):

- ``recipient.txt``: the custodian's public age recipient (not secret).
- ``tasks/H-<8 hex>.yaml.age`` and ``H-<8 hex>.rubric.yaml.age``: ciphertext only.
- ``seal.json``: opaque id, family and plaintext hashes of every sealed task (no text).
- ``access.log``: one JSON line per custodian command, each carrying the hash of the line
  before it, so a line edited, removed or reordered inside the log is detectable. Lines cut from
  the end, or a log rewritten whole, still chain; they show only against a head hash noted
  earlier, which is why ``verify`` prints the head for the custodian to keep outside the store.

The custodian's identity (private key) never lives in the store: it is a passphrase-
protected file the custodian keeps, unlocked in memory for one command.
"""
from __future__ import annotations

import getpass
import hashlib
import json
import os
import secrets
import stat
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pyrage
import yaml
from pyrage import passphrase, x25519

from ..home import Home, ensure_dir
from ..models import Rubric, Task

ROLE_ENV = "CUEVAL_ROLE"
GENESIS = "0" * 64


class CustodianRefused(RuntimeError):
    """A custodian operation refused: wrong role, missing or unsafe store, bad identity."""


def require_role() -> None:
    if os.environ.get(ROLE_ENV) != "custodian":
        raise CustodianRefused(f"custodian commands run only with {ROLE_ENV}=custodian: held-out material is for the "
                               "custodian alone, never for anyone who tunes Decover")


def require_store(h: Home) -> Path:
    require_role()
    d = h.custodian
    if not d.is_dir():
        raise CustodianRefused(f"no custodian store at {d}: the custodian creates it with `cueval custodian init`")
    if stat.S_IMODE(d.stat().st_mode) != 0o700:
        raise CustodianRefused(f"{d} must be mode 700")
    return d


# --- access log ---------------------------------------------------------------------------

def _line_hash(prev: str, record: dict) -> str:
    return hashlib.sha256((prev + json.dumps(record, sort_keys=True)).encode()).hexdigest()


def log_access(store: Path, command: str, detail: str = "") -> None:
    log = store / "access.log"
    lines = log.read_text().splitlines() if log.exists() else []
    prev = json.loads(lines[-1])["hash"] if lines else GENESIS
    record = {"utc": datetime.now(timezone.utc).isoformat(), "user": getpass.getuser(), "command": command, "detail": detail, "prev": prev}
    with open(log, "a") as f:
        f.write(json.dumps({**record, "hash": _line_hash(prev, record)}) + "\n")
    log.chmod(0o600)


def verify_log(store: Path) -> tuple[bool, int, str]:
    """(intact, entries checked, head hash). An edited, removed or reordered line breaks the chain; a cut tail or
    a whole rewrite does not, so the head must match the one the custodian noted last time."""
    require_role()
    log = store / "access.log"
    prev, n = GENESIS, 0
    for line in log.read_text().splitlines() if log.exists() else []:
        entry = json.loads(line)
        digest = entry.pop("hash")
        if entry.get("prev") != prev or _line_hash(prev, entry) != digest:
            return False, n, prev
        prev, n = digest, n + 1
    return True, n, prev


# --- keys ---------------------------------------------------------------------------------

def keygen(out: Path, secret_phrase: str) -> str:
    """Write a new identity, encrypted with the custodian's passphrase, to ``out``; return its public recipient."""
    require_role()
    if out.exists():
        raise CustodianRefused(f"{out} exists; refusing to overwrite an identity")
    if len(secret_phrase) < 12:
        raise CustodianRefused("use a passphrase of at least 12 characters")
    identity = x25519.Identity.generate()
    out.write_bytes(passphrase.encrypt(str(identity).encode(), secret_phrase))
    out.chmod(0o600)
    return str(identity.to_public())


def load_identity(path: Path, secret_phrase: str) -> x25519.Identity:
    require_role()
    try:
        return x25519.Identity.from_str(passphrase.decrypt(path.read_bytes(), secret_phrase).decode())
    except (pyrage.DecryptError, pyrage.IdentityError, OSError, UnicodeDecodeError) as e:
        raise CustodianRefused("the identity could not be unlocked (wrong passphrase or not an identity file)") from e


def init(h: Home, recipient: str) -> Path:
    require_role()
    try:
        x25519.Recipient.from_str(recipient)
    except pyrage.RecipientError as e:
        raise CustodianRefused("not an age X25519 recipient (age1…)") from e
    store = ensure_dir(h.custodian, private=True)
    h.custodian.parent.chmod(0o700)
    if (store / "recipient.txt").exists():
        raise CustodianRefused(f"{store} is already initialised")
    ensure_dir(store / "tasks", private=True)
    (store / "recipient.txt").write_text(recipient + "\n")
    (store / "seal.json").write_text(json.dumps({"sealed": []}, indent=1))
    log_access(store, "init", f"recipient {recipient[:12]}…")
    return store


# --- sealing and opening ------------------------------------------------------------------

def _recipient(store: Path) -> x25519.Recipient:
    return x25519.Recipient.from_str((store / "recipient.txt").read_text().strip())


def _validate(task_path: Path) -> tuple[Task, Rubric]:
    task = Task.model_validate(yaml.safe_load(task_path.read_text()))
    rubric_path = task_path.with_name(task_path.name.replace(".yaml", ".rubric.yaml"))
    if not rubric_path.exists():
        raise CustodianRefused(f"{task_path.name}: no rubric next to it")
    rubric = Rubric.model_validate(yaml.safe_load(rubric_path.read_text()))
    if task.data_class not in ("public", "synthetic"):
        raise CustodianRefused(f"{task_path.name}: held-out tasks must be public or synthetic")
    if rubric.task_id != task.id:
        raise CustodianRefused(f"{task_path.name}: rubric is for {rubric.task_id}")
    return task, rubric


def seal(h: Home, src: Path) -> Counter:
    """Encrypt every task (+ rubric) in ``src`` under a fresh opaque id; return counts per family only.

    The plaintext in ``src`` is the custodian's to delete once the seal is verified.
    """
    store = require_store(h)
    recipient = _recipient(store)
    manifest = json.loads((store / "seal.json").read_text())
    counts: Counter = Counter()
    for task_path in sorted(p for p in src.glob("*.yaml") if not p.name.endswith(".rubric.yaml")):
        task, rubric = _validate(task_path)
        hid = f"H-{secrets.token_hex(4)}"
        task.id, task.split, rubric.task_id = hid, "held_out", hid
        t_bytes = yaml.safe_dump(task.model_dump(mode="json"), sort_keys=False, allow_unicode=True).encode()
        r_bytes = yaml.safe_dump(rubric.model_dump(mode="json"), sort_keys=False, allow_unicode=True).encode()
        (store / "tasks" / f"{hid}.yaml.age").write_bytes(pyrage.encrypt(t_bytes, [recipient]))
        (store / "tasks" / f"{hid}.rubric.yaml.age").write_bytes(pyrage.encrypt(r_bytes, [recipient]))
        family = task.use_case or "unlabelled"
        manifest["sealed"].append({"id": hid, "family": family, "task_sha256": hashlib.sha256(t_bytes).hexdigest(),
                                   "rubric_sha256": hashlib.sha256(r_bytes).hexdigest(),
                                   "sealed_utc": datetime.now(timezone.utc).isoformat()})
        counts[family] += 1
    (store / "seal.json").write_text(json.dumps(manifest, indent=1))
    log_access(store, "seal", json.dumps(dict(counts)))
    return counts


def open_all(h: Home, identity: x25519.Identity) -> list[tuple[Task, Rubric]]:
    """Decrypt every sealed task in memory, checking each against its seal. Nothing is written."""
    store = require_store(h)
    manifest = {e["id"]: e for e in json.loads((store / "seal.json").read_text())["sealed"]}
    out = []
    for hid, entry in sorted(manifest.items()):
        try:
            t_bytes = pyrage.decrypt((store / "tasks" / f"{hid}.yaml.age").read_bytes(), [identity])
            r_bytes = pyrage.decrypt((store / "tasks" / f"{hid}.rubric.yaml.age").read_bytes(), [identity])
        except pyrage.DecryptError as e:
            raise CustodianRefused(f"{hid}: cannot be decrypted with this identity") from e
        if hashlib.sha256(t_bytes).hexdigest() != entry["task_sha256"] or hashlib.sha256(r_bytes).hexdigest() != entry["rubric_sha256"]:
            raise CustodianRefused(f"{hid}: does not match its seal")
        out.append((Task.model_validate(yaml.safe_load(t_bytes)), Rubric.model_validate(yaml.safe_load(r_bytes))))
    log_access(store, "open", f"{len(out)} tasks")
    return out


def counts(h: Home) -> Counter:
    """Sealed tasks per family, from the manifest (no decryption)."""
    store = require_store(h)
    return Counter(e["family"] for e in json.loads((store / "seal.json").read_text())["sealed"])
