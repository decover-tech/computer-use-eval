#!/usr/bin/env python3
"""Recompute every derived figure and ranking in gold.json from its cells.

Standard library only. Usage: python3 compute.py   (rewrites gold.json in place)

Inputs: gold["cells"] (values plus the helper fields per_tb, min_billable_tb,
base_fee_usd, tiers, rule, multiple, free_requests), gold["workloads"] and the
old/new prices in gold["changes"]. Conventions are listed in gold["calc_conventions"].
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "gold.json")


def load():
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def tiered(amount, tiers):
    """tiers: [[cumulative_upper_bound_gb or None, usd_per_gb], ...]"""
    cost, lower = 0.0, 0.0
    for upper, price in tiers:
        if amount <= lower:
            break
        top = amount if upper is None else min(amount, upper)
        cost += (top - lower) * price
        if upper is None:
            break
        lower = upper
    return cost


def cost(cells, e, w, override=None):
    """Monthly USD cost breakdown of workload w at entity e; None if not eligible."""
    o = override or {}
    c = lambda a: cells[(e, a)]
    S, E = w["stored_gb"], w["egress_gb"]
    sp = c("storage_price")
    included = o.get("included_storage", c("included_storage")["value"])
    billable = max(S - included, 0.0)
    if "per_tb" in sp and "storage_price" not in o:
        tb = billable / 1000.0
        tb = max(tb, sp.get("min_billable_tb", 0))
        storage = tb * sp["per_tb"]
    else:
        gb = billable
        if "min_billable_tb" in sp:
            gb = max(gb, sp["min_billable_tb"] * 1000.0)
        storage = gb * o.get("storage_price", sp["value"])
    storage += sp.get("base_fee_usd", 0.0)

    fe, ep = c("free_egress"), c("egress_price")
    rule = fe["rule"]
    if rule == "unlimited":
        billable_e = 0.0
    elif rule == "fixed":
        billable_e = max(E - o.get("free_egress", fe["value"]), 0.0)
    elif rule == "multiple_of_storage":
        billable_e = max(E - fe["multiple"] * S, 0.0)
    elif rule == "policy_cap_multiple_of_storage":
        if E > fe["multiple"] * S:
            return None
        billable_e = 0.0
    else:
        raise ValueError(rule)
    tiers = o.get("tiers", ep.get("tiers", [[None, ep["value"]]]))
    egress = tiered(billable_e, tiers)

    def req(attr, n):
        cell = c(attr)
        return max(n - cell.get("free_requests", 0), 0) / 1e6 * cell["value"]

    writes, reads = req("write_request_price", w["writes"]), req("read_request_price", w["reads"])
    total = storage + egress + writes + reads
    return {"storage": round(storage, 2), "egress": round(egress, 2), "writes": round(writes, 2),
            "reads": round(reads, 2), "total": round(total, 2)}


def main():
    g = load()
    cells = {(c["entity"], c["attribute"]): c for c in g["cells"]}
    ents = [e["key"] for e in g["entities"]]
    W = g["workloads"]
    changes = {c["key"]: c for c in g["changes"]}

    table = {wk: {e: cost(cells, e, w) for e in ents} for wk, w in W.items()}
    g["workload_costs"] = {"note": "Written by compute.py. USD per month; null = not eligible (Wasabi free-egress policy).",
                           **table}
    tot = lambda wk, e: table[wk][e]["total"]

    vals, accepted = {}, {}
    for e in ents:
        vals["cost_w1_" + e] = tot("w1", e)
        vals["cost_w1x3_" + e] = tot("w1x3", e)
    # defensible alternates
    az_alt = {"tiers": [[10000, 0.08], [50000, 0.065], [150000, 0.06], [None, 0.04]]}  # 'Internet' routing preference
    gcs_alt = {"included_storage": 5, "free_egress": 100}  # if Always Free is applied
    wasabi_alt = {"storage_price": 0.0078}  # Wasabi's own per-GB figure
    for wk, pre in (("w1", "cost_w1_"), ("w1x3", "cost_w1x3_")):
        accepted[pre + "azure"] = [cost(cells, "azure", W[wk], az_alt)["total"]]
        accepted[pre + "gcs"] = [cost(cells, "gcs", W[wk], gcs_alt)["total"]]
        accepted[pre + "wasabi"] = [cost(cells, "wasabi", W[wk], wasabi_alt)["total"]]
    w1 = [vals["cost_w1_" + e] for e in ents]
    vals["w1_annual_spread"] = round((max(w1) - min(w1)) * 12, 2)
    vals["w1_ratio_most_to_least"] = round(max(w1) / min(w1), 2)
    vals["w1x3_aws_increase_pct"] = round(vals["cost_w1x3_aws"] / vals["cost_w1_aws"] - 1, 4)
    vals["cost_w2_r2"] = tot("w2", "r2")
    vals["cost_w2_b2"] = tot("w2", "b2")
    vals["cost_w3_b2"] = tot("w3", "b2")
    vals["cost_w3_wasabi"] = tot("w3", "wasabi")
    wc, bc = changes["wasabi_price_increase"], changes["b2_price_increase"]
    vals["wasabi_increase_pct"] = round(wc["new_value"] / wc["old_value"] - 1, 4)
    vals["b2_increase_pct"] = round(bc["new_value"] / bc["old_value"] - 1, 4)
    vals["wasabi_increase_annual_w1"] = round((wc["new_value"] - wc["old_value"]) * W["w1"]["stored_gb"] / 1000 * 12, 2)
    slas = {cells[(e, "sla_uptime")]["value"] for e in ents}
    assert len(slas) == 1, "SLA commitments differ; revisit sla_downtime_minutes"
    vals["sla_downtime_minutes"] = round((1 - slas.pop() / 100) * 30 * 24 * 60, 2)

    for d in g["derived"]:
        if d["key"] not in vals:
            raise SystemExit("no calculation for derived key " + d["key"])
        d["value"] = vals[d["key"]]
        if d["key"] in accepted:
            d["accepted"] = accepted[d["key"]]
    unused = set(vals) - {d["key"] for d in g["derived"]}
    assert not unused, unused

    def order(wk):
        elig = [e for e in ents if table[wk][e] is not None]
        return sorted(elig, key=lambda e: (table[wk][e]["total"], ents.index(e)))

    by = {"rank_cost_w1": order("w1"), "rank_cost_w1x3": order("w1x3"), "rank_cost_w2": order("w2"),
          "rank_cost_w3": order("w3"),
          "rank_storage_price": sorted(ents, key=lambda e: (cells[(e, "storage_price")]["value"], ents.index(e)))}
    for r in g["rankings"]:
        r["order"] = by[r["key"]]

    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(g, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for wk in W:
        print(wk, {e: (table[wk][e]["total"] if table[wk][e] else None) for e in ents})
    for d in g["derived"]:
        print("%-28s %s %s" % (d["key"], d["value"], d.get("accepted", "")))
    for r in g["rankings"]:
        print(r["key"], r["order"])


if __name__ == "__main__":
    main()
