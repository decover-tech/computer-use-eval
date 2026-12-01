"""Recomputes every derived figure, table, ranking and conclusion input in gold.json.

Reads gold.json cells (+ aux_cells), checks component sums, and writes `derived`,
`derived_table`, `rankings` and `conclusions` back. Stdlib only.  Usage: python3 compute.py
"""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold.json")
g = json.load(open(PATH))
ENT = [e["key"] for e in g["entities"]]
NAME = {"dal": "Delta", "ual": "United", "aal": "American", "luv": "Southwest", "alk": "Alaska", "jblu": "JetBlue", "ulcc": "Frontier"}

V = {}
for c in g["cells"] + g["aux_cells"]:
    if "components" in c:
        assert abs(sum(c["components"]) - c["value"]) < 1e-9, (c["entity"], c["attribute"])
    V[(c["entity"], c["attribute"])] = c["value"]
assert len(g["cells"]) == len(ENT) * len(g["attributes"])


def v(e, a):
    return V[(e, a)]


def pct(a, b):
    return round(100.0 * a / b, 2)


# ---- per-entity table ---------------------------------------------------------------------
T = {}
for e in ENT:
    r26, r25 = v(e, "revenue_q3_2026"), v(e, "revenue_q3_2025")
    o26, o25 = v(e, "operating_income_q3_2026"), v(e, "operating_income_q3_2025")
    n26, n25 = v(e, "net_income_q3_2026"), v(e, "net_income_q3_2025")
    liq, debt = v(e, "liquidity_sep30_2026"), v(e, "debt_sep30_2026")
    ocf, capex = v(e, "operating_cash_flow_9m_2026"), v(e, "capex_9m_2026")
    ol = v(e, "operating_lease_liabilities_sep30_2026")
    nd = debt - liq
    T[e] = {
        "revenue_yoy_pct": round(100.0 * (r26 / r25 - 1), 2),
        "operating_margin_q3_2026_pct": pct(o26, r26),
        "operating_margin_q3_2025_pct": pct(o25, r25),
        "operating_margin_change_pp": round(pct(o26, r26) - pct(o25, r25), 2),
        "operating_income_change_usd_m": o26 - o25,
        "net_margin_q3_2026_pct": pct(n26, r26),
        "net_income_change_usd_m": n26 - n25,
        "net_debt_usd_m": nd,
        "liquidity_pct_of_debt": pct(liq, debt),
        "lease_adjusted_debt_usd_m": debt + ol,
        "lease_adjusted_net_debt_usd_m": debt + ol - liq,
        "net_debt_to_annualised_q3_operating_income_x": round(nd / (4.0 * o26), 2) if o26 > 0 else None,
        "free_cash_flow_9m_2026_usd_m": ocf - capex,
        "capex_pct_of_revenue_9m_2026": pct(capex, v(e, "revenue_9m_2026")),
        "ocf_q3_2026_usd_m": ocf - v(e, "operating_cash_flow_h1_2026"),
        "load_factor_change_pp": round(v(e, "load_factor_q3_2026") - v(e, "load_factor_q3_2025"), 1),
    }
g["derived_table"] = {
    "note": "Per-entity derived values, all recomputed by compute.py. net_debt = debt_sep30_2026 - liquidity_sep30_2026; "
            "free cash flow = nine-month operating cash flow - nine-month capex (primary definitions); ocf_q3 = nine months - six months "
            "(six-month value from the Q2 2026 10-Q via XBRL); lease-adjusted debt adds balance-sheet operating lease liabilities; "
            "net debt / annualised operating income uses Q3 GAAP operating income x 4 (a seasonally strong quarter; null where operating income is negative).",
    "values": T,
}

S = lambda a: sum(v(e, a) for e in ENT)  # noqa: E731
agg_r26, agg_r25 = S("revenue_q3_2026"), S("revenue_q3_2025")
agg_o26, agg_o25 = S("operating_income_q3_2026"), S("operating_income_q3_2025")
ref26 = v("dal", "third_party_refinery_sales_q3_2026")
ref25 = [c for c in g["aux_cells"] if c["attribute"] == "third_party_refinery_sales_q3_2026"][0]["prior_value"]

D = []


def d(key, statement, formula, inputs, value, unit, tol, imp, tol_type="absolute"):
    D.append({"key": key, "statement": statement, "formula": formula, "inputs": inputs, "value": value, "unit": unit,
              "tolerance": tol, "tolerance_type": tol_type, "importance": imp})


