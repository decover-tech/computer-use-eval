"""The capability matrix (decover-eval PLAN M2.8): what each system can do, with evidence, per campaign.

Rows are the items in config/ux_capabilities.yaml (preflight facts and the 12 UX checks); each system's
answers live in ``~/.cueval/data/matrix/<system>.yaml`` because they describe products as they are this
month, not code. `cueval systems preflight` runs a system's adapter checks and starts its row (every
item unknown, with the reason); evidence then comes from live runs, the operator dry runs and the M9 UI
driver. `cueval systems matrix` renders the table and the UX coverage (yes / applicable).
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml

from .contracts import CapabilityCatalog, SystemCapabilities, load_model
from .home import Home, ensure_dir, home

REPO = Path(__file__).resolve().parents[1]
CATALOG = REPO / "config" / "ux_capabilities.yaml"


def catalog() -> CapabilityCatalog:
    return load_model(CapabilityCatalog, CATALOG)


def matrix_dir(h: Home | None = None) -> Path:
    return (h or home()).data / "matrix"


def load_row(system_id: str, h: Home | None = None) -> SystemCapabilities | None:
    p = matrix_dir(h) / f"{system_id}.yaml"
    return SystemCapabilities.model_validate(yaml.safe_load(p.read_text())) if p.exists() else None


def save_row(row: SystemCapabilities, h: Home | None = None) -> Path:
    p = ensure_dir(matrix_dir(h)) / f"{row.system_id}.yaml"
    p.write_text(yaml.safe_dump(row.model_dump(mode="json"), sort_keys=False, allow_unicode=True, width=110))
    return p


def missing(row: SystemCapabilities, cat: CapabilityCatalog) -> list[str]:
    """Catalog items the row neither answers nor explains."""
    answered = set(row.facts) | set(row.ux) | set(row.unknown)
    return [i.id for i in cat.facts + cat.ux if i.id not in answered]


def start_row(system_id: str, reason: str, checked_by: str = "cueval systems preflight") -> SystemCapabilities:
    """A new row with every item unknown for ``reason`` (evidence replaces each as it comes in)."""
    cat = catalog()
    return SystemCapabilities(system_id=system_id, checked_utc=datetime.now(timezone.utc), checked_by=checked_by,
                              unknown={i.id: reason for i in cat.facts + cat.ux})


def coverage(row: SystemCapabilities) -> tuple[int, int]:
    """(yes, applicable) over the UX checks; n/a is not applicable; unknown counts as applicable, not yes; a yes
    shown only against a fake is not a product capability and does not count."""
    cat = catalog()
    yes = sum(1 for i in cat.ux if i.id in row.ux and row.ux[i.id].value == "yes" and row.ux[i.id].evidence_kind != "fake")
    applicable = sum(1 for i in cat.ux if not (i.id in row.ux and row.ux[i.id].value == "n/a"))
    return yes, applicable


def render(system_ids: list[str], h: Home | None = None) -> str:
    """The matrix as a markdown table; unknown cells are marked and their reasons listed below."""
    cat = catalog()
    rows = {s: load_row(s, h) for s in system_ids}
    head = "| Item | " + " | ".join(system_ids) + " |\n|---|" + "---|" * len(system_ids)
    lines, reasons = [head], []
    for kind, items in (("facts", cat.facts), ("ux", cat.ux)):
        for item in items:
            cells = []
            for s in system_ids:
                row = rows[s]
                if row is None:
                    cells.append("no row")
                elif item.id in row.facts or item.id in row.ux:
                    answer = row.facts.get(item.id) or row.ux[item.id]
                    cells.append(answer.value + (" (fake only)" if answer.evidence_kind == "fake" else ""))
                else:
                    cells.append("unknown*")
                    reasons.append(f"- {s} / {item.id}: {row.unknown.get(item.id, 'no reason given')}")
            lines.append(f"| {item.label} | " + " | ".join(cells) + " |")
    cov = []
    for s, row in rows.items():
        if row is not None:
            yes, applicable = coverage(row)
            unknown = sum(1 for i in cat.ux if i.id in row.unknown)
            cov.append(f"{s} {yes}/{applicable}" + (f" ({unknown} not yet known)" if unknown else ""))
    out = ("\n".join(lines) + "\n\nUX coverage, checks shown with product evidence / checks that apply (an unknown check "
           "counts as applying; a fake-only yes does not count): " + ", ".join(cov))
    return out + ("\n\n*Unknown, with the reason:\n" + "\n".join(dict.fromkeys(reasons)) if reasons else "")
