"""Human calibration gates (section 7): weighted kappa >= 0.6 and absolute-agreement ICC >= 0.75."""
from __future__ import annotations

from . import stats

KAPPA_GATE, ICC_GATE = 0.6, 0.75


def calibrate(item_pairs: list[tuple[int, int]], totals: list[tuple[float, float]]) -> dict:
    """item_pairs: ordinal ratings (rater1, rater2). totals: task totals per rater."""
    kappa = stats.weighted_kappa([a for a, _ in item_pairs], [b for _, b in item_pairs]) if item_pairs else float("nan")
    icc = stats.icc_2_1([list(t) for t in totals]) if len(totals) >= 3 else float("nan")
    lo, hi = stats.icc_bootstrap_ci([list(t) for t in totals]) if len(totals) >= 3 else (float("nan"), float("nan"))
    return {
        "weighted_kappa": kappa, "kappa_variant": "quadratic", "icc": icc, "icc_variant": "ICC(2,1) absolute agreement",
        "icc_ci95": (lo, hi), "n_items": len(item_pairs), "n_tasks": len(totals),
        "passes": bool(kappa >= KAPPA_GATE and icc >= ICC_GATE),
        "note": "Also inspect prevalence and every critical-error disagreement, not only these two numbers.",
    }