for e in ENT:
    t = T[e]
    d("operating_margin_q3_2026_" + e,
      "%s's GAAP operating margin for the September 2026 quarter was %.1f%% (%.1f%% a year earlier)." % (NAME[e], t["operating_margin_q3_2026_pct"], t["operating_margin_q3_2025_pct"]),
      "operating_income_q3_2026 / revenue_q3_2026 * 100", [e + ".operating_income_q3_2026", e + ".revenue_q3_2026"],
      t["operating_margin_q3_2026_pct"], "percent", 0.15, "critical")
for e in ENT:
    t = T[e]
    d("revenue_yoy_" + e, "%s's total operating revenue grew %.1f%% year over year." % (NAME[e], t["revenue_yoy_pct"]),
      "(revenue_q3_2026 / revenue_q3_2025 - 1) * 100", [e + ".revenue_q3_2026", e + ".revenue_q3_2025"],
      t["revenue_yoy_pct"], "percent", 0.3, "important")
d("aggregate_revenue_yoy", "Combined revenue of the seven carriers rose %.1f%% to $%.1fB." % (100 * (agg_r26 / agg_r25 - 1), agg_r26 / 1000.0),
  "(sum revenue_q3_2026 / sum revenue_q3_2025 - 1) * 100", ["*.revenue_q3_2026", "*.revenue_q3_2025"], round(100 * (agg_r26 / agg_r25 - 1), 2), "percent", 0.3, "important")
d("aggregate_operating_income_change", "Combined GAAP operating income was essentially flat: $%s million versus $%s million a year earlier, despite the revenue growth." % (format(agg_o26, ","), format(agg_o25, ",")),
  "sum operating_income_q3_2026 - sum operating_income_q3_2025", ["*.operating_income_q3_2026", "*.operating_income_q3_2025"], agg_o26 - agg_o25, "USD millions", 30, "important")
d("operating_margin_change_luv", "Southwest's operating margin improved by about %.1f percentage points, the biggest improvement of the seven." % T["luv"]["operating_margin_change_pp"],
  "margin 2026 - margin 2025", ["luv.operating_income_q3_2026", "luv.revenue_q3_2026", "luv.operating_income_q3_2025", "luv.revenue_q3_2025"], T["luv"]["operating_margin_change_pp"], "percentage points", 0.2, "critical")
d("operating_margin_change_dal", "Delta's GAAP operating margin fell by about %.1f percentage points, the biggest decline of the seven." % -T["dal"]["operating_margin_change_pp"],
  "margin 2026 - margin 2025", ["dal.operating_income_q3_2026", "dal.revenue_q3_2026", "dal.operating_income_q3_2025", "dal.revenue_q3_2025"], T["dal"]["operating_margin_change_pp"], "percentage points", 0.2, "important")
d("net_debt_aal", "American carries the largest net debt, about $%.1fB (debt and finance leases less unrestricted cash and short-term investments)." % (T["aal"]["net_debt_usd_m"] / 1000.0),
  "debt_sep30_2026 - liquidity_sep30_2026", ["aal.debt_sep30_2026", "aal.liquidity_sep30_2026"], T["aal"]["net_debt_usd_m"], "USD millions", 0.02, "critical", "relative")
d("net_debt_luv", "Southwest has the lowest net debt of the carriers with meaningful debt, about $%.1fB." % (T["luv"]["net_debt_usd_m"] / 1000.0),
  "debt_sep30_2026 - liquidity_sep30_2026", ["luv.debt_sep30_2026", "luv.liquidity_sep30_2026"], T["luv"]["net_debt_usd_m"], "USD millions", 0.02, "important", "relative")
d("lease_adjusted_debt_ulcc", "Frontier's debt is only $482M but adding operating lease liabilities gives about $%.2fB of obligations." % (T["ulcc"]["lease_adjusted_debt_usd_m"] / 1000.0),
  "debt_sep30_2026 + operating_lease_liabilities_sep30_2026", ["ulcc.debt_sep30_2026", "ulcc.operating_lease_liabilities_sep30_2026"], T["ulcc"]["lease_adjusted_debt_usd_m"], "USD millions", 0.02, "important", "relative")
d("ocf_q3_2026_aal", "American's operating cash flow for the third quarter alone was an outflow of about $%dM, although the nine-month figure is an inflow of $4,541M." % -T["aal"]["ocf_q3_2026_usd_m"],
  "operating_cash_flow_9m_2026 - operating_cash_flow_h1_2026", ["aal.operating_cash_flow_9m_2026", "aal.operating_cash_flow_h1_2026"], T["aal"]["ocf_q3_2026_usd_m"], "USD millions", 10, "important")
