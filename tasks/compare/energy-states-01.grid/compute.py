#!/usr/bin/env python3
"""Recompute every calculated figure in gold.json from its cells. Standard library only.

    python3 -I compute.py            # rewrite gold.json in place
    python3 -I compute.py --check    # exit 1 if anything stored differs from the recomputation

What it does:
  1. composite cells (those with "components") are recomputed from their components;
  2. every entry in "derived" gets its value and its statement (from statement_template);
  3. every entry in "rankings" gets its order and the per-entity values behind it.
"""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold.json")
gold = json.load(open(PATH))
before = json.dumps(gold, sort_keys=True)
ENT = [e["key"] for e in gold["entities"]]
cell = {(c["entity"], c["attribute"]): c for c in gold["cells"]}
ref = gold["reference_values"]

# 1. composite cells
for c in gold["cells"]:
    comp = c.get("components")
    if not comp:
        continue
    if c["attribute"] == "lowcarbon_gen_ytd_2026":
        c["value"] = round(sum(x["value"] for x in comp.values()), 1)
    elif c["attribute"] == "co2_intensity_2025":
        c["value"] = round(comp["co2_thousand_metric_tons_2025"]["value"]
                           / comp["net_generation_thousand_mwh_2025"]["value"] * 1000, 1)
    else:
        raise SystemExit("unknown composite " + c["attribute"])


def v(entity, attribute):
    return cell[(entity, attribute)]["value"]


MWH = ref["load.mw"]["value"] * ref["load.load_factor"]["value"] * ref["load.hours"]["value"]  # 788,400


def yoy(e):
    return (v(e, "ind_price_ytd_2026") / v(e, "ind_price_ytd_2025") - 1) * 100


def cost(e, attribute="ind_price_ytd_2026"):
    # cents/kWh * 10 = $/MWh
    return MWH * v(e, attribute) * 10 / 1e6


def sales_growth(e):
    return (v(e, "sales_ytd_2026") / v(e, "sales_ytd_2025") - 1) * 100


def low_share(e):
    return v(e, "lowcarbon_gen_ytd_2026") / v(e, "netgen_total_ytd_2026") * 100


SERIES = {
    "ind_price_yoy_pct": yoy, "sales_growth_pct": sales_growth, "lowcarbon_share_pct": low_share,
    "annual_cost_musd": cost,
}
SINGLE = {
    "annual_cost_spread_musd": lambda: cost("il") - cost("tx"),
    "annual_cost_increase_musd.oh": lambda: cost("oh") - cost("oh", "ind_price_ytd_2025"),
    "ind_price_ratio_max_min": lambda: v("il", "ind_price_ytd_2026") / v("tx", "ind_price_ytd_2026"),
    "tx_ind_discount_vs_us_pct": lambda: (1 - v("tx", "ind_price_ytd_2026")
                                          / ref["us.ind_price_ytd_2026"]["value"]) * 100,
    "com_premium_over_ind_pct.va": lambda: (v("va", "com_price_ytd_2026") / v("va", "ind_price_ytd_2026") - 1) * 100,
    "co2_intensity_ratio_oh_wa": lambda: v("oh", "co2_intensity_2025") / v("wa", "co2_intensity_2025"),
    "saidi_ratio_va_il": lambda: v("va", "saidi_ex_med_2025") / v("il", "saidi_ex_med_2025"),
    "cap_added_share_tx_pct": lambda: v("tx", "cap_added_2026") / sum(v(e, "cap_added_2026") for e in ENT) * 100,
}

# 2. derived
for d in gold["derived"]:
    k = d["key"]
    if k in SINGLE:
        val = SINGLE[k]()
    else:
        series, _, e = k.rpartition(".")
        val = SERIES[series](e)
    d["value"] = round(val, 2)
    d["statement"] = d["statement_template"].format(value=d["value"])

# 3. rankings
for r in gold["rankings"]:
    key = r["attribute_or_derived"]
    f = SERIES.get(key) or (lambda e, key=key: v(e, key))
    vals = {e: round(f(e), 2) for e in ENT}
    r["values"] = vals
    r["order"] = sorted(ENT, key=lambda e: vals[e], reverse=(r["direction"] == "descending"))
    # the same ranking using each cell's first accepted alternative, to show whether the order is definition-proof
    if (ENT[0], key) in cell and all(cell[(e, key)]["accepted"] for e in ENT):
        alt = {e: cell[(e, key)]["accepted"][0]["value"] for e in ENT}
        r["order_with_first_accepted_alternative"] = sorted(ENT, key=lambda e: alt[e],
                                                            reverse=(r["direction"] == "descending"))
    if key == "lowcarbon_share_pct":
        alt = {e: cell[(e, "lowcarbon_gen_ytd_2026")]["accepted"][0]["value"] / v(e, "netgen_total_ytd_2026") * 100
               for e in ENT}
        r["values_with_biomass"] = {e: round(x, 2) for e, x in alt.items()}
        r["order_with_first_accepted_alternative"] = sorted(ENT, key=lambda e: alt[e], reverse=True)

after = json.dumps(gold, sort_keys=True)
if "--check" in sys.argv:
    print("consistent" if after == before else "STALE: gold.json differs from recomputation")
    sys.exit(0 if after == before else 1)
with open(PATH, "w") as fh:
    json.dump(gold, fh, indent=1, ensure_ascii=False)
    fh.write("\n")
for d in gold["derived"]:
    print("%-34s %10.2f  %s" % (d["key"], d["value"], d["unit"]))
for r in gold["rankings"]:
    print(r["key"], r["order"], r["values"])
    if "order_with_first_accepted_alternative" in r:
        print("   alt:", r["order_with_first_accepted_alternative"], r.get("values_with_biomass", ""))
