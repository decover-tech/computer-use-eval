"""Markdown report (DESIGN.md section 8, B.11). Depth and breadth are reported separately; no pooled headline."""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean, median

from . import stats
from .aggregate import select, to_data

WIN_ALPHA = 0.05


def pct(x: float) -> str:
    return "n/a" if x != x else f"{100 * x:.1f}%"


def _rate_block(rows, shape, reference, resamples, seed, threshold, metric="usable"):
    sub = select(rows, shape=shape)
    sub = [r for r in sub if r["scored"]]
    if not sub:
        return None
    data = to_data(sub, metric)
    if len(data) < 2:
        return {"single": True, "data": data}
    res = stats.paired_hierarchical_bootstrap(data, reference, resamples, seed)
    adj = stats.holm({s: d["p_boot"] for s, d in res["differences"].items()})
    for s, d in res["differences"].items():
        d["p_holm"] = adj[s]
        d["meets_rule"] = bool(adj[s] < WIN_ALPHA and d["ci95"][0] >= threshold and d["diff"] >= threshold)
    return res


def _fmt_rate(res, metric_pct=True):
    f = pct if metric_pct else (lambda v: f"{v:.1f}")
    lines = ["| System | Point | 95% CI |", "|---|---:|---|"]
    for s, d in sorted(res["systems"].items()):
        lines.append(f"| {s} | {f(d['point'])} | {f(d['ci95'][0])} to {f(d['ci95'][1])} |")
    return lines


def _fmt_diff(res, metric_pct=True):
    f = (lambda v: f"{100 * v:+.1f} pts") if metric_pct else (lambda v: f"{v:+.1f}")
    lines = ["| Comparison | Difference | 95% CI | Holm-adjusted p | Meets practical + significance rule |", "|---|---:|---|---:|---|"]
    for s, d in sorted(res["differences"].items()):
        lines.append(f"| {d['reference']} minus {s} | {f(d['diff'])} | {f(d['ci95'][0])} to {f(d['ci95'][1])} | {d['p_holm']:.3f} | {'yes' if d['meets_rule'] else 'no'} |")
    return lines


