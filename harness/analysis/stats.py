"""Statistics from DESIGN.md sections 7 and 8: paired hierarchical bootstrap, Holm, Spearman, kappa, ICC."""
from __future__ import annotations

import math
import random
from statistics import mean
from typing import Sequence

# data[system][persona][task] = list of per-run metric values (one per repeat)
Data = dict[str, dict[str, dict[str, list[float]]]]


def macro(data_sys: dict[str, dict[str, list[float]]]) -> float:
    """Average repeats within task, tasks within persona, then macro-average personas."""
    per_persona = [mean(mean(r) for r in tasks.values()) for tasks in data_sys.values() if tasks]
    return mean(per_persona) if per_persona else float("nan")


def paired_hierarchical_bootstrap(data: Data, reference: str, n: int = 10_000, seed: int = 0) -> dict:
    """Sample tasks within persona and repeats within each selected task, keeping product pairing and
    fixed persona weights. Only tasks present for every system enter the resample."""
    systems = sorted(data)
    personas = sorted(set.intersection(*[set(data[s]) for s in systems]))
    tasks = {p: sorted(set.intersection(*[set(data[s][p]) for s in systems])) for p in personas}
    personas = [p for p in personas if tasks[p]]
    nreps = {(p, t): min(len(data[s][p][t]) for s in systems) for p in personas for t in tasks[p]}
    rng = random.Random(seed)
    boots = {s: [] for s in systems}
    for _ in range(n):
        acc = {s: [] for s in systems}
        for p in personas:
            drawn = [rng.choice(tasks[p]) for _ in tasks[p]]
            picks = []
            for t in drawn:
                k = nreps[(p, t)]
                picks.append((t, [rng.randrange(k) for _ in range(k)]))
            for s in systems:
                acc[s].append(mean(mean(data[s][p][t][i] for i in idx) for t, idx in picks))
        for s in systems:
            boots[s].append(mean(acc[s]))
    point = {s: macro({p: {t: data[s][p][t][: nreps[(p, t)]] for t in tasks[p]} for p in personas}) for s in systems}
    out = {"seed": seed, "resamples": n, "personas": len(personas), "tasks": sum(len(v) for v in tasks.values()), "systems": {}, "differences": {}}
    for s in systems:
        out["systems"][s] = {"point": point[s], "ci95": _ci(boots[s])}
    for s in systems:
        if s == reference:
            continue
        diffs = [a - b for a, b in zip(boots[reference], boots[s])]
        lo, hi = _ci(diffs)
        p_two = 2 * min(sum(d <= 0 for d in diffs) / n, sum(d >= 0 for d in diffs) / n)
        out["differences"][s] = {"reference": reference, "diff": point[reference] - point[s], "ci95": (lo, hi), "p_boot": min(1.0, max(p_two, 1 / n))}
    return out


def _ci(xs: Sequence[float], level: float = 0.95) -> tuple[float, float]:
    s = sorted(xs)
    a = (1 - level) / 2
    return s[int(a * (len(s) - 1))], s[int((1 - a) * (len(s) - 1))]


def holm(pvals: dict[str, float]) -> dict[str, float]:
    """Holm-Bonferroni adjusted p-values."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, running = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def _ranks(xs: Sequence[float]) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x: Sequence[float], y: Sequence[float]) -> float:
    if len(x) < 3:
        return float("nan")
    rx, ry = _ranks(x), _ranks(y)
    mx, my = mean(rx), mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


def weighted_kappa(a: Sequence[int], b: Sequence[int], categories: Sequence[int] | None = None) -> float:
    """Quadratic-weighted Cohen's kappa for ordinal ratings."""
    cats = sorted(set(categories) if categories is not None else set(a) | set(b))
    k, n = len(cats), len(a)
    idx = {c: i for i, c in enumerate(cats)}
    obs = [[0.0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[idx[x]][idx[y]] += 1
    ra = [sum(r) for r in obs]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    w = lambda i, j: ((i - j) ** 2) / ((k - 1) ** 2) if k > 1 else 0
    num = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k))
    den = sum(w(i, j) * ra[i] * cb[j] / n for i in range(k) for j in range(k))
    return 1 - num / den if den else 1.0


def icc_2_1(ratings: Sequence[Sequence[float]]) -> float:
    """ICC(2,1): two-way random effects, single rater, absolute agreement. ratings[target][rater]."""
    n, k = len(ratings), len(ratings[0])
    grand = mean(x for r in ratings for x in r)
    row_m = [mean(r) for r in ratings]
    col_m = [mean(ratings[i][j] for i in range(n)) for j in range(k)]
    msr = k * sum((m - grand) ** 2 for m in row_m) / (n - 1)
    msc = n * sum((m - grand) ** 2 for m in col_m) / (k - 1)
    sse = sum((ratings[i][j] - row_m[i] - col_m[j] + grand) ** 2 for i in range(n) for j in range(k))
    mse = sse / ((n - 1) * (k - 1))
    den = msr + (k - 1) * mse + k * (msc - mse) / n
    return (msr - mse) / den if den else float("nan")


def icc_bootstrap_ci(ratings: Sequence[Sequence[float]], n: int = 2000, seed: int = 0) -> tuple[float, float]:
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        s = [ratings[rng.randrange(len(ratings))] for _ in ratings]
        try:
            v = icc_2_1(s)
        except ZeroDivisionError:
            continue
        if not math.isnan(v):
            vals.append(v)
    return _ci(vals) if vals else (float("nan"), float("nan"))