d("fcf_9m_2026_jblu", "JetBlue burned about $%dM of free cash flow in the nine months (operating cash flow less capital expenditures); about $897M if pre-delivery deposits are included." % -T["jblu"]["free_cash_flow_9m_2026_usd_m"],
  "operating_cash_flow_9m_2026 - capex_9m_2026", ["jblu.operating_cash_flow_9m_2026", "jblu.capex_9m_2026"], T["jblu"]["free_cash_flow_9m_2026_usd_m"], "USD millions", 60, "important")
d("delta_revenue_growth_ex_refinery", "Excluding third-party refinery sales, Delta's revenue grew %.1f%%, not %.1f%%; refinery sales were %.1f%% of GAAP revenue." % (
    100 * ((v("dal", "revenue_q3_2026") - ref26) / (v("dal", "revenue_q3_2025") - ref25) - 1), T["dal"]["revenue_yoy_pct"], pct(ref26, v("dal", "revenue_q3_2026"))),
  "((revenue_q3_2026 - refinery_2026) / (revenue_q3_2025 - refinery_2025) - 1) * 100", ["dal.revenue_q3_2026", "dal.revenue_q3_2025", "dal.third_party_refinery_sales_q3_2026"],
  round(100 * ((v("dal", "revenue_q3_2026") - ref26) / (v("dal", "revenue_q3_2025") - ref25) - 1), 2), "percent", 0.3, "important")
d("net_margin_q3_2026_alk", "Alaska's net margin was %.1f%% (a net loss) despite a positive operating margin of %.1f%%." % (T["alk"]["net_margin_q3_2026_pct"], T["alk"]["operating_margin_q3_2026_pct"]),
  "net_income_q3_2026 / revenue_q3_2026 * 100", ["alk.net_income_q3_2026", "alk.revenue_q3_2026"], T["alk"]["net_margin_q3_2026_pct"], "percent", 0.15, "important")
g["derived"] = D


# ---- rankings -----------------------------------------------------------------------------
def rank(key, statement, fn, imp, reverse=True):
    order = sorted(ENT, key=fn, reverse=reverse)
    g["rankings"].append({"key": key, "statement": statement, "order": order, "values": {e: fn(e) for e in order}, "importance": imp})


g["rankings"] = []
rank("revenue_q3_2026", "Largest to smallest by GAAP total operating revenue (Delta leads only because of refinery sales; on adjusted revenue United is larger).", lambda e: v(e, "revenue_q3_2026"), "important")
rank("revenue_growth", "Fastest to slowest year-over-year revenue growth.", lambda e: T[e]["revenue_yoy_pct"], "important")
rank("operating_margin_q3_2026", "Highest to lowest GAAP operating margin.", lambda e: T[e]["operating_margin_q3_2026_pct"], "critical")
rank("operating_margin_change", "Most improved to most deteriorated operating margin versus the September 2025 quarter (only Southwest and Frontier improved).", lambda e: T[e]["operating_margin_change_pp"], "critical")
rank("net_margin_q3_2026", "Highest to lowest GAAP net margin (three profitable, four loss-making).", lambda e: T[e]["net_margin_q3_2026_pct"], "important")
rank("liquidity", "Most to least unrestricted cash plus short-term investments.", lambda e: v(e, "liquidity_sep30_2026"), "important")
rank("net_debt_low_to_high", "Lowest to highest net debt (Frontier is net cash on this basis only because its leases are off this measure).", lambda e: T[e]["net_debt_usd_m"], "important", reverse=False)
rank("lease_adjusted_net_debt_low_to_high", "Lowest to highest net debt including operating lease liabilities.", lambda e: T[e]["lease_adjusted_net_debt_usd_m"], "minor", reverse=False)
rank("free_cash_flow_9m_2026", "Highest to lowest nine-month free cash flow (operating cash flow less capex).", lambda e: T[e]["free_cash_flow_9m_2026_usd_m"], "important")
rank("capex_intensity_9m_2026", "Highest to lowest capex as a share of nine-month revenue.", lambda e: T[e]["capex_pct_of_revenue_9m_2026"], "minor")
rank("load_factor_q3_2026", "Highest to lowest passenger load factor (Delta's is a rounded 86%).", lambda e: v(e, "load_factor_q3_2026"), "important")