def build_report(rows: list[dict], reference: str, resamples: int = 10_000, seed: int = 20261027, threshold: float = 0.10, title: str = "Evaluation report") -> str:
    core = select(rows, track="core")
    research = [r for r in core if r["type"] in "RMFA"]
    L = [f"# {title}", ""]
    scored = [r for r in rows if r["scored"] and not r["excluded"]]
    prov = sum(1 for r in scored if r["provisional"])
    L += [f"Runs: {len(rows)} total, {len(scored)} scored, {sum(r['excluded'] for r in rows)} excluded as evaluator_invalid. "
          f"Bootstrap: paired hierarchical, {resamples} resamples, seed {seed}. Reference system: **{reference}**. Practical threshold: {100 * threshold:.0f} points (predeclare before holdout access).", ""]
    if prov:
        L += [f"> **{prov} scored runs are provisional**: critical findings or judge disagreements have not been human-adjudicated. Do not publish them as results.", ""]
    L += ["> Intervals capture variation in this authored task set, not all knowledge work. With two held-out tasks per persona, persona results are exploratory. "
          "A breadth-only win is a breadth finding, not evidence of long-horizon research.", ""]

    L += ["## Headline: usable-deliverable rate", ""]
    for shape, label in (("depth", "Depth tasks (headline)"), ("breadth", "Breadth tasks (reported beside it)")):
        res = _rate_block(research, shape, reference, resamples, seed, threshold)
        L += [f"### {label}", ""]
        if not res:
            L += ["No scored runs.", ""]
        elif res.get("single"):
            L += ["Only one system has data; no paired comparison.", ""]
        else:
            L += _fmt_rate(res) + [""] + _fmt_diff(res) + [f"", f"Resampled {res['tasks']} tasks across {res['personas']} personas.", ""]

    L += ["## Quality score (0 to 100)", ""]
    for shape in ("depth", "breadth"):
        sub = [r for r in select(research, shape=shape) if r["scored"]]
        if len({r["system"] for r in sub}) >= 2:
            res = stats.paired_hierarchical_bootstrap(to_data(sub, "quality"), reference, resamples, seed)
            L += [f"### {shape.capitalize()}", ""] + _fmt_rate(res, metric_pct=False) + [""]

    L += ["## Operations", "", "| System | Runs | " + " | ".join(["completed", "timed_out", "product_error", "budget_exhausted", "unsupported_capability"]) + " | critical-error rate | artifact validity | interventions/run |", "|---|---:|" + "---:|" * 5 + "---:|---:|---:|"]
    by_sys = defaultdict(list)
    for r in select(rows):
        by_sys[r["system"]].append(r)
    for s, rs in sorted(by_sys.items()):
        c = Counter(r["state"] for r in rs)
        sc = [r for r in rs if r["scored"]]
        crit = mean(1.0 if r["critical"] else 0.0 for r in sc) if sc else float("nan")
        art = [r for r in sc if r["artifact_ok"] is not None]
        L.append(f"| {s} | {len(rs)} | " + " | ".join(str(c.get(k, 0)) for k in ("completed", "timed_out", "product_error", "budget_exhausted", "unsupported_capability"))
                 + f" | {pct(crit)} | {pct(mean(1.0 if r['artifact_ok'] else 0.0 for r in art)) if art else 'n/a'} | {mean(r['interventions'] for r in rs):.2f} |")
    L += ["", "Completion time covers every run, including failures; the successful-only median is conditional on success.", "",
          "| System | Median minutes (all runs) | Median minutes (usable only, conditional) |", "|---|---:|---:|"]
    for s, rs in sorted(by_sys.items()):
        allm = [r["minutes"] for r in rs if r["minutes"] is not None]
        okm = [r["minutes"] for r in rs if r["usable"] == 1.0 and r["minutes"] is not None]
        L.append(f"| {s} | {median(allm):.1f} | {median(okm):.1f} |" if allm and okm else f"| {s} | {median(allm):.1f} | n/a |" if allm else f"| {s} | n/a | n/a |")

    L += ["", "## Cost", "", "Dollars are compared only where accounting is known. Subscription allocation, credits and unknown costs get their own columns. Cost per usable deliverable is total observed cost divided by usable runs; zero usable runs is undefined.", "",
          "| System | Accounting basis | Runs with known $ | Total known $ | Runs with unknown cost | Usable runs | $ per usable |", "|---|---|---:|---:|---:|---:|---|"]
    for s, rs in sorted(by_sys.items()):
        known = [r for r in rs if r["cost_usd"] is not None]
        unk = len(rs) - len(known)
        usable = sum(1 for r in rs if r["usable"] == 1.0)
        tot = sum(r["cost_usd"] for r in known)
        per = f"{tot / usable:.2f}" if usable and not unk else ("undefined" if not usable else "incomplete (unknown costs)")
        L.append(f"| {s} | {', '.join(sorted({str(r['cost_basis']) for r in rs}))} | {len(known)} | {tot:.2f} | {unk} | {usable} | {per} |")

    L += ["", "## Personas (exploratory)", "", "Usable rate by persona and system. Two held-out tasks per persona cannot establish occupational superiority.", ""]
    systems = sorted(by_sys)
    L += ["| Persona | " + " | ".join(systems) + " |", "|---|" + "---:|" * len(systems)]
    for p in sorted({r["persona"] for r in research}):
        cells = []
        for s in systems:
            v = [r["usable"] for r in research if r["persona"] == p and r["system"] == s and r["scored"]]
            cells.append(pct(mean(v)) if v else "n/a")
        L.append(f"| {p} | " + " | ".join(cells) + " |")

    L += ["", "## Most-missed checklist items", ""]
    for s in systems:
        miss = Counter()
        for r in research:
            if r["system"] == s and r["scored"]:
                for k, v in r["items"].items():
                    if v < 1 and "-MN" not in k:
                        miss[k] += 1
        if miss:
            L.append(f"- **{s}**: " + ", ".join(f"{k} ({n})" for k, n in miss.most_common(8)))

    diag = [r for r in core if r["type"] in ("T", "C") and r["scored"]]
    if diag:
        L += ["", "## Diagnostics: trap and control tasks (not in the research headline)", "", "| System | T mean | C mean |", "|---|---:|---:|"]
        for s in systems:
            t = [r["quality"] for r in diag if r["system"] == s and r["type"] == "T"]
            c = [r["quality"] for r in diag if r["system"] == s and r["type"] == "C"]
            L.append(f"| {s} | {mean(t):.1f} | {mean(c):.1f} |" if t and c else f"| {s} | {mean(t):.1f} | n/a |" if t else f"| {s} | n/a | {mean(c):.1f} |" if c else f"| {s} | n/a | n/a |")

    repl = [r for r in rows if r["replaces"]]
    L += ["", "## Protocol deviations", "", f"- Replacement runs: {len(repl)}", f"- Runs with late (ungraded) artifacts: {sum(1 for r in rows if r['late_artifacts'])}", ""]
    return "\n".join(L)


def tier_correlation(rows: list[dict], gate: float = 0.6) -> dict:
    """Per-system Spearman between each task's 10-minute (standard) and 30-minute (long) quality."""
    out = {}
    for s in sorted({r["system"] for r in rows}):
        by = defaultdict(dict)
        for r in rows:
            if r["system"] == s and r["scored"] and not r["excluded"] and r["tier"] in ("standard", "long"):
                by[r["task"]].setdefault(r["tier"], []).append(r["quality"])
        pairs = [(mean(v["standard"]), mean(v["long"])) for v in by.values() if "standard" in v and "long" in v]
        rho = stats.spearman([a for a, _ in pairs], [b for _, b in pairs]) if pairs else float("nan")
        out[s] = {"n_tasks": len(pairs), "spearman": rho, "passes": bool(rho == rho and rho >= gate)}
    return out
