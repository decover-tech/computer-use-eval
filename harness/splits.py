"""Held-out allocation (DESIGN.md section 2).

44 development + 22 held-out. Per persona: one held-out R/M and one held-out F/A.
Global balance 6R 5M 5F 6A, and at least 6 breadth tasks in the 22. The recorded seed
makes the draw reproducible. Held-out manifests go to a custodian directory outside this repo.
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from .models import RESEARCH_TYPES, Task, dump_yaml


def allocate(tasks: list[Task], seed: int, min_breadth: int = 6) -> dict:
    core = [t for t in tasks if t.track == "core"]
    by_persona: dict[str, dict[str, Task]] = defaultdict(dict)
    for t in core:
        if t.type in RESEARCH_TYPES:
            by_persona[t.persona][t.type] = t
    personas = sorted(by_persona)
    if len(personas) != 11 or any(len(v) != 4 for v in by_persona.values()):
        raise ValueError("expected 11 personas with one R, M, F and A task each")
    rng = random.Random(seed)
    for attempt in range(10_000):
        r_set = set(rng.sample(personas, 6))  # 6 R, 5 M
        f_set = set(rng.sample(personas, 5))  # 5 F, 6 A
        held = []
        for p in personas:
            held.append(by_persona[p]["R" if p in r_set else "M"])
            held.append(by_persona[p]["F" if p in f_set else "A"])
        if sum(1 for t in held if t.work_shape == "breadth") >= min_breadth:
            break
    else:
        raise RuntimeError("no allocation satisfies the breadth floor; author new bundles (section 2)")
    held_ids = sorted(t.id for t in held)
    dev_research = sorted(t.id for t in core if t.type in RESEARCH_TYPES and t.id not in held_ids)
    smoke = sorted(t.id for t in core if t.type in ("T", "C"))
    counts = Counter(t.type for t in held)
    assert counts == {"R": 6, "M": 5, "F": 5, "A": 6}, counts
    return {
        "seed": seed,
        "attempts": attempt + 1,
        "held_out": held_ids,
        "dev_research_pilot": dev_research,
        "dev_smoke": smoke,
        "held_out_types": dict(counts),
        "held_out_breadth": sum(1 for t in held if t.work_shape == "breadth"),
    }


def check_family_leakage(tasks: list[Task], alloc: dict) -> list[str]:
    """No source bundle / question family may cross the dev/held-out boundary."""
    held = set(alloc["held_out"])
    side: dict[str, set[str]] = defaultdict(set)
    for t in tasks:
        if t.track == "core":
            side[t.family].add("held" if t.id in held else "dev")
    return [f"family {fam!r} crosses the split" for fam, s in side.items() if len(s) > 1]


def write_split(tasks_dir: Path, catalog_dir: Path, custodian_dir: Path, alloc: dict) -> None:
    """Dev manifests into tasks/dev, held-out manifests into the custodian directory."""
    from .models import load_task, load_yaml
    dev_dir = tasks_dir / "dev"
    hold_dir = custodian_dir / "holdout"
    dev_dir.mkdir(parents=True, exist_ok=True)
    hold_dir.mkdir(parents=True, exist_ok=True)
    held = set(alloc["held_out"])
    for p in sorted(catalog_dir.glob("*.yaml")):
        if p.name.endswith(".rubric.yaml"):
            continue
        t = load_task(p)
        if t.track != "core":
            continue
        is_held = t.id in held
        t.split = "held_out" if is_held else "dev"
        dest = hold_dir if is_held else dev_dir
        dump_yaml(t.model_dump(mode="json", exclude=t.v3_defaults()), dest / f"{t.id}.yaml")
        rub = catalog_dir / f"{t.id}.rubric.yaml"
        dump_yaml(load_yaml(rub), dest / f"{t.id}.rubric.yaml")
    (custodian_dir / "allocation.json").write_text(json.dumps(alloc, indent=2))