R = {r["key"]: r["order"] for r in g["rankings"]}
improved = [NAME[e] for e in ENT if T[e]["operating_margin_change_pp"] > 0]
profit = [NAME[e] for e in ENT if v(e, "net_income_q3_2026") > 0]
top2, bot2 = R["operating_margin_q3_2026"][:2], R["operating_margin_q3_2026"][-2:]
assert set(top2) == {"ual", "dal"} and set(bot2) == {"jblu", "ulcc"}, (top2, bot2)
assert improved == ["Southwest", "Frontier"] and profit == ["Delta", "United", "Southwest"]
g["conclusions"] = [
    {"key": "strongest_two", "importance": "critical",
     "statement": "United and Delta are the strongest: the only two with operating margins above 7%% (United %.1f%%, Delta %.1f%% GAAP), the largest profits, and positive nine-month free cash flow of about $%.1fB each." % (
         T["ual"]["operating_margin_q3_2026_pct"], T["dal"]["operating_margin_q3_2026_pct"], T["ual"]["free_cash_flow_9m_2026_usd_m"] / 1000.0),
     "depends_on": ["operating_margin_q3_2026_ual", "operating_margin_q3_2026_dal"]},
    {"key": "most_stretched", "importance": "critical",
     "statement": "JetBlue and Frontier are the most stretched operationally (operating margins of %.1f%% and %.1f%%, net losses, shrinking equity; JetBlue also has negative operating cash flow), while American is the most stretched on absolute leverage (net debt about $%.1fB, a stockholders' deficit, a %.1f%% operating margin and a net loss). A report naming any two of these three with this reasoning is acceptable; naming Delta, United or Southwest is not." % (
         T["jblu"]["operating_margin_q3_2026_pct"], T["ulcc"]["operating_margin_q3_2026_pct"], T["aal"]["net_debt_usd_m"] / 1000.0, T["aal"]["operating_margin_q3_2026_pct"]),
     "depends_on": ["operating_margin_q3_2026_jblu", "operating_margin_q3_2026_ulcc", "net_debt_aal", "fcf_9m_2026_jblu"]},
    {"key": "who_improved", "importance": "critical",
     "statement": "Only Southwest and Frontier improved their operating margin year over year, and only Southwest and United increased operating income in dollars; Delta, American, Alaska and JetBlue deteriorated on both, and Delta, United and Southwest were the only ones with positive net income.",
     "depends_on": ["operating_margin_change_luv", "operating_margin_change_dal"]},
    {"key": "revenue_up_profit_flat", "importance": "important",
     "statement": "Revenue rose at every carrier (%.0f%% in aggregate) but combined operating income was flat and the combined margin fell (from %.1f%% to %.1f%%), because fuel cost per gallon rose roughly 55-70%%." % (100 * (agg_r26 / agg_r25 - 1), pct(agg_o25, agg_r25), pct(agg_o26, agg_r26)),
     "depends_on": ["aggregate_revenue_yoy", "aggregate_operating_income_change"]},
    {"key": "definitions_matter", "importance": "important",
     "statement": "Like-for-like comparison needs GAAP figures on common definitions: Delta's revenue and margin are distorted by refinery sales, United's and Southwest's operating income by asset-sale gains, Frontier's debt by operating leases, and press-release liquidity by undrawn credit lines.",
     "depends_on": ["delta_revenue_growth_ex_refinery", "lease_adjusted_debt_ulcc"]},
    {"key": "southwest_balance_sheet", "importance": "important",
     "statement": "Southwest has the strongest balance sheet among the larger carriers (net debt about $%.1fB) but its nine-month free cash flow is roughly zero after $2.5B of capex and it has $2.2B of debt due within a year." % (T["luv"]["net_debt_usd_m"] / 1000.0),
     "depends_on": ["net_debt_luv"]},
]

json.dump(g, open(PATH, "w"), indent=1)
print("cells %d (verified %d) | aux %d | derived %d (+%d table values) | rankings %d | traps %d" % (
    len(g["cells"]), sum(1 for c in g["cells"] if c["verified"]), len(g["aux_cells"]), len(D),
    sum(len(x) for x in T.values()), len(g["rankings"]), len(g["traps"])))
for e in ENT:
    print(e, T[e])
for r in g["rankings"]:
    print(r["key"], r["order"])
print("agg", agg_r26, agg_r25, agg_o26, agg_o25)
for x in D[14:]:
    print(x["key"], x["value"], "|", x["statement"])
