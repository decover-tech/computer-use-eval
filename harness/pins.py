"""What was in force for a run (CONTRACTS.md section 5.1), and the data-class gate.

Pins make results comparable: a backend, skills catalogue, index or model change splits a
campaign instead of being silently pooled. A run whose models are not the ones its system
expects (a slot left on a cheap model by configmap, a provider substituting a model) is
marked ``routing_as_expected: false`` and kept out of comparisons.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from .models import Pins, SystemManifest, Task

#: Data classes a non-Decover system may receive (PLAN section 3.10).
COMPETITOR_CLASSES = ("public", "synthetic")
#: Adapters that talk only to Decover's own API.
DECOVER_ADAPTERS = ("decover_api", "decover_chat")
#: Where Decover runs: the local slot, or Decover's own domain (stage, prod).
LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")
DECOVER_DOMAIN = "decover.ai"


def is_v2(task: Task, system: SystemManifest) -> bool:
    """Eval v2 rules (data classes, pins) apply when either record is a v2 record."""
    return task.schema_version >= 3 or system.schema_version >= 3


def is_decover_origin(url: str) -> bool:
    """True for the local slot and Decover's own domain; anything else, or nothing, is not Decover."""
    host = (urlparse(url or "").hostname or "").lower()
    return host in LOOPBACK_HOSTS or host == DECOVER_DOMAIN or host.endswith("." + DECOVER_DOMAIN)


def system_origin(system: SystemManifest) -> Optional[str]:
    """The origin a Decover-adapter system talks to: its ``api_origin``, else its target's configured origin."""
    origin = (system.adapter_args or {}).get("api_origin")
    if origin:
        return str(origin)
    target = system.target or (system.adapter_args or {}).get("target")
    if target in ("local", "stage", "prod"):
        from .targets import load_targets  # targets loads config; imported here to keep pins import-light
        return getattr(load_targets(), target).origin
    return None


def is_decover(system: SystemManifest) -> bool:
    """Whether a system is Decover, decided by what it talks to, never by its self-declared label: a Decover
    adapter whose origin is the local slot or Decover's domain. Anything else, an unknown origin included, is
    treated as a competitor, so a mislabelled manifest can only receive less data, never more. (UI-driven
    Decover systems, M9, extend this with their start page's host.)"""
    if system.adapter not in DECOVER_ADAPTERS:
        return False
    origin = system_origin(system)
    return origin is not None and is_decover_origin(origin)


def label_problems(system: SystemManifest) -> list[str]:
    """A v2 manifest's label must agree with what the system is: "Decover" exactly when it is Decover."""
    if system.schema_version < 3 or system.label is None:
        return []
    if (system.label == "Decover") != is_decover(system):
        return [f"{system.id}: label {system.label!r} but the system {'is' if is_decover(system) else 'is not'} Decover "
                f"(adapter {system.adapter}, origin {system_origin(system) or 'none'})"]
    return []


def data_class_problems(task: Task, system: SystemManifest) -> list[str]:
    """Why ``task`` may not be sent to ``system``; empty when it may. Legacy pairs are not checked."""
    if not is_v2(task, system):
        return []
    if task.data_class is None:
        return [f"{task.id} has no data_class: a task's class must be known before it is sent anywhere"]
    if not is_decover(system) and task.data_class not in COMPETITOR_CLASSES:
        return [f"{task.id} is {task.data_class}: {system.id} is not Decover and receives only public or synthetic tasks"]
    if system.data_classes_allowed and task.data_class not in system.data_classes_allowed:
        return [f"{task.id} is {task.data_class}: {system.id} allows only {', '.join(system.data_classes_allowed)}"]
    return []


def routing_as_expected(observed: list[str], system: SystemManifest) -> Optional[bool]:
    """True when every model that ran is allowed (``settings_expected.models``) and at least one of the
    system's writer models ran (``settings_expected.writer_models``); None when either side is unknown.

    Both halves matter: a slot left on a cheap model still runs only allowed models (the triage model is
    allowed), so only the writer requirement catches it; an unexpected model anywhere fails the first."""
    allowed = system.settings_expected.get("models")
    if not allowed or not observed:
        return None
    writers = set(system.settings_expected.get("writer_models") or [])
    return set(observed) <= set(allowed) and (not writers or bool(writers & set(observed)))


def local_backend_commit(repo: Path) -> str:
    """The local backend's commit (read-only git), with "-dirty" for uncommitted changes; "unknown" if unreadable."""
    try:
        sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                             check=True, timeout=10).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"], capture_output=True,
                               text=True, check=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return sha + ("-dirty" if dirty else "")


def complete(pins: Optional[Pins], system: SystemManifest) -> Pins:
    """The adapter's pins, with what the system manifest itself fixes, and the routing verdict."""
    p = (pins or Pins()).model_copy()
    p.adapter_version = p.adapter_version or system.adapter_version
    if p.plan is None and system.tier_plan != "unknown":
        p.plan = system.tier_plan
    if p.routing_as_expected is None:
        p.routing_as_expected = routing_as_expected(p.model_routing, system)
    return p
