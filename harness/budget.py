"""Run budget (DESIGN.md section 9)."""
from __future__ import annotations


def core_budget(systems: int = 4, held_out_repeats: int = 3, pilot_tasks: int = 22, held_out_tasks: int = 22) -> dict:
    rows = [
        ("Pilot at 30 minutes", pilot_tasks * systems, pilot_tasks * systems * 0.5),
        ("Pilot at 10 minutes", pilot_tasks * systems, pilot_tasks * systems * 10 / 60),
        ("Held-out campaign", held_out_tasks * systems * held_out_repeats, held_out_tasks * systems * held_out_repeats * 0.5),
    ]
    runs = sum(r[1] for r in rows)
    hours = sum(r[2] for r in rows)
    return {
        "rows": [{"stage": a, "runs": b, "agent_hours": round(c, 2)} for a, b, c in rows],
        "core_runs": runs, "core_agent_hours": round(hours, 2),
        "smoke_pass_hours_per_system": round(11 * 5 / 60 + 11 * 10 / 60, 2),
        "standard_pass_hours_per_system": round(22 * 10 / 60, 2),
        "optional_t_30min_runs": 11 * systems, "optional_t_30min_hours": 11 * systems * 0.5,
        "not_included": ["memory screen", "judging", "evaluator-invalid replacements", "extra robustness conditions", "PI extension", "operator and expert time"],
    }
