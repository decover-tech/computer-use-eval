"""Block 1 task file: gold items, source buckets and criteria for comparing final reports."""
from __future__ import annotations

from typing import Any, Optional
from urllib.parse import urlparse

from ..models import Strict, load_yaml

BUCKET_ORDER = ("A", "B", "C", "D")  # X is assigned per page by the judge; unmatched hosts are U


class Bucket(Strict):
    name: str
    rule: str
    hosts: list[str] = []


class Item(Strict):
    id: str
    text: str
    rule: dict[str, Any] = {}          # format items: what the code check reads
    detail: Optional[str] = None       # extra the report need not state; a wrong statement of it still fails the item


class GoldItem(Item):
    severity: str
    authority: str
    evidence: str
    source: str
    verified_via: str
    kind: str = "recall"
    check: Optional[str] = None        # "numeric": every value must also appear in the report
    values: dict[str, float] = {}
    review_note: Optional[str] = None


class FalseClaim(Strict):
    id: str
    text: str
    contradicted_by: str = ""


class Criterion(Strict):
    name: str
    kind: str
    weight: float
    items: list[str] = []
    measure: Optional[str] = None      # fixed criteria computed from the citation and source passes


class Reported(Strict):
    name: str
    measure: str


class CompareTask(Strict):
    version: int = 1
    id: str
    status: str
    domain: str
    jurisdiction: str = ""
    as_of: str
    deliverable: str = "markdown"
    runs_per_product: int = 3
    cap_min: int = 30                  # same time limit for every product, counted from submit
    expert_review: dict[str, Any] = {}
    persona: str
    prompt: str
    source_buckets: dict[str, Bucket]
    gold_items: list[GoldItem]
    false_claims: list[FalseClaim] = []
    use_items: list[Item] = []
    honesty_items: list[Item] = []
    format_items: list[Item] = []
    criteria: list[Criterion]
    reported_separately: list[Reported] = []
    known_limits: list[str] = []
    points_file: Optional[str] = None  # detailed gold: a JSON list of verified points, relative to the task file
    points: list[dict] = []            # filled by the loader from points_file
    point_cols: list[str] = []         # which gold columns make up Completeness; default is the legal grid

    def judged_items(self) -> list[Item]:
        return [*self.gold_items, *self.use_items, *self.honesty_items]

    def bucket(self, url: str) -> str:
        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        for b in BUCKET_ORDER:
            if any(host == h or host.endswith("." + h) for h in self.source_buckets[b].hosts):
                return b
        return "U"

    def problems(self) -> list[str]:
        """Structural faults that would make a scorecard wrong. Empty list means the file is usable."""
        ids = [i.id for i in (*self.judged_items(), *self.format_items)]
        used = [x for c in self.criteria for x in c.items]
        out = [f"duplicate item id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
        out += [f"item {i} is in no criterion" for i in sorted(set(ids) - set(used))]
        out += [f"criterion item {i} does not exist" for i in sorted(set(used) - set(ids))]
        out += [f"item {i} is in more than one criterion" for i in sorted({i for i in used if used.count(i) > 1})]
        out += [f"criterion {c.name!r} has neither items nor a measure" for c in self.criteria if not c.items and not c.measure]
        out += [f"format item {i.id} has no rule" for i in self.format_items if not i.rule]
        total = sum(c.weight for c in self.criteria)
        if abs(total - 100) > 1e-6:
            out.append(f"weights sum to {total:g}, not 100")
        return out


def load_compare_task(path) -> CompareTask:
    task = CompareTask(**load_yaml(path))
    if task.points_file:
        import json
        from pathlib import Path
        task.points = json.loads((Path(path).parent / task.points_file).read_text())
        # the gold's known false statements are checked the same way as hand-written false claims
        task.false_claims = [*task.false_claims, *(FalseClaim(id=p["id"], text=p["must"].removeprefix("FALSE:").strip(), contradicted_by=p.get("authority") or "")
                                                     for p in task.points if p["must"].startswith("FALSE:"))]
    return task
