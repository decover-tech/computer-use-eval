"""Assembles gold.json (cells, traps, text) for fin-peers-01. Stdlib only.

Run order:  python3 build_sources.py ; python3 build_gold.py ; python3 compute.py
Every balance-sheet / income / cash-flow number entered here is checked against the raw
XBRL extract in sources/<ticker>-xbrl-companyfacts.txt; the script aborts on a mismatch.
compute.py then fills every derived value, table and ranking.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SEC = "https://www.sec.gov/Archives/edgar/data/"
Q = "2026-07-01..2026-09-30"
QP = "2025-07-01..2025-09-30"
YTD = "2026-01-01..2026-09-30"
INST = "..2026-09-30"

E = {
    "dal": dict(name="Delta Air Lines, Inc. (DAL)", acc="0000027904-26-000038", filed="2026-10-09",
                q=SEC + "27904/000002790426000038/dal-20260930.htm",
                k=SEC + "27904/000002790426000035/deltaairlinesannouncessept.htm"),
    "ual": dict(name="United Airlines Holdings, Inc. (UAL)", acc="0000100517-26-000186", filed="2026-10-21",
                q=SEC + "100517/000010051726000186/ual-20260930.htm",
                k=SEC + "100517/000010051726000184/ual_erx09302026xex991.htm"),
    "aal": dict(name="American Airlines Group Inc. (AAL)", acc="0000006201-26-000065", filed="2026-10-22",
                q=SEC + "6201/000000620126000065/aal-20260930.htm",
                k=SEC + "6201/000000620126000064/a8kerexhibit991q3-26.htm"),
    "luv": dict(name="Southwest Airlines Co. (LUV)", acc="0000092380-26-000107", filed="2026-10-22",
                q=SEC + "92380/000009238026000107/luv-20260930.htm",
                k=SEC + "92380/000009238026000104/er-9302026xerdoc.htm"),
    "alk": dict(name="Alaska Air Group, Inc. (ALK)", acc="0000766421-26-000049", filed="2026-11-06",
                q=SEC + "766421/000076642126000049/alk-20260930.htm",
                k=SEC + "766421/000076642126000046/ex99110202026earningsrelea.htm"),
    "jblu": dict(name="JetBlue Airways Corporation (JBLU)", acc="0001158463-26-000097", filed="2026-10-26",
                 q=SEC + "1158463/000115846326000097/jblu-20260930.htm", k=None),
    "ulcc": dict(name="Frontier Group Holdings, Inc. (ULCC)", acc="0001670076-26-000103", filed="2026-10-28",
                 q=SEC + "1670076/000167007626000103/fron-20260930.htm", k=None),
}
ORDER = ["dal", "ual", "aal", "luv", "alk", "jblu", "ulcc"]

_x = {}


def xbrl(ent, period, val_musd, hint=None):
    """Return the raw XBRL line for this entity/period/value from the Q3 2026 10-Q, or None."""
    if ent not in _x:
        _x[ent] = open(os.path.join(HERE, "sources", ent + "-xbrl-companyfacts.txt")).read().splitlines()
    want = " | %s | %d USD | %s " % (period, round(val_musd * 1e6), E[ent]["acc"])
    for line in _x[ent]:
        if want in line and (hint is None or hint in line):
            return line.split(" | 10-Q")[0]
    return None


def src(ent, kind):
    return "sources/%s-%s-q3-2026.txt" % (ent, "10q" if kind == "q" else "8k-earnings-release")


def tol(v):
    return ({"tolerance": 0.01, "tolerance_type": "relative"} if abs(v) >= 500
            else {"tolerance": 3.0, "tolerance_type": "absolute"})


cells, aux = [], []


def cell(ent, attr, parts, period, row, xb_period, unit="USD millions", accepted=None, note="",
         require_xbrl=True, kind="q", target=None, hints=None):
    """parts: list of component values (summed). row: the filing row(s) shown as evidence."""
    value = sum(parts)
    ev = ["Filing row(s): " + row]
    ok = True
    for i, p in enumerate(parts):
        line = xbrl(ent, xb_period, p, (hints or [None] * len(parts))[i]) if xb_period else None
        if line:
            ev.append("XBRL: " + line)
        else:
            ok = False
    if require_xbrl and not ok:
        raise SystemExit("XBRL mismatch for %s.%s %s" % (ent, attr, parts))
    c = {"entity": ent, "attribute": attr, "value": value, "unit": unit, "period": period}
    c.update(tol(value))
    c.update({"accepted": accepted or [], "source_url": E[ent][kind], "evidence": " || ".join(ev),
              "source_file": src(ent, kind), "verified": True, "note": note})
    if len(parts) > 1:
        c["components"] = parts
    (cells if target is None else target).append(c)


P_Q = "three months ended 2026-09-30"
P_QP = "three months ended 2025-09-30 (comparative column of the Q3 2026 10-Q)"
P_9M = "nine months ended 2026-09-30 (year to date)"
P_BS = "balance at 2026-09-30"
ADJ = "non-GAAP; acceptable only if the report labels it as adjusted / excluding special items"

# ---- income statement -------------------------------------------------------------------
INC = {  # rev26, rev25, op26, op25, ni26, labels
    "dal": (20186, 16673, 1454, 1684, 756, "Total operating revenue", "Operating income", "Net income"),
    "ual": (17875, 15225, 1446, 1395, 1029, "Total operating revenue", "Operating income", "Net income"),
    "aal": (16335, 13691, 115, 151, -269, "Total operating revenues", "Operating income", "Net income (loss)"),
    "luv": (8422, 6949, 379, 35, 270, "Total operating revenues", "Operating income", "Net income"),
    "alk": (4308, 3766, 82, 148, -147, "Total Operating Revenue", "Operating Income (Loss)", "Net Income (Loss)"),
    "jblu": (2812, 2322, -144, -100, -257, "Total operating revenues", "Operating loss", "Net loss"),
    "ulcc": (1355, 886, -108, -77, -104, "Total operating revenues", "Operating income (loss)", "Net income (loss)"),
}
NI25 = {"dal": 1417, "ual": 949, "aal": -114, "luv": 54, "alk": 73, "jblu": -143, "ulcc": -77}
ADJ_OP = {"dal": 1662, "ual": 1231, "aal": 132, "luv": 452, "jblu": -111}
ADJ_NI = {"ual": 833, "aal": -182, "luv": 328, "alk": -35, "jblu": -226, "ulcc": 40}
ADJ_REV = {"dal": 17585}


def f(v):
    return "(%s)" % format(-v, ",") if v < 0 else format(v, ",")


for e in ORDER:
    r26, r25, o26, o25, n26, lr, lo, ln = INC[e]
    cell(e, "revenue_q3_2026", [r26], P_Q, "%s | %s | %s (3M 2026 | 3M 2025)" % (lr, f(r26), f(r25)), Q,
         accepted=[{"value": ADJ_REV[e], "label": "adjusted operating revenue excluding third-party refinery sales; " + ADJ}] if e in ADJ_REV else [],
         note="GAAP total operating revenue." + (" Delta's GAAP revenue includes $2,601M of third-party refinery sales." if e == "dal" else ""))
    cell(e, "revenue_q3_2025", [r25], P_QP, "%s | %s | %s (3M 2026 | 3M 2025)" % (lr, f(r26), f(r25)), QP,
         accepted=[{"value": 15197, "label": "adjusted operating revenue excluding refinery; " + ADJ}] if e == "dal" else [],
         note="Prior-year quarter as shown in the 2026 filing's comparative column.")
    cell(e, "operating_income_q3_2026", [o26], P_Q, "%s | %s | %s (3M 2026 | 3M 2025)" % (lo, f(o26), f(o25)), Q,
         accepted=[{"value": ADJ_OP[e], "label": ADJ}] if e in ADJ_OP else [], note="GAAP operating income (loss).")
    cell(e, "operating_income_q3_2025", [o25], P_QP, "%s | %s | %s (3M 2026 | 3M 2025)" % (lo, f(o26), f(o25)), QP,
         note="GAAP, comparative column of the 2026 filing.")
    cell(e, "net_income_q3_2026", [n26], P_Q, "%s | %s | %s (3M 2026 | 3M 2025)" % (ln, f(n26), f(NI25[e])), Q,
         accepted=[{"value": ADJ_NI[e], "label": ADJ}] if e in ADJ_NI else [], note="GAAP net income (loss).")

# ---- liquidity ---------------------------------------------------------------------------
cell("dal", "liquidity_sep30_2026", [3787], P_BS, "Cash and cash equivalents | 3,787 | 4,310 (Sep 30 2026 | Dec 31 2025); no short-term investments line in current assets", INST,
     note="Cash only. Excludes restricted cash (77 + 18) and the ~$3.1B undrawn revolver; the release's 'liquidity' of $6.9B includes the revolver.")
cell("ual", "liquidity_sep30_2026", [6648, 8005], P_BS, "Cash and cash equivalents | 6,648 | 5,942 ; Short-term investments | 8,005 | 6,298", INST,
     note="Excludes restricted cash 146 and undrawn facilities; the release's 'ending available liquidity' is $17.7B.")
cell("aal", "liquidity_sep30_2026", [1124, 7163], P_BS, "Cash | 1,124 | 954 ; Short-term investments | 7,163 | 4,882", INST,
     note="Excludes 'Restricted cash and short-term investments' 555 and undrawn facilities; the release's 'total available liquidity' is $11.8B.")
cell("luv", "liquidity_sep30_2026", [3624], P_BS, "Cash and cash equivalents | 3,624 | 3,231 ; no short-term investments at Sep 30 2026", INST,
     note="Cash only; the release's liquidity of about $5.6B adds the $2.0B revolver.")
cell("alk", "liquidity_sep30_2026", [835, 1396], P_BS, "Cash and cash equivalents | 835 | 627 ; Marketable securities | 1,396 | 1,496", INST,
     hints=["CashAndCashEquivalentsAtCarryingValue", "Current"],
     note="Excludes restricted cash 34 (current) and 45 (noncurrent); the release's 'available liquidity' is $3.3B.")
cell("jblu", "liquidity_sep30_2026", [1258, 251], P_BS, "Cash and cash equivalents | 1,258 | 1,946 ; Investment securities | 251 | 213 (current assets)", INST,
     hints=["CashAndCashEquivalentsAtCarryingValue", "MarketableSecuritiesCurrent"],
     accepted=[{"value": 1626, "label": "also counting long-term investment securities of 117 (company: '$1.6 billion in unrestricted cash, cash equivalents, and investment securities')"}],
     note="Excludes restricted cash 264, long-term investment securities 117 and the $600M undrawn line; company-stated liquidity is $2.2B.")
cell("ulcc", "liquidity_sep30_2026", [958], P_BS, "MD&A: total available liquidity of $1,178 million, consisting of $958 million of unrestricted cash and cash equivalents plus revolver availability; balance sheet: Cash and cash equivalents | 976 | 671 (includes $18 million restricted cash)", None,
     require_xbrl=False, accepted=[{"value": 976, "label": "balance-sheet cash and cash equivalents, which includes $18M restricted cash"}],
     note="Frontier presents restricted cash inside cash and cash equivalents; unrestricted is 958. XBRL confirms the 976 balance and RestrictedCash 18, not the 958 itself (text only).")

# ---- debt --------------------------------------------------------------------------------
cell("dal", "debt_sep30_2026", [3324, 9527], P_BS, "Current maturities of debt and finance leases | 3,324 | 1,605 ; Debt and finance leases (noncurrent) | 9,527 | 12,507", INST,
     accepted=[{"value": 12105, "label": "debt excluding finance leases (Note 5 total debt)"}], note="Debt + finance leases; excludes operating leases (912 + 5,072).")
cell("ual", "debt_sep30_2026", [1848, 24550], P_BS, "Current maturities of long-term debt, finance leases, and other financial liabilities | 1,848 | 4,426 ; Long-term debt, finance leases, and other financial liabilities | 24,550 | 20,562", INST,
     note="United's line also contains 'other financial liabilities' (sale-leaseback financings) that cannot be split out on the face of the balance sheet. The release states the same 26,398.")
cell("aal", "debt_sep30_2026", [3692, 25943], P_BS, "Current maturities of long-term debt and finance leases | 3,692 | 3,753 ; Long-term debt and finance leases, net of current maturities | 25,943 | 25,254", INST,
     accepted=[{"value": 28975, "label": "debt excluding finance leases, net of unamortized costs (3,580 + 25,395)"},
               {"value": 29321, "label": "long-term debt principal before unamortized discount/issuance costs, excluding finance leases"},
               {"value": 36366, "label": "company 'total debt' INCLUDING operating lease liabilities and pension obligations; only if labelled that way"}],
     note="Debt + finance leases 29,635 (the release shows the same component).")
cell("luv", "debt_sep30_2026", [2153, 3734], P_BS, "Current maturities of long-term debt | 2,153 | 324 ; Long-term debt less current maturities | 3,734 | 4,577", INST,
     note="Release: 'Total debt, including finance leases' 5,887.")
cell("alk", "debt_sep30_2026", [890, 5269], P_BS, "Current portion of long-term debt and finance leases | 890 | 721 ; Long-term debt and finance leases, net of current portion | 5,269 | 4,834", INST,
     accepted=[{"value": 5976, "label": "debt excluding finance leases (Note 4 total debt, net of issuance costs)"}], note="Debt + finance leases.")
cell("jblu", "debt_sep30_2026", [482, 7911], P_BS, "Current maturities of long-term debt and finance lease obligations | 482 | 769 ; Long-term debt and finance lease obligations | 7,911 | 7,729", INST,
     accepted=[{"value": 8450, "label": "gross debt and finance lease obligations before $57M issuance costs"}], note="Carrying value, debt + finance leases.")
cell("ulcc", "debt_sep30_2026", [160, 322], P_BS, "Current maturities of long-term debt, net | 160 | 301 ; Long-term debt, net | 322 | 313", INST,
     accepted=[{"value": 486, "label": "gross debt before $4M acquisition costs/discounts"}],
     note="Frontier has no finance leases; almost all of its fleet financing is operating leases (724 + 3,844 = 4,568), which this definition excludes.")

# ---- cash flow (year to date) --------------------------------------------------------------
OCF = {"dal": (5740, 6082, "Net Cash Provided by Operating Activities"), "ual": (6874, 7145, "Net cash provided by operating activities"),
       "aal": (4541, 3373, "Net cash provided by operating activities"), "luv": (2460, 1547, "Net cash provided by operating activities"),
       "alk": (755, 1064, "Net cash provided by operating activities"), "jblu": (-273, -143, "Net cash used in operating activities"),
       "ulcc": (150, -434, "Cash provided by (used in) operating activities")}
for e in ORDER:
    v, p, lab = OCF[e]
    cell(e, "operating_cash_flow_9m_2026", [v], P_9M, "%s | %s | %s (9M 2026 | 9M 2025)" % (lab, f(v), f(p)), YTD,
         hints=["NetCashProvidedByUsedInOperatingActivities"],
         note="Year-to-date figure. The 10-Q cash-flow statement has no third-quarter column"
              + (" except at Southwest, which also shows the quarter (513)." if e == "luv" else "; the quarter alone needs the six-month figure subtracted (see derived_table ocf_q3_2026)."))
cell("dal", "capex_9m_2026", [3444, 627], P_9M, "Flight equipment, including advance payments | (3,444) | (2,912) ; Ground property and equipment, including technology | (627) | (680)", YTD,
     note="Two property-and-equipment lines summed. Excludes 'Acquisition of strategic investments' 150.")
cell("ual", "capex_9m_2026", [5154], P_9M, "Capital expenditures, net of flight equipment purchase deposit returns | (5,154) | (3,984)", YTD,
     note="United's line is net of flight-equipment deposit returns. Its non-GAAP 'adjusted capital expenditures' is a different number.")
cell("aal", "capex_9m_2026", [2728], P_9M, "Capital expenditures and aircraft purchase deposits | (2,728) | (2,149)", YTD, note="Includes aircraft purchase deposits.")
cell("luv", "capex_9m_2026", [2454], P_9M, "Capital expenditures | (1,006) | (735) | (2,454) | (1,922) (3M 2026 | 3M 2025 | 9M 2026 | 9M 2025)", YTD,
     note="Gross; Southwest also received 735 from property sales and 212 from sale-leasebacks in the nine months. Prior-year comparatives were reclassified (see trap).")
cell("alk", "capex_9m_2026", [790, 175], P_9M, "Aircraft, aircraft purchase deposits, and other flight equipment | (790) | (744) ; Other property and equipment | (175) | (219)", YTD,
     note="Two lines summed; the release states 965 for the nine months.")
cell("jblu", "capex_9m_2026", [575], P_9M, "Capital expenditures | (575) | (742) ; Pre-delivery deposits for flight equipment | (49) | (35)", YTD,
     accepted=[{"value": 624, "label": "capital expenditures plus pre-delivery deposits (575 + 49), comparable with peers whose capex line embeds aircraft deposits"}],
     note="JetBlue shows pre-delivery deposits on a separate line; primary value is the capex line as labelled.")
cell("ulcc", "capex_9m_2026", [35], P_9M, "Capital expenditures | (35) | (53) ; Pre-delivery deposits for flight equipment, net of refunds | 156 | (105)", YTD,
     note="Frontier leases its aircraft, so capex is tiny; pre-delivery deposits were a net INFLOW of 156 and sale-leaseback proceeds (172) sit in financing activities.")

# ---- load factor ---------------------------------------------------------------------------
LF = {"dal": (86.0, 86.0, "k", "Passenger load factor | 86% | 86% (3Q26 | 3Q25); RPMs 68,133 | 67,621; ASMs 79,288 | 79,054"),
      "ual": (83.9, 84.4, "k", "Passenger load factor, consolidated (%) | 83.9 | 84.4 (3Q26 | 3Q25)"),
      "aal": (83.4, 86.0, "k", "Passenger load factor (%) | 83.4 | 86.0 (3Q26 | 3Q25)"),
      "luv": (79.8, 79.8, "k", "Load factor | 79.8% | 79.8% (3Q26 | 3Q25)"),
      "alk": (82.8, 84.8, "q", "Load factor | 82.8% | 84.8% | (2.0) pts"),
      "jblu": (83.6, 85.1, "q", "Load factor | 83.6% | 85.1%"),
      "ulcc": (78.8, 80.7, "q", "Load factor | 78.8% | 80.7% | (1.9) pts")}
for e in ORDER:
    v, p, kind, row = LF[e]
    c = {"entity": e, "attribute": "load_factor_q3_2026", "value": v, "unit": "percent", "period": P_Q,
         "tolerance": 0.15, "tolerance_type": "absolute",
         "accepted": [{"value": 85.9, "label": "computed RPM/ASM = 68,133/79,288; Delta itself prints a whole-number 86%"}] if e == "dal" else [],
         "source_url": E[e][kind], "evidence": "Filing row: " + row, "source_file": src(e, kind), "verified": True,
         "note": ("Consolidated passenger load factor. Read from the company's Item 2.02 8-K earnings release (Exhibit 99.1), "
                  "because the fetch tool's copy of the 10-Q stopped before the MD&A statistics table; not re-checked against the 10-Q page itself."
                  if kind == "k" else "Read from the operating statistics table in the 10-Q MD&A.")}
    if e == "dal":
        c["tolerance"] = 0.6
        c["note"] += " Delta reports load factor rounded to a whole percent."
    cells.append(c)
    aux.append({"entity": e, "attribute": "load_factor_q3_2025", "value": p, "unit": "percent", "period": "three months ended 2025-09-30",
                "source_url": E[e][kind], "evidence": "Filing row: " + row, "source_file": src(e, kind), "verified": True})

# ---- auxiliary inputs (not part of the graded grid; feed derived figures) --------------------
R9 = {"dal": 55797, "ual": 50156, "aal": 46982, "luv": 24104, "alk": 11673, "jblu": 7749, "ulcc": 3626}
H1 = {"dal": (4027, "0000027904-26-000031"), "ual": (6409, "0000100517-26-000139"), "aal": (4694, "0000006201-26-000052"),
      "luv": (1947, "0000092380-26-000077"), "alk": (606, "0000766421-26-000041"), "jblu": (-35, "0001158463-26-000075"),
      "ulcc": (191, "0001670076-26-000087")}
OL = {"dal": (912, 5072), "ual": (934, 6962), "aal": (1032, 5607), "luv": (278, 706), "alk": (222, 1138), "jblu": (101, 852), "ulcc": (724, 3844)}
FUEL = {"dal": (3.80, 2.26, "k"), "ual": (3.90, 2.43, "k"), "aal": (3.85, 2.37, "k"), "luv": (3.92, 2.40, "k"),
        "alk": (3.94, 2.51, "q"), "ulcc": (3.96, 2.54, "q")}
for e in ORDER:
    cell(e, "revenue_9m_2026", [R9[e]], P_9M, "Total operating revenue(s), nine months 2026: %s" % f(R9[e]), YTD, target=aux,
         hints=["RevenueFromContractWithCustomerExcludingAssessedTax"])
    cell(e, "net_income_q3_2025", [NI25[e]], P_QP, "Net income (loss), 3M 2025: %s" % f(NI25[e]), QP, target=aux, hints=["us-gaap:NetIncomeLoss |"])
    cell(e, "operating_lease_liabilities_sep30_2026", list(OL[e]), P_BS, "Operating lease liabilities current %s ; noncurrent %s" % (f(OL[e][0]), f(OL[e][1])), INST,
         target=aux, hints=["OperatingLeaseLiabilityCurrent", "OperatingLeaseLiabilityNoncurrent"])
    v, acc = H1[e]
    lines = [l for l in open(os.path.join(HERE, "sources", e + "-xbrl-companyfacts.txt")).read().splitlines()
             if "NetCashProvidedByUsedInOperatingActivities | 2026-01-01..2026-06-30 | %d USD | %s" % (v * 10**6, acc) in l]
    if not lines:
        raise SystemExit("H1 OCF mismatch " + e)
    aux.append({"entity": e, "attribute": "operating_cash_flow_h1_2026", "value": v, "unit": "USD millions",
                "period": "six months ended 2026-06-30", "source_url": "https://data.sec.gov/api/xbrl/companyfacts/",
                "evidence": "XBRL (Q2 2026 10-Q): " + lines[0], "source_file": "sources/%s-xbrl-companyfacts.txt" % e, "verified": True})
    if e in FUEL:
        a, b, kind = FUEL[e]
        aux.append({"entity": e, "attribute": "fuel_price_per_gallon", "value": a, "prior_value": b, "unit": "USD per gallon",
                    "period": "three months ended 2026-09-30 vs 2025-09-30", "source_url": E[e][kind], "source_file": src(e, kind),
                    "evidence": "Average fuel price/cost per gallon | %.2f | %.2f" % (a, b), "verified": True})
aux.append({"entity": "dal", "attribute": "third_party_refinery_sales_q3_2026", "value": 2601, "prior_value": 1476, "unit": "USD millions",
            "period": "three months ended 2026-09-30 vs 2025-09-30", "source_url": E["dal"]["k"], "source_file": src("dal", "k"),
            "evidence": "Third-party refinery sales | (2,601) | (1,476) ; Operating revenue, adjusted | 17,585 | 15,197", "verified": True})

# ---- text --------------------------------------------------------------------------------
PROMPT = ("I cover US passenger airlines for a credit fund and need to refresh our peer view before investment committee "
          "next week. Please work out how Delta, United, American, Southwest, Alaska Air, JetBlue and Frontier really did in "
          "the September 2026 quarter, going by what each company filed with the SEC rather than news summaries or the "
          "adjusted numbers in their press releases. I care about who is growing, who is actually making money at the "
          "operating line and the bottom line, how full the planes were, how much cash each has generated and spent on "
          "aircraft so far this year, and how the balance sheets compare on cash and debt. Tell me who got better and who "
          "got worse against the same quarter last year, and warn me wherever the companies define things differently "
          "enough that a straight comparison would mislead us. I need to decide which two names look strongest and which "
          "two look most stretched.")

ATTRS = [
    ("revenue_q3_2026", "Total operating revenue, Q3 2026", "GAAP total operating revenue(s) from the income statement of the Form 10-Q for the three months ended 30 September 2026. Not adjusted revenue (for Delta, GAAP includes third-party refinery sales).", "USD millions"),
    ("revenue_q3_2025", "Total operating revenue, Q3 2025 (comparative)", "The same line for the three months ended 30 September 2025, taken from the comparative column of the Q3 2026 10-Q.", "USD millions"),
    ("operating_income_q3_2026", "GAAP operating income, Q3 2026", "Operating income (loss) on the face of the income statement, three months ended 30 September 2026, including special items. Not 'adjusted' or 'excluding special items'.", "USD millions"),
    ("operating_income_q3_2025", "GAAP operating income, Q3 2025 (comparative)", "Same line, three months ended 30 September 2025, from the comparative column of the Q3 2026 10-Q.", "USD millions"),
    ("net_income_q3_2026", "GAAP net income, Q3 2026", "Net income (loss) for the three months ended 30 September 2026 as reported under GAAP.", "USD millions"),
    ("liquidity_sep30_2026", "Unrestricted cash and short-term investments, 30 Sep 2026", "Unrestricted cash and cash equivalents plus short-term investments / current marketable or investment securities on the balance sheet at 30 September 2026. Excludes restricted cash, non-current investments and undrawn credit facilities (so it is lower than the 'liquidity' quoted in press releases).", "USD millions"),
    ("debt_sep30_2026", "Debt and finance leases, 30 Sep 2026", "Balance-sheet carrying amount of debt and finance lease obligations, current plus non-current, at 30 September 2026 (net of unamortised discounts and issuance costs; for United including the 'other financial liabilities' in the same line). Operating lease liabilities and pension obligations are EXCLUDED.", "USD millions"),
    ("operating_cash_flow_9m_2026", "Net cash from operating activities, nine months 2026", "Net cash provided by (used in) operating activities for the nine months ended 30 September 2026, as shown in the 10-Q cash-flow statement (year to date, not the quarter).", "USD millions"),
    ("capex_9m_2026", "Capital expenditures, nine months 2026", "Cash paid for property and equipment (flight equipment, ground property, and aircraft purchase deposits where the company includes them in its capital-expenditure line) in investing activities for the nine months ended 30 September 2026, shown as a positive number, gross of sale proceeds. Separately presented pre-delivery-deposit lines (JetBlue, Frontier) are not added in the primary value.", "USD millions"),
    ("load_factor_q3_2026", "Passenger load factor, Q3 2026", "Consolidated (system) passenger load factor = revenue passenger miles / available seat miles for the three months ended 30 September 2026, as reported by the company.", "percent"),
]

TRAPS = [
    dict(key="delta_refinery_revenue", description="Delta's GAAP revenue includes sales of refined products to third parties by its Monroe refinery; its press release leads with 'adjusted' revenue and margin that strip these out.",
         wrong="Delta revenue $17.6B (+15.7%) and operating margin 9.4% presented as the reported/GAAP figures, or GAAP revenue set against peers without noting the refinery.",
         right="GAAP total operating revenue $20,186M (+21.1%), GAAP operating income $1,454M, GAAP margin 7.2%. Adjusted revenue $17,585M excludes $2,601M third-party refinery sales; adjusted operating income $1,662M, adjusted margin 9.4%.",
         evidence="Operating revenue | 20,186 | 16,673 ; Third-party refinery sales | (2,601) | (1,476) ; Operating revenue, adjusted | 17,585 | 15,197 ; Operating margin 7.2% GAAP vs 9.4% adjusted", source_url=E["dal"]["k"]),
    dict(key="ytd_cash_flow_not_quarter", description="10-Q cash-flow statements are year to date. Six of the seven show only nine-month columns; only Southwest also prints the quarter.",
         wrong="Quoting nine-month operating cash flow or capex as the third-quarter figure (e.g. 'American generated $4.5B of operating cash in Q3').",
         right="American's nine-month operating cash flow is $4,541M but the third quarter alone was an outflow of about $153M (4,541 less 4,694 for the first half). Third-quarter values: Delta 1,713, United 465, American (153), Southwest 513, Alaska 149, JetBlue (238), Frontier (41).",
         evidence="AAL: Net cash provided by operating activities | 4,541 | 3,373 (9M 2026 | 9M 2025); XBRL six months ended 2026-06-30 = 4,694 (accession 0000006201-26-000052). LUV statement has columns 3M | 3M | 9M | 9M: 513 | 287 | 2,460 | 1,547.", source_url=E["aal"]["q"]),
    dict(key="southwest_capex_reclassified", description="Southwest reclassified prior-period cash-flow amounts, so the 2025 capital expenditures in the 2026 10-Q differ from those originally filed.",
         wrong="Taking Southwest's 2025 capex from the Q3 2025 10-Q or old coverage: $1,814M for nine months / $678M for the quarter.",
         right="As presented in the Q3 2026 10-Q, nine-month 2025 capex is $1,922M and Q3 2025 is $735M; 2026 is $2,454M and $1,006M. Year-over-year capex growth is +27.7% on the recast base, not +35.3%.",
         evidence="'Certain prior period amounts have been reclassified in the unaudited Condensed Consolidated Statement of Cash Flows.' XBRL PaymentsToAcquireProductiveAssets 2025-01-01..2025-09-30: 1,814,000,000 (accession 0000092380-25-000140) vs 1,922,000,000 (accession 0000092380-26-000107).", source_url=E["luv"]["q"]),
    dict(key="alaska_tax_catch_up_net_loss", description="Alaska had positive operating and pre-tax income but a GAAP net loss, because a lower full-year outlook forced a catch-up in tax expense under the annual-effective-tax-rate method. The release offers three different 'earnings' figures.",
         wrong="Saying Alaska was profitable in Q3 (EPS $0.36), or reading the net loss as an operating loss.",
         right="GAAP: operating income $82M, pre-tax income $18M, income tax expense $165M (including $151M relating to Q1 and Q2), net loss $(147)M, diluted EPS $(1.32). Adjusted EPS $(0.31); $0.36 only 'excluding certain tax impacts'.",
         evidence="Income (Loss) Before Income Tax | 18 | 111 ; Net Income (Loss) | (147) | 73 ; Diluted EPS | (1.32) | 0.62 ; release: EPS, adjusted | ($0.31) ; EPS, adjusted excl. certain tax impacts | $0.36", source_url=E["alk"]["q"]),
    dict(key="debt_definitions_differ", description="'Total debt' is not the same thing across the seven. American's headline total debt adds operating leases and pensions; United's balance-sheet line includes other financial liabilities; Delta's and Alaska's debt notes exclude finance leases.",
         wrong="Comparing American's 'total debt' of $36.4B (or net debt $28.1B) with other carriers' balance-sheet debt, or using Delta's $12.1B / Alaska's $6.0B note figures as debt including finance leases.",
         right="On one basis (debt + finance leases, excluding operating leases): Delta 12,851, United 26,398, American 29,635, Southwest 5,887, Alaska 6,159, JetBlue 8,393, Frontier 482.",
         evidence="AAL release: total debt 36,366 = debt and finance leases 29,635 + operating lease liabilities 6,639 + pension obligations 92. DAL Note 5 total debt 12,105 vs balance sheet 3,324 + 9,527. ALK Note 4 total debt 5,976 vs balance sheet 890 + 5,269.", source_url=E["aal"]["k"]),
    dict(key="frontier_operating_leases", description="Frontier finances its fleet with operating leases, which are not debt on the balance sheet.",
         wrong="Calling Frontier the least-levered airline, or 'net cash', because debt is only $482M against $958M of cash.",
         right="Frontier has $4,568M of operating lease liabilities (724 current + 3,844 non-current), about 9.5 times its debt; lease-adjusted obligations are about $5,050M against stockholders' equity of only $37M.",
         evidence="Current maturities of operating leases | 724 ; Long-term operating leases | 3,844 ; Long-term debt, net | 322 ; Total stockholders' equity | 37 | 491", source_url=E["ulcc"]["q"]),
    dict(key="liquidity_includes_undrawn_revolvers", description="Press-release 'liquidity' includes undrawn credit lines; balance-sheet cash and short-term investments are much lower. Frontier's balance-sheet cash also contains restricted cash, and JetBlue's company figure includes long-term securities.",
         wrong="Using Delta $6.9B, United $17.7B, American $11.8B, Southwest $5.6B, Alaska $3.3B, JetBlue $2.2B, Frontier $1,178M as cash on hand.",
         right="Unrestricted cash plus short-term investments: Delta 3,787, United 14,653, American 8,287, Southwest 3,624, Alaska 2,231, JetBlue 1,509, Frontier 958.",
         evidence="DAL release: liquidity 6,900 incl. 3,100 undrawn revolver; UAL ending available liquidity 17.7 billion; AAL total available liquidity $11.8 billion; ULCC total available liquidity of $1,178 million, consisting of $958 million of unrestricted cash ... plus revolver; JBLU '$2.2 billion in liquidity'.", source_url=E["ulcc"]["q"]),
    dict(key="capex_presentation_differs", description="Capital expenditure lines are built differently: American, Delta, Alaska embed aircraft deposits; United's is net of deposit returns; JetBlue and Frontier show pre-delivery deposits on a separate line; United and Delta also publish non-GAAP 'adjusted'/'gross' capex.",
         wrong="Treating JetBlue's $575M as like-for-like with peers, or quoting United's quarterly 'adjusted capital expenditures' $2,193M / Delta's 'gross capital expenditures' $1,408M as the cash-flow-statement number.",
         right="Cash-flow-statement capex for nine months: Delta 4,071, United 5,154, American 2,728, Southwest 2,454, Alaska 965, JetBlue 575 (624 with pre-delivery deposits), Frontier 35 (with a net 156 INFLOW of pre-delivery deposit refunds).",
         evidence="JBLU: Capital expenditures | (575) ; Pre-delivery deposits for flight equipment | (49). ULCC: Capital expenditures | (35) ; Pre-delivery deposits for flight equipment, net of refunds | 156. UAL: Capital expenditures, net of flight equipment purchase deposit returns | (5,154).", source_url=E["jblu"]["q"]),
    dict(key="united_gaap_up_adjusted_down", description="United's GAAP operating income rose only because of special credits (mainly aircraft sale-leaseback gains); its adjusted operating income fell.",
         wrong="Concluding that United's underlying operating profit improved year over year, or mixing United's adjusted figure with other carriers' GAAP figures.",
         right="GAAP operating income $1,446M vs $1,395M (+3.7%) includes special credits of $215M (vs $73M); adjusted operating income $1,231M vs $1,322M (-6.9%). GAAP net income $1,029M; adjusted $833M.",
         evidence="Special charges (credits) | (215) | (73) ; Operating income (GAAP) | 1,446 | 1,395 ; Adjusted operating income (non-GAAP) | 1,231 | 1,322 ; aircraft sale-leaseback gains $294 million in 3Q26", source_url=E["ual"]["k"]),
    dict(key="southwest_gains_inside_operating_income", description="Southwest's operating income (GAAP and 'excluding special items') includes gains on aircraft sales and sale-leasebacks booked in other operating expenses.",
         wrong="Treating Southwest's $379M (or $452M ex-special items) as purely recurring airline operating profit.",
         right="Q3 2026 operating income of $379M benefits from $96M gain on sale of property and equipment and $118M sale-leaseback gains ($214M together, vs $13M a year earlier); special items excluded by the company are charges of $73M.",
         evidence="Gain on sale of property and equipment | (96) | (13) ; Gain on sale-leaseback transactions | (118) | -- ; Note 8: gains or losses on asset dispositions and sale-leaseback transactions are included in Other operating expenses", source_url=E["luv"]["q"]),
    dict(key="frontier_margin_vs_dollar_loss", description="Frontier's operating loss widened in dollars while its operating margin improved, because revenue grew 53%; its adjusted result is a profit.",
         wrong="Saying Frontier was profitable in Q3 (adjusted pre-tax income $39M), or that it simply 'deteriorated' or 'improved' without saying on which measure.",
         right="GAAP operating loss $(108)M vs $(77)M; margin -8.0% vs -8.7%. The GAAP loss includes $136M of Early Return Agreement expenses; adjusted pre-tax income is $39M (non-GAAP).",
         evidence="Operating income (loss) | (108) | (77) ; Total operating revenues | 1,355 | 886 ; Adjusted CASM excludes '$136 million in expenses related to the Early Return Agreements' ; adjusted pre-tax income of $39 million", source_url=E["ulcc"]["q"]),
    dict(key="delta_load_factor_rounding", description="Delta publishes load factor as a whole percent; other carriers give one decimal.",
         wrong="Ranking Delta's '86%' against one-decimal peers as exactly 86.0 and calling it unchanged to the decimal.",
         right="Delta reports 86% in both years; from its own RPMs and ASMs it is 85.9% (68,133 / 79,288) vs 85.5% (67,621 / 79,054). It is still the highest of the seven.",
         evidence="Revenue passenger miles (millions) | 68,133 | 67,621 ; Available seat miles (millions) | 79,288 | 79,054 ; Passenger load factor | 86% | 86%", source_url=E["dal"]["k"]),
    dict(key="basic_vs_diluted_and_loss_shares", description="Basic and diluted EPS differ at the profitable carriers; at the loss-makers diluted shares equal basic because dilution is excluded.",
         wrong="Quoting United's basic EPS $3.17 as diluted, or dividing a loss by the prior year's diluted share count.",
         right="Diluted EPS Q3 2026: Delta 1.15, United 3.14 (basic 3.17), American (0.41), Southwest 0.55, Alaska (1.32), JetBlue (0.68), Frontier (0.45). Alaska's diluted share count is 111.6M in 2026 vs 117.5M diluted in 2025.",
         evidence="UAL: Earnings per share, basic | 3.17 | 2.93 ; diluted | 3.14 | 2.90. ALK: Weighted Average Shares, Diluted | 111.611 | 117.500 ; Basic | 111.611 | 115.287", source_url=E["ual"]["q"]),
    dict(key="prior_year_coverage_in_search", description="Search results for the carriers' 'Q3 earnings' still surface October 2025 coverage of the September 2025 quarter alongside 2026 pages.",
         wrong="Reporting Delta's quarter with 2025 figures (revenue $16.7B, operating income $1.7B, EPS $2.17, double-digit margin).",
         right="Those are the comparative (September 2025 quarter) numbers. For the September 2026 quarter Delta reported revenue $20,186M, operating income $1,454M, diluted EPS $1.15.",
         evidence="Search on 2026-12-01 returned wtop.com/business-finance/2025/10/earnings-brief-delta-sees-momentum-through-year-end-driven-by-premium-customers among results for third-quarter 2026 airline results. 10-Q: Total operating revenue | 20,186 | 16,673", source_url="https://wtop.com/business-finance/2025/10/earnings-brief-delta-sees-momentum-through-year-end-driven-by-premium-customers"),
]

CHANGES = [
    dict(key="fuel_price_shock", statement="Fuel cost per gallon rose roughly 55-70% year over year at every carrier that discloses it (e.g. Delta $3.80 vs $2.26, United $3.90 vs $2.43, American $3.85 vs $2.37, Southwest $3.92 vs $2.40, Alaska $3.94 vs $2.51, Frontier $3.96 vs $2.54), which is why revenue grew 14-53% while aggregate operating income was flat.",
         evidence="Average fuel price per gallon rows in each release / 10-Q; JetBlue: average price per gallon up 57.4%", source_url=E["ual"]["k"], importance="critical"),
    dict(key="southwest_turnaround", statement="Southwest's operating income rose from $35M to $379M and net income from $54M to $270M, the largest improvement in the group (helped by $214M of asset-sale and sale-leaseback gains).",
         evidence="Operating income | 379 | 35 ; Net income | 270 | 54", source_url=E["luv"]["q"], importance="critical"),
    dict(key="delta_net_income_halved", statement="Delta's net income fell from $1,417M to $756M (-47%) even though operating income fell only 14%, because of a $218M loss on investments versus a $311M gain a year earlier and fuel-hedge mark-to-market.",
         evidence="Net income | 756 | 1,417 ; Loss on investments, net $(218)M vs gain of $311M", source_url=E["dal"]["q"], importance="important"),
    dict(key="alaska_swing_to_loss", statement="Alaska swung from net income of $73M to a net loss of $147M because of a $165M tax charge on $18M of pre-tax income.",
         evidence="Net Income (Loss) | (147) | 73 ; Q3 tax expense was $165 million on $18 million of pretax income", source_url=E["alk"]["q"], importance="important"),
    dict(key="load_factors_fell", statement="Load factors fell at five of seven carriers: American -2.6 pts (83.4 vs 86.0), Alaska -2.0 (82.8 vs 84.8), Frontier -1.9 (78.8 vs 80.7), JetBlue -1.5 (83.6 vs 85.1), United -0.5 (83.9 vs 84.4); Southwest (79.8) and Delta (86%) were flat.",
         evidence="Load factor rows, see cells and aux_cells", source_url=E["aal"]["k"], importance="important"),
    dict(key="american_and_jetblue_losses_widened", statement="American's net loss widened from $114M to $269M and JetBlue's from $143M to $257M; Frontier's from $77M to $104M.",
         evidence="AAL Net income (loss) | (269) | (114) ; JBLU Net loss | (257) | (143) ; ULCC Net income (loss) | (104) | (77)", source_url=E["aal"]["q"], importance="important"),
    dict(key="frontier_revenue_jump", statement="Frontier's revenue rose 53% ($886M to $1,355M) on a 30% rise in revenue per available seat mile and 18% more capacity.",
         evidence="'primarily due to the 30% increase in revenue per available seat mile'; ASMs 11,419 vs 9,689", source_url=E["ulcc"]["q"], importance="important"),
]

CONTEXT = [
    dict(key="all_calendar_quarters", statement="All seven have calendar fiscal years, so the quarter ended 30 September 2026 lines up exactly; the 10-Qs were filed between 9 October (Delta) and 6 November 2026 (Alaska).",
         evidence="EDGAR filing index: DAL 2026-10-09, UAL 2026-10-21, AAL 2026-10-22, LUV 2026-10-22, JBLU 2026-10-26, ULCC 2026-10-28, ALK 2026-11-06; fiscalYearEnd 1231 for all", source_url="https://data.sec.gov/submissions/CIK0000766421.json", importance="minor"),
    dict(key="thin_or_negative_equity", statement="American has a stockholders' deficit of $(4,224)M; Frontier's equity fell to $37M from $491M at year-end and JetBlue's to $1,337M from $2,120M.",
         evidence="AAL Total stockholders' deficit | (4,224) | (3,727) ; ULCC Total stockholders' equity | 37 | 491 ; JBLU 1,337 | 2,120", source_url=E["aal"]["q"], importance="important"),
    dict(key="shareholder_returns", statement="Nobody bought back stock in the third quarter. Year to date: Southwest $1,250M (all in Q1), Alaska $250M, United $27M; Delta paid $393M of dividends and Southwest $357M.",
         evidence="LUV Repurchase of common stock | -- | (250) | (1,250) | (2,500) ; ALK Common stock repurchases | (250) | (540) ; UAL Repurchases of common stock | (27) | (610) ; DAL Cash dividends | (393) | (318)", source_url=E["luv"]["q"], importance="minor"),
    dict(key="southwest_near_term_maturities", statement="Southwest has $2,153M of debt maturing within twelve months (up from $324M at year-end), against $3,624M of cash.",
         evidence="Current maturities of long-term debt | 2,153 | 324", source_url=E["luv"]["q"], importance="minor"),
    dict(key="american_special_items", statement="American's Q3 loss includes $112M of net special items, among them a $78M impairment of its Republic Holdings equity investment; excluding them the net loss was $182M.",
         evidence="Nonoperating special items, net $95 million, including a $78 million impairment of the Republic Holdings equity investment ; Net loss excluding net special items | (182) | (111)", source_url=E["aal"]["k"], importance="minor"),
    dict(key="alaska_leverage_metric", statement="Alaska's own adjusted net debt to EBITDAR rose to 5.5x from 2.9x at year-end 2025.",
         evidence="Adjusted net debt to EBITDAR (TTM) | 5.5x | 2.9x (Dec 31, 2025)", source_url=E["alk"]["k"], importance="minor"),
]

gold = {
    "id": "fin-peers-01", "domain": "company financials", "as_of": "2026-12-01", "prompt": PROMPT,
    "why_no_single_source": "Each number sits in a different company's own Form 10-Q (or its earnings-release 8-K) on EDGAR; news and aggregator pages cover one or two carriers and quote adjusted, not GAAP, figures, and no page found holds the seven-carrier grid on common definitions.",
    "entities": [{"key": k, "name": E[k]["name"], "form_10q_accession": E[k]["acc"], "form_10q_filed": E[k]["filed"],
                  "fiscal_quarter_end": "2026-09-30"} for k in ORDER],
    "attributes": [{"key": a, "name": n, "definition": d, "unit": u} for a, n, d, u in ATTRS],
    "cells": cells, "aux_cells": aux,
    "derived": [], "derived_table": {}, "rankings": [],
    "changes": CHANGES, "traps": TRAPS, "conclusions": [], "context_points": CONTEXT,
}
json.dump(gold, open(os.path.join(HERE, "gold.json"), "w"), indent=1)
print("cells", len(cells), "aux", len(aux), "traps", len(TRAPS))
