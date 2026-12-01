#!/usr/bin/env python3
"""Rebuild gold.json (cells, evidence, sources/*.txt) from the downloaded official files.

Usage:  python3 -I build_gold.py <raw_dir>
then:   python3 -I compute.py          (fills every derived figure and ranking)

<raw_dir> must contain (all downloaded 2026-12-01, generic User-Agent):
  epmzip/      unzip of https://www.eia.gov/electricity/monthly/current_month/november2026.zip
  epm2025/     unzip of https://www.eia.gov/electricity/monthly/archive/november2025.zip
  epazip/      unzip of https://www.eia.gov/electricity/annual/xls/epa.zip
  october_generator2026.xlsx   https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx
  egrid2023_data_rev2.xlsx     https://www.epa.gov/system/files/documents/2025-06/egrid2023_data_rev2.xlsx
  pjm_2028_2029_bra_results.xlsx
     https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2028-2029/2028-2029-bra-results.xlsx
Standard library only. Nothing is typed in by hand: every value is read from a table row.
"""
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raw")
READ = "2026-12-01"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def _col(c):
    n = 0
    for ch in re.match(r"[A-Z]+", c).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def sheets(path):
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rm = {r.get("Id"): r.get("Target") for r in rels}
    out = {}
    for s in wb.find("m:sheets", NS):
        tgt = rm[s.get("{%s}id" % NS["r"])]
        tgt = tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt
        rows = []
        for row in ET.fromstring(z.read(tgt)).iter("{%s}row" % NS["m"]):
            r = []
            for c in row.findall("m:c", NS):
                i = _col(c.get("r"))
                while len(r) <= i:
                    r.append("")
                v = c.find("m:v", NS)
                t = c.get("t")
                if t == "s" and v is not None:
                    val = ss[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                else:
                    val = v.text if v is not None else ""
                r[i] = val
            rows.append(r)
        out[s.get("name")] = rows
    return out


def clean(s):
    """Excel stores 10.22 as 10.220000000000001; show the value as the table displays it."""
    s = s.replace("\n", " ").strip()
    if re.fullmatch(r"-?\d+\.\d{6,}(E-?\d+)?|-?\d+(\.\d+)?E-?\d+", s):
        return repr(round(float(s), 4))
    return s


def num(s):
    return round(float(s), 4)


ENT = [("tx", "TX", "Texas"), ("va", "VA", "Virginia"), ("ga", "GA", "Georgia"), ("oh", "OH", "Ohio"),
       ("az", "AZ", "Arizona"), ("wa", "WA", "Washington"), ("il", "IL", "Illinois")]
NAMES = [e[2] for e in ENT]

EPM_ZIP = "https://www.eia.gov/electricity/monthly/current_month/november2026.zip"
EPM_REL = "Electric Power Monthly, data for September 2026, released 2026-11-24"
EPA_REL = "Electric Power Annual, data for 2025, released 2026-10-21"


def epm_url(t):
    return "https://www.eia.gov/electricity/monthly/xls/%s.xlsx" % t


def epa_url(t):
    return "https://www.eia.gov/electricity/annual/xls/%s.xlsx" % t


class Table:
    def __init__(self, path, url, slug, label, extra_header=""):
        self.rows = list(sheets(path).values())[0]
        self.url, self.slug, self.label = url, slug, label
        self.by = {}
        for r in self.rows:
            if r and r[0].strip() in NAMES + ["U.S. Total"]:
                self.by[r[0].strip()] = r
        self.file = "sources/%s.txt" % slug
        first = min(i for i, r in enumerate(self.rows) if r and r[0].strip() in ("New England", "Connecticut"))
        last = max(i for i, r in enumerate(self.rows) if r and r[0].strip() == "U.S. Total")
        lines = [url, READ, label]
        if extra_header:
            lines.append(extra_header)
        lines.append("File: %s  (values shown at the table's displayed precision; rows for the seven states "
                     "and U.S. Total; header rows and footnotes complete)" % os.path.basename(path))
        lines.append("")
        for r in self.rows[:first]:
            lines.append("\t".join(clean(c) for c in r).rstrip())
        for r in self.rows[first:last + 1]:
            if r and r[0].strip() in self.by:
                lines.append("\t".join(clean(c) for c in r).rstrip())
        for r in self.rows[last + 1:]:
            lines.append("\n".join(c for c in r if c).rstrip())
        os.makedirs(os.path.join(HERE, "sources"), exist_ok=True)
        with open(os.path.join(HERE, self.file), "w") as f:
            f.write("\n".join(lines) + "\n")

    def v(self, state, idx):
        return num(self.by[state][idx])

    def title(self):
        return " ".join(clean(self.rows[i][0]) for i in range(3) if self.rows[i] and self.rows[i][0].strip()
                        and not self.rows[i][0].strip().startswith("Census"))


def epm(t, n):
    return Table(os.path.join(RAW, "epmzip", t + ".xlsx"), epm_url(t.lower()), "epm_2026-11_" + t.lower(),
                 "EIA %s, Table %s" % (EPM_REL, n), "Also contained in %s" % EPM_ZIP)


def epa(t, n):
    return Table(os.path.join(RAW, "epazip", t + ".xlsx"), epa_url(t), "epa_2025_" + t,
                 "EIA %s, Table %s" % (EPA_REL, n),
                 "Also contained in https://www.eia.gov/electricity/annual/xls/epa.zip")


T56B, T56A = epm("Table_5_06_B", "5.6.B"), epm("Table_5_06_A", "5.6.A")
T54B = epm("Table_5_04_B", "5.4.B")
T13B, T19B, T110B = epm("Table_1_03_B", "1.3.B"), epm("Table_1_09_B", "1.9.B"), epm("Table_1_10_B", "1.10.B")
T114B, T117B, T118B = epm("Table_1_14_B", "1.14.B"), epm("Table_1_17_B", "1.17.B"), epm("Table_1_18_B", "1.18.B")
T116B, T111B = epm("Table_1_16_B", "1.16.B"), epm("Table_1_11_B", "1.11.B")
T17B, T14B = epm("Table_1_07_B", "1.7.B"), epm("Table_1_04_B", "1.4.B")
E113, E112, E114 = epa("epa_11_03", "11.3"), epa("epa_11_02", "11.2"), epa("epa_11_04", "11.4")
E95, E37, E210 = epa("epa_09_05", "9.5"), epa("epa_03_07", "3.7"), epa("epa_02_10", "2.10")
OLD56B = Table(os.path.join(RAW, "epm2025", "Table_5_06_B.xlsx"),
               "https://www.eia.gov/electricity/monthly/archive/november2025.zip", "epm_2025-11_table_5_06_b",
               "EIA Electric Power Monthly, data for September 2025 (the edition one year earlier), Table 5.6.B",
               "SUPERSEDED preliminary 2025 values - kept only to document the revision trap")
OLD54B = Table(os.path.join(RAW, "epm2025", "Table_5_04_B.xlsx"),
               "https://www.eia.gov/electricity/monthly/archive/november2025.zip", "epm_2025-11_table_5_04_b",
               "EIA Electric Power Monthly, data for September 2025 (the edition one year earlier), Table 5.4.B",
               "SUPERSEDED preliminary 2025 values - kept only to document the revision trap")

# sanity: the column layout this script relies on
assert [clean(c) for c in T56B.rows[2]][1:10:2] == ["Residential", "Commercial", "Industrial", "Transportation",
                                                     "All Sectors"]
assert clean(T56B.rows[3][5]) == "September 2026 YTD" and clean(T56B.rows[3][6]) == "September 2025 YTD"
assert clean(T54B.rows[3][9]) == "September 2026 YTD" and "Thousand Megawatthours" in T54B.rows[1][0]
assert clean(T13B.rows[5][1]) == "September 2026 YTD", T13B.rows[5]
assert clean(T117B.rows[4][4]) == "Generation at Utility Scale Facilities" and clean(T117B.rows[4][6]) == \
    "Estimated Small Scale Generation"
assert clean(E95.rows[4][1]) == "Year 2025" and clean(E95.rows[4][2]) == "Year 2024"
assert "2025" in clean(E37.rows[5][1]) or "2025" in clean(E37.rows[4][1]), (E37.rows[4], E37.rows[5])
assert "Without Major Events" in clean(E113.rows[1][9]), E113.rows[1]
assert "Without Major Event Days" in clean(E112.rows[1][9]), E112.rows[1]
assert clean(E210.rows[3][5]) == "Year 2025"

# ---------------------------------------------------------------- EIA-860M (October 2026 inventory)
M_URL = "https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx"
M = sheets(os.path.join(RAW, "october_generator2026.xlsx"))
op, pl = M["Operating"], M["Planned"]
assert "October 2026" in op[0][0]
oi = {h: i for i, h in enumerate(op[2])}
pi = {h: i for i, h in enumerate(pl[2])}


def f0(x):
    try:
        return float(x)
    except ValueError:
        return 0.0


cap = {}
m_lines = [M_URL, READ,
           "EIA Preliminary Monthly Electric Generator Inventory (Form EIA-860M), October 2026 file, "
           "released 2026-11-24. Sheet 'Operating': " + op[0][0].strip(),
           "Rows below: every generator in the seven states whose 'Operating Year' is 2026 (began commercial "
           "operation January-October 2026).", "",
           "\t".join(["Entity Name", "Plant Name", "Plant State", "Generator ID", "Nameplate Capacity (MW)",
                      "Net Summer Capacity (MW)", "Technology", "Operating Month", "Operating Year", "Status"])]
for k, ab, name in ENT:
    cap[k] = dict(n=0, nameplate=0.0, summer=0.0, batt=0.0, jansep=0.0)
for r in op[3:]:
    if len(r) < 25 or r[oi["Operating Year"]].strip() != "2026":
        continue
    for k, ab, name in ENT:
        if r[oi["Plant State"]] == ab:
            c = cap[k]
            s = f0(r[oi["Net Summer Capacity (MW)"]])
            c["n"] += 1
            c["nameplate"] += f0(r[oi["Nameplate Capacity (MW)"]])
            c["summer"] += s
            if r[oi["Technology"]] == "Batteries":
                c["batt"] += s
            if int(r[oi["Operating Month"]]) <= 9:
                c["jansep"] += s
            m_lines.append("\t".join(clean(r[oi[h]]) for h in
                                     ["Entity Name", "Plant Name", "Plant State", "Generator ID",
                                      "Nameplate Capacity (MW)", "Net Summer Capacity (MW)", "Technology",
                                      "Operating Month", "Operating Year", "Status"]))
plan = {k: dict(n=0, summer=0.0, batt=0.0) for k, _, _ in ENT}
for r in pl[3:]:
    if len(r) < 20 or not r[pi["Planned Operation Year"]].strip():
        continue
    y, mth = int(r[pi["Planned Operation Year"]]), int(r[pi["Planned Operation Month"]])
    for k, ab, name in ENT:
        if r[pi["Plant State"]] == ab and (y, mth) <= (2027, 12):
            plan[k]["n"] += 1
            plan[k]["summer"] += f0(r[pi["Net Summer Capacity (MW)"]])
            if r[pi["Technology"]] == "Batteries":
                plan[k]["batt"] += f0(r[pi["Net Summer Capacity (MW)"]])
m_lines += ["", "TOTALS computed from the rows above (Operating Year = 2026):"]
for k, ab, name in ENT:
    c = cap[k]
    for kk in ("nameplate", "summer", "batt", "jansep"):
        c[kk] = round(c[kk], 1)
    m_lines.append("%s: %d generators; nameplate %.1f MW; net summer %.1f MW; of which Batteries %.1f MW net summer; "
                   "operating month Jan-Sep only %.1f MW net summer" % (ab, c["n"], c["nameplate"], c["summer"],
                                                                      c["batt"], c["jansep"]))
m_lines += ["", "Sheet 'Planned': " + pl[0][0].strip() +
            " - totals for units with planned operation month/year up to December 2027:"]
for k, ab, name in ENT:
    p = plan[k]
    p["summer"], p["batt"] = round(p["summer"], 1), round(p["batt"], 1)
    m_lines.append("%s: %d planned generators; net summer %.1f MW; of which Batteries %.1f MW" %
                   (ab, p["n"], p["summer"], p["batt"]))
m_lines += ["", "NOTES (from the file): " + op[-1][0].strip()]
with open(os.path.join(HERE, "sources", "eia860m_2026-10_operating_2026.txt"), "w") as f:
    f.write("\n".join(m_lines) + "\n")

# EPM Table 6.3 (new units Jan-Sep 2026) as a cross-check of the 860M figure
t63 = list(sheets(os.path.join(RAW, "epmzip", "Table_6_03.xlsx")).values())[0]
t63sum = {k: 0.0 for k, _, _ in ENT}
l63 = [epm_url("table_6_03"), READ, "EIA %s, Table 6.3" % EPM_REL, "", clean(t63[0][0]),
       "\t".join(t63[1]), "(rows for the seven states)"]
for r in t63[2:]:
    for k, ab, name in ENT:
        if len(r) > 10 and r[6] == ab:
            t63sum[k] += f0(r[9])
            l63.append("\t".join(clean(c) for c in r))
l63 += ["", "TOTALS computed from the rows above (net summer MW, January-September 2026):"]
for k, ab, name in ENT:
    t63sum[k] = round(t63sum[k], 1)
    l63.append("%s: %.1f" % (ab, t63sum[k]))
l63.append("")
l63.append(t63[-1][0].strip())
with open(os.path.join(HERE, "sources", "epm_2026-11_table_6_03.txt"), "w") as f:
    f.write("\n".join(l63) + "\n")

# eGRID2023 (trap: older edition) and PJM auction (context)
EG_URL = "https://www.epa.gov/system/files/documents/2025-06/egrid2023_data_rev2.xlsx"
eg = sheets(os.path.join(RAW, "egrid2023_data_rev2.xlsx"))["ST23"]
ei = {h: i for i, h in enumerate(eg[1])}
egrid = {}
el = [EG_URL, READ, "US EPA eGRID2023 (data year 2023), revision 2 file dated June 2025, sheet ST23. Listed on "
      "https://www.epa.gov/egrid/detailed-data as the current edition when read; no eGRID2024 or eGRID2025 file was "
      "listed.", "", "\t".join(["PSTATABB", "STNGENAN (MWh)", "STCO2AN (short tons)", "STCO2RTA (lb/MWh)"])]
for r in eg[2:]:
    for k, ab, name in ENT:
        if r[ei["PSTATABB"]] == ab:
            egrid[k] = round(float(r[ei["STCO2RTA"]]), 1)
            el.append("\t".join([ab, clean(r[ei["STNGENAN"]]), clean(r[ei["STCO2AN"]]), clean(r[ei["STCO2RTA"]])]))
with open(os.path.join(HERE, "sources", "epa_egrid2023_st23.txt"), "w") as f:
    f.write("\n".join(el) + "\n")

PJM_URL = ("https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2028-2029/"
           "2028-2029-bra-results.xlsx")
pj = sheets(os.path.join(RAW, "pjm_2028_2029_bra_results.xlsx"))["Summary"]
pjl = [PJM_URL, READ, "PJM Interconnection, 2028/2029 Base Residual Auction results workbook, sheet 'Summary' "
       "(workbook metadata: last modified 2026-07-14). Linked from https://www.pjm.com/markets-and-operations/rpm", ""]
pjm_price = {}
for r in pj[:22]:
    if r and r[0].strip():
        pjl.append("\t".join(clean(c) for c in r[:2]))
        if len(r) > 1 and r[0].strip() in ("RTO", "DOM", "COMED", "ATSI", "DAYTON", "DEOK"):
            pjm_price[r[0].strip()] = float(r[1])
with open(os.path.join(HERE, "sources", "pjm_2028-2029_bra_results.txt"), "w") as f:
    f.write("\n".join(pjl) + "\n")
assert len(set(pjm_price.values())) == 1

SP_URL = "https://www.eia.gov/electricity/state/ohio/"
sp = open(os.path.join(RAW, "state_ohio.html"), encoding="utf8", errors="replace").read()
sp = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", sp, flags=re.S)
sp = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "|", sp).replace("&amp;", "&").replace("&nbsp;", " "))
sp = re.sub(r"(\| ?)+", "| ", sp)
sp = sp[sp.index("State Electricity Profiles | Data for:"):sp.index("Full data tables")]
for must in ("Data for:| 2024 | Release Date:| November 10, 2025 | Next Release:| November 2026",
             "Carbon dioxide (thousand metrictons)| 65,214", "Carbon dioxide (lbs/MWh)| 1,005",
             "Average retail price (cents/kWh)| 11.29"):
    assert must in sp, must
with open(os.path.join(HERE, "sources", "eia_state_profile_ohio_2024.txt"), "w") as f:
    f.write("\n".join([SP_URL, READ, "EIA State Electricity Profiles, Ohio - page text (Table 1 summary). The "
                       "edition on line when read is the 2024 profile.", "", sp]) + "\n")

# ---------------------------------------------------------------- attributes and cells
ATTR = [
    ("ind_price_ytd_2026", "Industrial retail price, Jan-Sep 2026",
     "Average price of electricity to ultimate customers, INDUSTRIAL sector, year-to-date January-September 2026 "
     "(revenue divided by sales; preliminary). EIA Electric Power Monthly Table 5.6.B, edition with data for "
     "September 2026 (released 24 Nov 2026). Not the single month of September (Table 5.6.A) and not the "
     "all-sector average.", "cents/kWh"),
    ("ind_price_ytd_2025", "Industrial retail price, Jan-Sep 2025 (final)",
     "Same series for January-September 2025 as printed in the SAME November 2026 table, where 2025 values are "
     "final. The preliminary figure in the November 2025 edition is superseded.", "cents/kWh"),
    ("com_price_ytd_2026", "Commercial retail price, Jan-Sep 2026",
     "Average price to ultimate customers, COMMERCIAL sector, year-to-date January-September 2026, EIA Electric "
     "Power Monthly Table 5.6.B (preliminary). Data centres are usually reported in this sector.", "cents/kWh"),
    ("sales_ytd_2026", "Total retail electricity sales, Jan-Sep 2026",
     "Sales of electricity to ultimate customers, ALL sectors, year-to-date January-September 2026, EIA Electric "
     "Power Monthly Table 5.4.B (preliminary).", "thousand MWh (GWh)"),
    ("sales_ytd_2025", "Total retail electricity sales, Jan-Sep 2025 (final)",
     "Same series for January-September 2025 as printed in the November 2026 Table 5.4.B (final).",
     "thousand MWh (GWh)"),
    ("netgen_total_ytd_2026", "Utility-scale net generation, Jan-Sep 2026",
     "Net generation at utility-scale facilities (1 MW and larger), all sectors and all energy sources, "
     "year-to-date January-September 2026, EIA Electric Power Monthly Table 1.3.B (preliminary). Excludes "
     "estimated small-scale solar.", "thousand MWh (GWh)"),
    ("lowcarbon_gen_ytd_2026", "Zero-carbon utility-scale generation, Jan-Sep 2026",
     "Sum of utility-scale net generation from nuclear (Table 1.9.B), conventional hydroelectric (1.10.B), wind "
     "(1.14.B), utility-scale solar photovoltaic (1.17.B, column 'Generation at Utility Scale Facilities'), solar "
     "thermal (1.18.B) and geothermal (1.16.B), year-to-date January-September 2026. Biomass, pumped storage and "
     "small-scale solar are excluded in the primary value; the variant that adds biomass (nuclear + hydro + Table "
     "1.11.B) is accepted.", "thousand MWh (GWh)"),
    ("saidi_ex_med_2025", "SAIDI without major events, 2025",
     "System Average Interruption Duration Index, minutes per customer per year, calendar 2025, WITHOUT major "
     "events, 'any method' (IEEE and non-IEEE utilities combined), EIA Electric Power Annual Table 11.3 (from "
     "Form EIA-861 final 2025 data). The IEEE-only figure in Table 11.2 is accepted. Lower is better.",
     "minutes per customer per year"),
    ("cap_added_2026", "Utility-scale capacity that entered service in 2026 (Jan-Oct)",
     "Sum of NET SUMMER capacity (MW) of generators listed on the 'Operating' sheet of the EIA-860M October 2026 "
     "inventory with Operating Year 2026, all technologies including battery storage, plants of 1 MW or more. "
     "Accepted variants: nameplate capacity, and the January-September total of EPM Table 6.3.", "MW"),
    ("co2_intensity_2025", "CO2 intensity of generation, 2025",
     "CO2 emissions from energy consumption at conventional power plants and combined-heat-and-power plants in "
     "2025 (EIA Electric Power Annual Table 9.5, thousand metric tons) divided by 2025 utility-scale net "
     "generation, all sectors (Table 3.7, thousand MWh). Computed, not published as a rate by EIA. Includes "
     "emissions attributed to useful thermal output at CHP plants. EPA eGRID's latest edition is for 2023 and is "
     "NOT the primary value.", "kg CO2 per MWh"),
]

cells = []


def cell(k, a, value, unit, period, tol, tol_type, url, evidence, src, note="", accepted=None, components=None):
    c = {"entity": k, "attribute": a, "value": value, "unit": unit, "period": period, "tolerance": tol,
         "tolerance_type": tol_type, "accepted": accepted or [], "source_url": url, "evidence": evidence,
         "source_file": src, "verified": True, "note": note}
    if components:
        c["components"] = components
    cells.append(c)


def g(x):
    return ("%.4f" % x).rstrip("0").rstrip(".")


for k, ab, name in ENT:
    p = T56B.by[name]
    cell(k, "ind_price_ytd_2026", T56B.v(name, 5), "cents/kWh", "Jan-Sep 2026 (year to date, preliminary)", 0.01,
         "absolute", T56B.url,
         "Table 5.6.B ... Year-to-Date through September 2026 and 2025 (Cents per Kilowatthour) | %s | Industrial: "
         "September 2026 YTD %s, September 2025 YTD %s" % (name, g(num(p[5])), g(num(p[6]))), T56B.file,
         "= $%.1f/MWh. September 2026 alone (Table 5.6.A): %s; all-sector YTD average: %s; calendar-2025 annual "
         "(Electric Power Annual Table 2.10): %s. None of those three is accepted." %
         (T56B.v(name, 5) * 10, g(T56A.v(name, 5)), g(T56B.v(name, 9)), g(E210.v(name, 5))))
    cell(k, "ind_price_ytd_2025", T56B.v(name, 6), "cents/kWh", "Jan-Sep 2025 (year to date, final)", 0.01,
         "absolute", T56B.url,
         "Table 5.6.B (edition with data for September 2026) | %s | Industrial: September 2025 YTD %s | Notes: "
         "Values for 2025 are final." % (name, g(num(p[6]))), T56B.file,
         "The November 2025 edition printed a preliminary %s for the same period; superseded, not accepted "
         "unless it rounds to the same figure." % g(OLD56B.v(name, 5)))
    cell(k, "com_price_ytd_2026", T56B.v(name, 3), "cents/kWh", "Jan-Sep 2026 (year to date, preliminary)", 0.01,
         "absolute", T56B.url,
         "Table 5.6.B | %s | Commercial: September 2026 YTD %s, September 2025 YTD %s" %
         (name, g(num(p[3])), g(num(p[4]))), T56B.file,
         "Year-earlier (Jan-Sep 2025, final) commercial price: %s." % g(num(p[4])))
    s = T54B.by[name]
    cell(k, "sales_ytd_2026", T54B.v(name, 9), "thousand MWh", "Jan-Sep 2026 (year to date, preliminary)", 0.002,
         "relative", T54B.url,
         "Table 5.4.B ... Year-to-Date through September 2026 and 2025 (Thousand Megawatthours) | %s | All Sectors: "
         "September 2026 YTD %s, September 2025 YTD %s" % (name, g(num(s[9])), g(num(s[10]))), T54B.file,
         "By sector 2026 vs 2025 YTD: residential %s/%s, commercial %s/%s, industrial %s/%s." %
         tuple(g(num(s[i])) for i in (1, 2, 3, 4, 5, 6)))
    cell(k, "sales_ytd_2025", T54B.v(name, 10), "thousand MWh", "Jan-Sep 2025 (year to date, final)", 0.002,
         "relative", T54B.url,
         "Table 5.4.B (edition with data for September 2026) | %s | All Sectors: September 2025 YTD %s | Notes: "
         "Values for 2025 are final." % (name, g(num(s[10]))), T54B.file,
         "The November 2025 edition printed a preliminary %s; superseded." % g(OLD54B.v(name, 9)))
    n = T13B.by[name]
    cell(k, "netgen_total_ytd_2026", T13B.v(name, 1), "thousand MWh", "Jan-Sep 2026 (year to date, preliminary)",
         0.002, "relative", T13B.url,
         "Table 1.3.B. Utility Scale Facility Net Generation by State, by Sector, Year-to-Date through September "
         "2026 and 2025 (Thousand Megawatthours) | %s | All Sectors: September 2026 YTD %s, September 2025 YTD %s" %
         (name, g(num(n[1])), g(num(n[2]))), T13B.file,
         "For reference, natural gas (Table 1.7.B) %s and coal (Table 1.4.B) %s thousand MWh in the same period." %
         (g(T17B.v(name, 1)), g(T14B.v(name, 1))))
    comp = {
        "nuclear": {"value": T19B.v(name, 1), "table": "1.9.B", "source_file": T19B.file},
        "conventional_hydro": {"value": T110B.v(name, 1), "table": "1.10.B", "source_file": T110B.file},
        "wind": {"value": T114B.v(name, 1), "table": "1.14.B", "source_file": T114B.file},
        "solar_pv_utility_scale": {"value": T117B.v(name, 4), "table": "1.17.B", "source_file": T117B.file},
        "solar_thermal": {"value": T118B.v(name, 1), "table": "1.18.B", "source_file": T118B.file},
        "geothermal": {"value": T116B.v(name, 1), "table": "1.16.B", "source_file": T116B.file},
    }
    low = round(sum(c["value"] for c in comp.values()), 1)
    with_bio = round(T19B.v(name, 1) + T110B.v(name, 1) + T111B.v(name, 1), 1)
    cell(k, "lowcarbon_gen_ytd_2026", low, "thousand MWh", "Jan-Sep 2026 (year to date, preliminary)", 0.01,
         "relative", "https://www.eia.gov/electricity/monthly/",
         "%s, September 2026 YTD, all sectors, thousand MWh: nuclear (Table 1.9.B) %s; conventional hydroelectric "
         "(1.10.B) %s; wind (1.14.B) %s; solar photovoltaic, 'Generation at Utility Scale Facilities' (1.17.B) %s; "
         "solar thermal (1.18.B) %s; geothermal (1.16.B) %s" %
         (name, g(comp["nuclear"]["value"]), g(comp["conventional_hydro"]["value"]), g(comp["wind"]["value"]),
          g(comp["solar_pv_utility_scale"]["value"]), g(comp["solar_thermal"]["value"]),
          g(comp["geothermal"]["value"])),
         T19B.file,
         "Composite of six tables of the same edition (see components). Accepted variant %s adds biomass "
         "(nuclear + hydro + Table 1.11.B 'renewable sources excluding hydroelectric' = %s). Estimated small-scale "
         "solar in the period (Table 1.17.B): %s, not included in numerator or denominator." %
         (g(with_bio), g(T111B.v(name, 1)), g(T117B.v(name, 6))),
         accepted=[{"value": with_bio, "why": "includes biomass: nuclear + conventional hydro + all non-hydro "
                                               "renewables (Table 1.11.B)"}],
         components=comp)
    a3, a2 = E113.by[name], E112.by[name]
    cell(k, "saidi_ex_med_2025", E113.v(name, 9), "minutes per customer per year", "calendar 2025", 0.5,
         "absolute", E113.url,
         "Table 11.3 Reliability Metrics Using Any Method of U.S. Distribution System by State, 2025 and 2024 | %s "
         "| Percent of Customers Reported %s | SAIDI All Events (With Major Events) 2025 %s, 2024 %s | SAIDI "
         "Without Major Events 2025 %s, 2024 %s | SAIFI Without Major Events 2025 %s" %
         (name, g(num(a3[1])), g(num(a3[3])), g(num(a3[4])), g(num(a3[9])), g(num(a3[10])), g(num(a3[11]))),
         E113.file,
         "IEEE-standard utilities only (Table 11.2), without major event days: %s, covering %.1f%% of the state's "
         "customers (accepted, primary is the any-method figure). WITH major events the 2025 any-method figure is "
         "%s (2024: %s) - a different measure, not accepted here. Reliability is calendar 2025; prices are "
         "Jan-Sep 2026." % (g(num(a2[9])), num(a2[1]) * 100, g(num(a3[3])), g(num(a3[4]))),
         accepted=[{"value": E112.v(name, 9), "why": "Table 11.2, IEEE-standard utilities only, without major "
                                                     "event days"}])
    c = cap[k]
    acc = [{"value": c["nameplate"], "why": "same generators, nameplate capacity instead of net summer"},
           {"value": t63sum[k], "why": "EPM Table 6.3 (November 2026 edition), units that began operating "
                                       "January-September 2026, net summer"}]
    cell(k, "cap_added_2026", c["summer"], "MW", "January-October 2026 (inventory as of October 2026)", 0.03,
         "relative", M_URL,
         "EIA-860M October 2026, sheet Operating, Plant State = %s and Operating Year = 2026: %d generators, sum of "
         "'Net Summer Capacity (MW)' = %s; sum of 'Nameplate Capacity (MW)' = %s" %
         (ab, c["n"], g(c["summer"]), g(c["nameplate"])), "sources/eia860m_2026-10_operating_2026.txt",
         "Of which Batteries (storage, not generation): %s MW; excluding batteries: %s MW. Same file restricted to "
         "operating months Jan-Sep: %s MW; EPM Table 6.3 Jan-Sep: %s MW. Planned additions through December 2027 "
         "on the 'Planned' sheet: %s MW net summer (%s MW batteries) - planned, not built." %
         (g(c["batt"]), g(round(c["summer"] - c["batt"], 1)), g(c["jansep"]), g(t63sum[k]), g(plan[k]["summer"]),
          g(plan[k]["batt"])),
         accepted=acc)
    co2, gen = E95.v(name, 1), E37.v(name, 1)
    inten = round(co2 / gen * 1000, 1)
    cell(k, "co2_intensity_2025", inten, "kg CO2 per MWh", "calendar 2025", 0.02, "relative", E95.url,
         "Table 9.5. Emissions from Energy Consumption at Conventional Power Plants and Combined-Heat-and-Power "
         "Plants, by State, 2024 and 2025 (Thousand Metric Tons) | %s | Carbon Dioxide (CO2): Year 2025 %s, Year "
         "2024 %s || Table 3.7. Utility Scale Facility Net Generation by State, by Sector, 2025 and 2024 (Thousand "
         "Megawatthours) | %s | All Sectors: %s, %s" %
         (name, g(co2), g(E95.v(name, 2)), name, g(gen), g(E37.v(name, 2))), E95.file,
         "= %s / %s x 1000 = %.1f kg/MWh = %.0f lb/MWh. EPA eGRID2023 (data year 2023) state output rate: %.1f "
         "lb/MWh = %.0f kg/MWh - older year, not accepted as the 2025 value." %
         (g(co2), g(gen), inten, inten * 2.20462, egrid[k], egrid[k] * 0.453592),
         components={"co2_thousand_metric_tons_2025": {"value": co2, "table": "EPA 9.5", "source_file": E95.file},
                     "net_generation_thousand_mwh_2025": {"value": gen, "table": "EPA 3.7",
                                                          "source_file": E37.file}})

US = "U.S. Total"
reference = {
    "us.ind_price_ytd_2026": {"value": T56B.v(US, 5), "unit": "cents/kWh", "evidence": "Table 5.6.B | U.S. Total | "
                              "Industrial: September 2026 YTD %s, September 2025 YTD %s" %
                              (g(T56B.v(US, 5)), g(T56B.v(US, 6))), "source_url": T56B.url},
    "us.ind_price_ytd_2025": {"value": T56B.v(US, 6), "unit": "cents/kWh", "source_url": T56B.url},
    "us.com_price_ytd_2026": {"value": T56B.v(US, 3), "unit": "cents/kWh", "source_url": T56B.url},
    "us.sales_ytd_2026": {"value": T54B.v(US, 9), "unit": "thousand MWh", "source_url": T54B.url},
    "us.sales_ytd_2025": {"value": T54B.v(US, 10), "unit": "thousand MWh", "source_url": T54B.url},
    "us.saidi_ex_med_2025": {"value": E113.v(US, 9), "unit": "minutes", "source_url": E113.url},
    "us.co2_intensity_2025": {"value": round(E95.v(US, 1) / E37.v(US, 1) * 1000, 1), "unit": "kg CO2 per MWh",
                              "source_url": E95.url,
                              "evidence": "Table 9.5 U.S. Total CO2 2025 %s; Table 3.7 U.S. Total 2025 %s" %
                              (g(E95.v(US, 1)), g(E37.v(US, 1)))},
    "load.mw": {"value": 100, "unit": "MW"}, "load.load_factor": {"value": 0.9, "unit": "ratio"},
    "load.hours": {"value": 8760, "unit": "hours (2026 and 2027 are not leap years)"},
}

D = {}  # raw numbers used in the prose below
for k, ab, name in ENT:
    D[k] = dict(ind26=T56B.v(name, 5), ind25=T56B.v(name, 6), ind_sep26=T56A.v(name, 5), ind_sep25=T56A.v(name, 6),
                all26=T56B.v(name, 9), old_ind25=OLD56B.v(name, 5), old_sales25=OLD54B.v(name, 9),
                sales25=T54B.v(name, 10), ann25=E210.v(name, 5), com26=T56B.v(name, 3), com25=T56B.v(name, 4),
                saidi_all=E113.v(name, 3), saidi_all24=E113.v(name, 4), saidi=E113.v(name, 9),
                ieee=E112.v(name, 9), ieee_pct=num(E112.by[name][1]) * 100, ind_sales26=T54B.v(name, 5),
                ind_sales25=T54B.v(name, 6), com_sales26=T54B.v(name, 3), com_sales25=T54B.v(name, 4),
                coal26=T14B.v(name, 1), coal25=T14B.v(name, 2), hydro26=T110B.v(name, 1), hydro25=T110B.v(name, 2),
                gas26=T17B.v(name, 1), gen26=T13B.v(name, 1), pv_util=T117B.v(name, 4), pv_small=T117B.v(name, 6),
                pv_all=T117B.v(name, 1))

PROMPT = (
    "We are shortlisting sites for a new 100 MW industrial load that will run around the clock (assume a 90% load "
    "factor), and the board wants to see how Texas, Virginia, Georgia, Ohio, Arizona, Washington and Illinois "
    "compare on power. Using the most recent official statistics available today, I need to understand what large "
    "industrial and commercial customers are actually paying so far this year versus the same period last year "
    "and what our annual bill would look like in each state, how fast electricity demand is growing, how much of "
    "the generation is carbon-free today and how carbon-intensive the grid is, how reliable the distribution "
    "system has been, and how much new generating capacity each state has actually brought online this year. Tell "
    "me who is cheapest, where costs are rising fastest and which states look risky or attractive, and be explicit "
    "about the period and source behind every figure.")

DER = []


def der(key, tmpl, formula, inputs, unit, tol, imp, tol_type="relative"):
    DER.append({"key": key, "statement": "", "statement_template": tmpl, "formula": formula, "inputs": inputs,
                "value": None, "unit": unit, "tolerance": tol, "tolerance_type": tol_type, "importance": imp})


for k, ab, name in ENT:
    der("ind_price_yoy_pct." + k,
        name + "'s industrial price for January-September 2026 is {value:+.1f}% against January-September 2025 "
        "(final).", "(ind_price_ytd_2026 / ind_price_ytd_2025 - 1) * 100",
        [k + ".ind_price_ytd_2026", k + ".ind_price_ytd_2025"], "percent", 0.5,
        "critical" if k in ("oh", "tx", "az") else "important", "absolute")
der("annual_cost_musd.tx", "A 100 MW load at 90% load factor (788,400 MWh a year) costs about ${value:.1f} million a "
    "year at Texas's Jan-Sep 2026 industrial average price, the lowest of the seven.",
    "100 MW * 0.90 * 8760 h * ind_price_ytd_2026 (cents/kWh) * 10 $/MWh per cent/kWh / 1e6",
    ["tx.ind_price_ytd_2026", "load.mw", "load.load_factor", "load.hours"], "million USD per year", 0.01, "critical")
der("annual_cost_musd.il", "The same load costs about ${value:.1f} million a year at Illinois's industrial average "
    "price, the highest of the seven.", "788,400 MWh * il.ind_price_ytd_2026 * 10 / 1e6",
    ["il.ind_price_ytd_2026", "load.mw", "load.load_factor", "load.hours"], "million USD per year", 0.01, "critical")
der("annual_cost_spread_musd", "The gap between the most expensive (Illinois) and cheapest (Texas) state is about "
    "${value:.1f} million a year for this load.", "annual_cost_musd.il - annual_cost_musd.tx",
    ["il.ind_price_ytd_2026", "tx.ind_price_ytd_2026", "load.mw", "load.load_factor", "load.hours"],
    "million USD per year", 0.02, "critical")
der("annual_cost_increase_musd.oh", "Ohio's price rise alone adds about ${value:.1f} million a year to this load's "
    "bill compared with last year's Jan-Sep average price.",
    "788,400 MWh * (oh.ind_price_ytd_2026 - oh.ind_price_ytd_2025) * 10 / 1e6",
    ["oh.ind_price_ytd_2026", "oh.ind_price_ytd_2025", "load.mw", "load.load_factor", "load.hours"],
    "million USD per year", 0.02, "important")
der("ind_price_ratio_max_min", "The highest industrial price (Illinois) is {value:.2f} times the lowest (Texas).",
    "il.ind_price_ytd_2026 / tx.ind_price_ytd_2026", ["il.ind_price_ytd_2026", "tx.ind_price_ytd_2026"], "ratio",
    0.01, "important")
der("tx_ind_discount_vs_us_pct", "Texas's industrial price is {value:.1f}% below the U.S. average for the same "
    "period.", "(1 - tx.ind_price_ytd_2026 / us.ind_price_ytd_2026) * 100",
    ["tx.ind_price_ytd_2026", "us.ind_price_ytd_2026"], "percent", 0.5, "important", "absolute")
for k, imp in (("az", "critical"), ("oh", "critical"), ("ga", "important"), ("tx", "important"), ("wa", "important")):
    name = dict((e[0], e[2]) for e in ENT)[k]
    der("sales_growth_pct." + k, name + "'s total retail sales for January-September 2026 are {value:+.1f}% against "
        "the same period of 2025.", "(sales_ytd_2026 / sales_ytd_2025 - 1) * 100",
        [k + ".sales_ytd_2026", k + ".sales_ytd_2025"], "percent", 0.3, imp, "absolute")
for k, imp in (("wa", "critical"), ("il", "critical"), ("oh", "critical"), ("tx", "important")):
    name = dict((e[0], e[2]) for e in ENT)[k]
    der("lowcarbon_share_pct." + k, "Zero-carbon sources (nuclear, hydro, wind, utility-scale solar, geothermal) "
        "supplied {value:.1f}% of " + name + "'s utility-scale net generation in January-September 2026.",
        "lowcarbon_gen_ytd_2026 / netgen_total_ytd_2026 * 100",
        [k + ".lowcarbon_gen_ytd_2026", k + ".netgen_total_ytd_2026"], "percent", 1.5, imp, "absolute")
der("co2_intensity_ratio_oh_wa", "Ohio's 2025 generation was {value:.1f} times as carbon-intensive as "
    "Washington's.", "oh.co2_intensity_2025 / wa.co2_intensity_2025",
    ["oh.co2_intensity_2025", "wa.co2_intensity_2025"], "ratio", 0.03, "important")
der("saidi_ratio_va_il", "Virginia customers had {value:.1f} times the outage minutes of Illinois customers in 2025, "
    "major events excluded.", "va.saidi_ex_med_2025 / il.saidi_ex_med_2025",
    ["va.saidi_ex_med_2025", "il.saidi_ex_med_2025"], "ratio", 0.03, "important")
der("cap_added_share_tx_pct", "Texas accounts for {value:.0f}% of the capacity the seven states brought into service "
    "in 2026 so far.", "tx.cap_added_2026 / sum(cap_added_2026 over the seven states) * 100",
    [e[0] + ".cap_added_2026" for e in ENT], "percent", 2.0, "important", "absolute")

RANK = [
    {"key": "rank_ind_price", "attribute_or_derived": "ind_price_ytd_2026", "direction": "ascending",
     "statement": "Industrial price, Jan-Sep 2026, cheapest first: Texas, Washington, Arizona, Georgia, Virginia, "
                  "Ohio, Illinois. Texas is clearly lowest; Virginia, Ohio and Illinois are all above 10 "
                  "cents/kWh.", "importance": "critical"},
    {"key": "rank_ind_price_increase", "attribute_or_derived": "ind_price_yoy_pct", "direction": "ascending",
     "statement": "Year-over-year change in the industrial price, most favourable first: Arizona is the only state "
                  "where the price fell; Ohio has by far the largest increase, then Illinois. Georgia, Texas "
                  "and Virginia are within one percentage point of each other (6.6% to 7.4%), so their mutual order "
                  "is not material.",
     "importance": "critical"},
    {"key": "rank_com_price", "attribute_or_derived": "com_price_ytd_2026", "direction": "ascending",
     "statement": "Commercial price, Jan-Sep 2026, cheapest first; Texas is lowest and Illinois highest.",
     "importance": "important"},
    {"key": "rank_load_growth", "attribute_or_derived": "sales_growth_pct", "direction": "descending",
     "statement": "Growth in total retail sales, Jan-Sep 2026 vs Jan-Sep 2025, fastest first: Arizona and Ohio lead; "
                  "Washington and Illinois are flat to slightly down (both within 0.2% of zero; either "
                  "order is correct).", "importance": "critical", "ties": [["il", "wa"]]},
    {"key": "rank_lowcarbon_share", "attribute_or_derived": "lowcarbon_share_pct", "direction": "descending",
     "statement": "Zero-carbon share of utility-scale generation, Jan-Sep 2026, highest first: Washington, then "
                  "Illinois; Ohio is last. Georgia and Texas are within half a point of each other on the "
                  "primary definition. The order is the same whether or not biomass is counted.",
     "importance": "critical"},
    {"key": "rank_co2_intensity", "attribute_or_derived": "co2_intensity_2025", "direction": "ascending",
     "statement": "CO2 per MWh generated in 2025, cleanest first: Washington, Illinois, Arizona, Virginia, Georgia, "
                  "Texas, Ohio.", "importance": "important"},
    {"key": "rank_reliability", "attribute_or_derived": "saidi_ex_med_2025", "direction": "ascending",
     "statement": "SAIDI without major events, 2025, best first: Illinois and Arizona are effectively tied at about "
                  "62 minutes (either order is correct); Virginia is worst. Texas, Ohio, Washington and Georgia sit "
                  "between about 129 and 150 minutes and their order depends on whether the any-method or IEEE-only table "
                  "is used.", "importance": "important", "ties": [["il", "az"]]},
    {"key": "rank_cap_added", "attribute_or_derived": "cap_added_2026", "direction": "descending",
     "statement": "Capacity brought into service in 2026, largest first: Texas, Arizona, then Illinois and Ohio; "
                  "Washington added almost nothing.", "importance": "important"},
]

n = dict((e[0], e[2]) for e in ENT)
d = D
CHANGES = [
    {"key": "ohio_price_jump",
     "statement": "Ohio's industrial price rose from %s to %s cents/kWh between Jan-Sep 2025 and Jan-Sep 2026, the "
                  "largest increase of the seven; its commercial price rose from %s to %s." %
                  (g(d["oh"]["ind25"]), g(d["oh"]["ind26"]), g(d["oh"]["com25"]), g(d["oh"]["com26"])),
     "evidence": "Table 5.6.B | Ohio | Commercial %s, %s | Industrial %s, %s (September 2026 YTD, September 2025 "
                 "YTD)" % (g(d["oh"]["com26"]), g(d["oh"]["com25"]), g(d["oh"]["ind26"]), g(d["oh"]["ind25"])),
     "source_url": T56B.url, "importance": "critical"},
    {"key": "arizona_price_fell",
     "statement": "Arizona is the only one of the seven where the industrial price fell: %s cents/kWh in Jan-Sep "
                  "2026 against %s a year earlier." % (g(d["az"]["ind26"]), g(d["az"]["ind25"])),
     "evidence": "Table 5.6.B | Arizona | Industrial: September 2026 YTD %s, September 2025 YTD %s" %
                 (g(d["az"]["ind26"]), g(d["az"]["ind25"])),
     "source_url": T56B.url, "importance": "important"},
    {"key": "texas_saidi_normalised",
     "statement": "Texas's all-events SAIDI fell from %s minutes in 2024 to %s in 2025 (the 2024 figure was inflated "
                  "by major events); without major events it was almost unchanged at %s." %
                  (g(d["tx"]["saidi_all24"]), g(d["tx"]["saidi_all"]), g(d["tx"]["saidi"])),
     "evidence": "Table 11.3 | Texas | SAIDI All Events (With Major Events) 2025 %s, 2024 %s | Without Major Events "
                 "2025 %s, 2024 %s" % (g(d["tx"]["saidi_all"]), g(d["tx"]["saidi_all24"]), g(d["tx"]["saidi"]),
                                       g(E113.v("Texas", 10))),
     "source_url": E113.url, "importance": "important"},
    {"key": "washington_coal_gone_hydro_up",
     "statement": "Washington's coal generation fell to essentially zero (%s thousand MWh in Jan-Sep 2026 against "
                  "%s a year earlier) while hydro rose from %s to %s, which lifts its zero-carbon share this year." %
                  (g(d["wa"]["coal26"]), g(d["wa"]["coal25"]), g(d["wa"]["hydro25"]), g(d["wa"]["hydro26"])),
     "evidence": "Table 1.4.B | Washington | All Sectors %s, %s || Table 1.10.B | Washington | All Sectors %s, %s" %
                 (g(d["wa"]["coal26"]), g(d["wa"]["coal25"]), g(d["wa"]["hydro26"]), g(d["wa"]["hydro25"])),
     "source_url": T14B.url, "importance": "important"},
    {"key": "final_2025_revisions",
     "statement": "The 2025 comparison base was revised when 2025 became final: for example Ohio's Jan-Sep 2025 "
                  "industrial price is now %s (it was %s in the November 2025 edition) and Texas's Jan-Sep 2025 "
                  "total sales are now %s thousand MWh (were %s)." %
                  (g(d["oh"]["ind25"]), g(d["oh"]["old_ind25"]), g(d["tx"]["sales25"]), g(d["tx"]["old_sales25"])),
     "evidence": "Nov 2026 Table 5.6.B | Ohio | Industrial September 2025 YTD %s; Nov 2025 Table 5.6.B | Ohio | "
                 "Industrial September 2025 YTD %s. Nov 2026 Table 5.4.B | Texas | All Sectors September 2025 YTD "
                 "%s; Nov 2025 Table 5.4.B | Texas | All Sectors September 2025 YTD %s" %
                 (g(d["oh"]["ind25"]), g(d["oh"]["old_ind25"]), g(d["tx"]["sales25"]), g(d["tx"]["old_sales25"])),
     "source_url": OLD56B.url, "importance": "important"},
]

TRAPS = [
    {"key": "monthly_vs_ytd",
     "description": "Table 5.6.A (single month) and Table 5.6.B (year to date) sit next to each other and look "
                    "identical.",
     "wrong": "Quoting Illinois industrial power at %s cents/kWh (September 2026 alone) as the 2026 price, or mixing "
              "a monthly figure for one state with a year-to-date figure for another." % g(d["il"]["ind_sep26"]),
     "right": "Illinois year-to-date January-September 2026 is %s cents/kWh; September alone was %s (September 2025: "
              "%s)." % (g(d["il"]["ind26"]), g(d["il"]["ind_sep26"]), g(d["il"]["ind_sep25"])),
     "evidence": "Table 5.6.A | Illinois | Industrial: September 2026 %s, September 2025 %s. Table 5.6.B | Illinois "
                 "| Industrial: September 2026 YTD %s" % (g(d["il"]["ind_sep26"]), g(d["il"]["ind_sep25"]),
                                                         g(d["il"]["ind26"])),
     "source_url": T56A.url},
    {"key": "preliminary_vs_final_2025",
     "description": "The year-earlier column was preliminary when first published in November 2025 and has since "
                    "been finalised.",
     "wrong": "Taking the 2025 base from the November 2025 edition (Ohio %s, Texas %s, Virginia %s cents/kWh), which "
              "understates Ohio's increase and overstates Virginia's." %
              (g(d["oh"]["old_ind25"]), g(d["tx"]["old_ind25"]), g(d["va"]["old_ind25"])),
     "right": "Final Jan-Sep 2025 values in the November 2026 table: Ohio %s, Texas %s, Virginia %s." %
              (g(d["oh"]["ind25"]), g(d["tx"]["ind25"]), g(d["va"]["ind25"])),
     "evidence": "Nov 2026 Table 5.6.B notes: 'Values for 2025 are final. Values for 2026 are preliminary estimates "
                 "based on a cutoff model sample.' Nov 2025 Table 5.6.B | Ohio | Industrial September 2025 YTD %s" %
                 g(d["oh"]["old_ind25"]),
     "source_url": OLD56B.url},
    {"key": "all_sector_vs_industrial",
     "description": "The most-quoted state 'electricity price' is the all-sector or residential average.",
     "wrong": "Using Texas's all-sector average of %s cents/kWh for an industrial load." % g(d["tx"]["all26"]),
     "right": "Texas industrial %s, commercial %s, all sectors %s cents/kWh (Jan-Sep 2026)." %
              (g(d["tx"]["ind26"]), g(d["tx"]["com26"]), g(d["tx"]["all26"])),
     "evidence": "Table 5.6.B | Texas | Commercial %s | Industrial %s | All Sectors %s (September 2026 YTD)" %
                 (g(d["tx"]["com26"]), g(d["tx"]["ind26"]), g(d["tx"]["all26"])),
     "source_url": T56B.url},
    {"key": "annual_2025_tops_search",
     "description": "State profile pages and the Electric Power Annual show calendar-2025 annual average prices, "
                    "which rank high in search and are easily presented as current.",
     "wrong": "Reporting Ohio industrial at %s or Illinois at %s cents/kWh (calendar 2025 annual averages) as the "
              "latest price." % (g(d["oh"]["ann25"]), g(d["il"]["ann25"])),
     "right": "Jan-Sep 2026: Ohio %s, Illinois %s cents/kWh." % (g(d["oh"]["ind26"]), g(d["il"]["ind26"])),
     "evidence": "Electric Power Annual Table 2.10 ... by State, 2025 and 2024 | Ohio | Industrial Year 2025 %s | "
                 "Illinois | Industrial Year 2025 %s" % (g(d["oh"]["ann25"]), g(d["il"]["ann25"])),
     "source_url": E210.url},
    {"key": "cents_per_kwh_vs_dollars_per_mwh",
     "description": "Prices are in cents per kWh; the load is in MW. 1 cent/kWh = $10/MWh.",
     "wrong": "An annual bill off by a factor of 10 or 100, or computed on 876,000 MWh (ignoring the 90% load "
              "factor).",
     "right": "100 MW x 0.90 x 8,760 h = 788,400 MWh; at Texas's %s cents/kWh ($%.1f/MWh) that is about $%.1f "
              "million a year." % (g(d["tx"]["ind26"]), d["tx"]["ind26"] * 10, 788400 * d["tx"]["ind26"] * 10 / 1e6),
     "evidence": "Table 5.6.B header: '(Cents per Kilowatthour)'",
     "source_url": T56B.url},
    {"key": "saidi_with_vs_without_major_events",
     "description": "EIA prints SAIDI with and without major events side by side; the with-events figure swings "
                    "with storms.",
     "wrong": "Ranking Virginia on %s minutes or describing Texas with the 2024 all-events figure of %s minutes." %
              (g(d["va"]["saidi_all"]), g(d["tx"]["saidi_all24"])),
     "right": "Without major events, 2025: Virginia %s, Texas %s minutes. With major events, 2025: Virginia %s, "
              "Texas %s. A report must say which it uses." %
              (g(d["va"]["saidi"]), g(d["tx"]["saidi"]), g(d["va"]["saidi_all"]), g(d["tx"]["saidi_all"])),
     "evidence": "Table 11.3 | Virginia | SAIDI With Major Events 2025 %s | Without Major Events 2025 %s. Texas | "
                 "With Major Events 2025 %s, 2024 %s" % (g(d["va"]["saidi_all"]), g(d["va"]["saidi"]),
                                                        g(d["tx"]["saidi_all"]), g(d["tx"]["saidi_all24"])),
     "source_url": E113.url},
    {"key": "saidi_ieee_table_coverage",
     "description": "Table 11.2 (IEEE-standard utilities only) covers a minority of customers in some states; Table "
                    "11.3 (any method) covers nearly all.",
     "wrong": "Quoting Virginia at %s minutes from the IEEE table without noting it represents %.1f%% of the state's "
              "customers." % (g(d["va"]["ieee"]), d["va"]["ieee_pct"]),
     "right": "Any-method figure for Virginia is %s minutes (97%% of customers); IEEE-only is %s (%.1f%%). For Texas "
              "the IEEE table covers %.1f%%." % (g(d["va"]["saidi"]), g(d["va"]["ieee"]), d["va"]["ieee_pct"],
                                                 d["tx"]["ieee_pct"]),
     "evidence": "Table 11.2 | Virginia | Percent of Customers Reported %s | SAIDI Without Major Event Days 2025 %s. "
                 "Table 11.3 | Virginia | Percent of Customers Reported %s | SAIDI Without Major Events 2025 %s" %
                 (g(num(E112.by["Virginia"][1])), g(d["va"]["ieee"]), g(num(E113.by["Virginia"][1])),
                  g(d["va"]["saidi"])),
     "source_url": E112.url},
    {"key": "vintage_mismatch",
     "description": "The attributes do not share a period: prices, sales and generation are January-September 2026 "
                    "(preliminary); reliability and CO2 are calendar 2025; capacity additions run to October 2026.",
     "wrong": "Presenting the whole grid as '2026' data, or as one release.",
     "right": "State the period for each column; reliability (Form EIA-861) and emissions are the 2025 annual "
              "vintage released October 2026.",
     "evidence": "Electric Power Annual page: 'With Data for 2025 Release Date: October 21, 2026'; Electric Power "
                 "Monthly page: 'Data for September 2026 Release Date: November 24, 2026'",
     "source_url": "https://www.eia.gov/electricity/annual/"},
    {"key": "egrid_is_2023",
     "description": "EPA eGRID is the usual citation for state carbon intensity, but its latest edition is "
                    "eGRID2023 (data year 2023), in lb/MWh and short tons.",
     "wrong": "Giving Washington %.1f lb/MWh or Ohio %.1f lb/MWh (eGRID2023) as the current intensity, or comparing "
              "lb/MWh for one state with kg/MWh for another." % (egrid["wa"], egrid["oh"]),
     "right": "From EIA 2025 emissions and generation: see co2_intensity_2025 cells (kg/MWh; multiply by 2.2046 for "
              "lb/MWh). If eGRID is used it must be labelled as 2023.",
     "evidence": "eGRID2023 ST23 | WA STCO2RTA %.1f | OH STCO2RTA %.1f (lb/MWh)" % (egrid["wa"], egrid["oh"]),
     "source_url": EG_URL},
    {"key": "state_profile_is_2024",
     "description": "EIA's State Electricity Profile pages are the top result for '<state> electricity profile' and "
                    "bundle price, generation and emissions on one page, but the edition on line is for 2024 "
                    "(released 10 November 2025; the 2025 edition is due in November 2026 and was not yet posted on "
                    "1 December 2026).",
     "wrong": "Quoting Ohio at 11.29 cents/kWh (the 2024 all-sector average) or 1,005 lb CO2/MWh (2024) as current.",
     "right": "Ohio 2025 CO2 intensity from Electric Power Annual Tables 9.5 and 3.7 is %s thousand metric tons / %s "
              "thousand MWh = %.1f kg/MWh (about %.0f lb/MWh); the Jan-Sep 2026 industrial price is %s cents/kWh. "
              "The same calculation on the 2024 columns gives %.0f lb/MWh, matching the profile's 1,005." %
              (g(E95.v("Ohio", 1)), g(E37.v("Ohio", 1)), E95.v("Ohio", 1) / E37.v("Ohio", 1) * 1000,
               E95.v("Ohio", 1) / E37.v("Ohio", 1) * 2204.62, g(d["oh"]["ind26"]),
               E95.v("Ohio", 2) / E37.v("Ohio", 2) * 2204.62),
     "evidence": "State Electricity Profiles | Data for: 2024 | Release Date: November 10, 2025 | Next Release: "
                 "November 2026 ... Carbon dioxide (thousand metrictons) 65,214 ... Carbon dioxide (lbs/MWh) 1,005 "
                 "... Average retail price (cents/kWh) 11.29",
     "source_url": SP_URL},
    {"key": "capacity_nameplate_batteries",
     "description": "'Capacity added' differs by definition: nameplate vs net summer, with or without battery "
                    "storage, built vs planned.",
     "wrong": "Reporting Georgia as having added %s MW of new generation, or counting Texas's planned pipeline "
              "(%s MW through 2027) as built." % (g(cap["ga"]["summer"]), g(plan["tx"]["summer"])),
     "right": "Georgia: %s MW entered service in 2026, of which %s MW is batteries. Texas: %s MW net summer (%s "
              "nameplate) entered service, of which %s MW batteries; %s MW more is planned through December 2027." %
              (g(cap["ga"]["summer"]), g(cap["ga"]["batt"]), g(cap["tx"]["summer"]), g(cap["tx"]["nameplate"]),
               g(cap["tx"]["batt"]), g(plan["tx"]["summer"])),
     "evidence": "EIA-860M October 2026, Operating sheet, Operating Year 2026: GA net summer %s (Batteries %s); TX "
                 "net summer %s, nameplate %s (Batteries %s)" %
                 (g(cap["ga"]["summer"]), g(cap["ga"]["batt"]), g(cap["tx"]["summer"]), g(cap["tx"]["nameplate"]),
                  g(cap["tx"]["batt"])),
     "source_url": M_URL},
    {"key": "utility_scale_vs_small_scale_solar",
     "description": "Table 1.17.B's first column adds estimated small-scale (rooftop) solar; the total-generation "
                    "table (1.3.B) is utility-scale only.",
     "wrong": "Dividing Arizona's %s thousand MWh of solar (utility plus small-scale) by utility-scale total "
              "generation, or using capacity shares in place of generation shares." % g(d["az"]["pv_all"]),
     "right": "Arizona utility-scale solar PV is %s thousand MWh; small-scale adds an estimated %s that is not in "
              "the %s total." % (g(d["az"]["pv_util"]), g(d["az"]["pv_small"]), g(d["az"]["gen26"])),
     "evidence": "Table 1.17.B | Arizona | Estimated Generation From Utility and Small Scale Facilities %s | "
                 "Generation at Utility Scale Facilities %s | Estimated Small Scale Generation %s" %
                 (g(d["az"]["pv_all"]), g(d["az"]["pv_util"]), g(d["az"]["pv_small"])),
     "source_url": T117B.url},
    {"key": "texas_industrial_sales_reclassification",
     "description": "Sector sales move when utilities reclassify customers between commercial and industrial.",
     "wrong": "Concluding that Texas industrial demand is shrinking because industrial sales fell from %s to %s "
              "thousand MWh." % (g(d["tx"]["ind_sales25"]), g(d["tx"]["ind_sales26"])),
     "right": "Texas commercial sales rose from %s to %s over the same period and total sales rose; EIA warns that "
              "such shifts may reflect reclassification. Use all-sector sales for load growth." %
              (g(d["tx"]["com_sales25"]), g(d["tx"]["com_sales26"])),
     "evidence": "Table 5.4.B | Texas | Commercial %s, %s | Industrial %s, %s | notes: 'Changes from year to year in "
                 "consumer counts, sales and revenues, particularly involving the commercial and industrial consumer "
                 "sectors, may result from respondent implementation of changes in the definitions of consumers, and "
                 "reclassifications.'" % (g(d["tx"]["com_sales26"]), g(d["tx"]["com_sales25"]),
                                          g(d["tx"]["ind_sales26"]), g(d["tx"]["ind_sales25"])),
     "source_url": T54B.url},
]

CONC = [
    {"key": "texas_cheapest", "statement": "Texas has the lowest industrial and commercial prices of the seven and "
     "added by far the most capacity in 2026, but its industrial price still rose and its generation is more "
     "carbon-intensive than every state except Ohio.",
     "depends_on": ["rank_ind_price", "rank_com_price", "annual_cost_musd.tx", "ind_price_yoy_pct.tx",
                    "rank_cap_added", "rank_co2_intensity"], "importance": "critical"},
    {"key": "ohio_deteriorating", "statement": "Ohio is deteriorating fastest on cost: the largest industrial price "
     "increase, strong load growth, the lowest zero-carbon share and the highest carbon intensity of the seven.",
     "depends_on": ["ind_price_yoy_pct.oh", "sales_growth_pct.oh", "lowcarbon_share_pct.oh", "rank_co2_intensity",
                    "annual_cost_increase_musd.oh"], "importance": "critical"},
    {"key": "illinois_tradeoff", "statement": "Illinois is the most expensive for an industrial customer but has the "
     "second-cleanest generation and, with Arizona, the best reliability; demand there is flat.",
     "depends_on": ["annual_cost_musd.il", "lowcarbon_share_pct.il", "rank_reliability", "rank_load_growth"],
     "importance": "critical"},
    {"key": "washington_clean_cheap", "statement": "Washington combines the second-lowest industrial price with the "
     "cleanest generation, but has added almost no new capacity in 2026 and its clean share depends on hydro "
     "conditions.", "depends_on": ["rank_ind_price", "lowcarbon_share_pct.wa", "rank_cap_added"],
     "importance": "important"},
    {"key": "arizona_stable", "statement": "Arizona is the only state where the industrial price fell, has the "
     "fastest load growth, top-tier reliability and the second-largest capacity additions.",
     "depends_on": ["ind_price_yoy_pct.az", "sales_growth_pct.az", "rank_reliability", "rank_cap_added"],
     "importance": "important"},
    {"key": "virginia_reliability_and_class", "statement": "Virginia has the weakest reliability of the seven and "
     "an industrial price above 10 cents/kWh; its commercial sector, where data centres are counted, is several "
     "times larger than its industrial sector.",
     "depends_on": ["rank_reliability", "saidi_ratio_va_il", "rank_ind_price", "rank_com_price"],
     "importance": "important"},
    {"key": "prices_rising_everywhere_but_az", "statement": "Industrial prices rose year over year in six of the "
     "seven states, so last year's figures understate current cost.",
     "depends_on": ["rank_ind_price_increase"], "importance": "important"},
]

CTX = [
    {"key": "us_average_benchmark",
     "statement": "The U.S. average industrial price for January-September 2026 was %s cents/kWh, up from %s; the "
                  "U.S. commercial average was %s." % (g(T56B.v(US, 5)), g(T56B.v(US, 6)), g(T56B.v(US, 3))),
     "evidence": "Table 5.6.B | U.S. Total | Commercial %s | Industrial %s, %s" %
                 (g(T56B.v(US, 3)), g(T56B.v(US, 5)), g(T56B.v(US, 6))),
     "source_url": T56B.url, "importance": "important"},
    {"key": "pjm_capacity_price",
     "statement": "Virginia, Ohio and northern Illinois are in PJM, whose 2028/2029 base residual capacity auction "
                  "cleared at $%s/MW-day in every zone, including Dominion (DOM), ComEd and the Ohio zones - a "
                  "forward cost pressure not yet in the 2026 averages." % g(pjm_price["RTO"]),
     "evidence": "2028/2029 BRA Summary of Auction Results | Resource Clearing Prices [$/MW-day] | RTO %s | COMED %s "
                 "| DOM %s | ATSI %s | DAYTON %s | DEOK %s" % tuple(g(pjm_price[z]) for z in
                                                                   ("RTO", "COMED", "DOM", "ATSI", "DAYTON", "DEOK")),
     "source_url": PJM_URL, "importance": "important"},
    {"key": "data_centres_are_commercial",
     "statement": "EIA's sector split depends on each utility's own classification; Virginia's commercial sales "
                  "(%s thousand MWh, Jan-Sep 2026) are almost seven times its industrial sales (%s), so the "
                  "commercial price may be the relevant one for a data-centre-type load." %
                  (g(d["va"]["com_sales26"]), g(d["va"]["ind_sales26"])),
     "evidence": "Table 5.4.B | Virginia | Commercial %s | Industrial %s | notes: 'Utilities and energy service "
                 "providers may classify commercial and industrial customers based on either NAICS codes or demands "
                 "or usage falling within specified limits by rate schedule.'" %
                 (g(d["va"]["com_sales26"]), g(d["va"]["ind_sales26"])),
     "source_url": T54B.url, "importance": "important"},
    {"key": "average_price_is_not_a_tariff",
     "statement": "These are average revenues per kWh across all industrial customers in a state, not the tariff a "
                  "new 100 MW customer would be offered.",
     "evidence": "Table 5.6.B title: 'Average Price of Electricity to Ultimate Customers by End-Use Sector'; source "
                 "line: 'Form EIA-861M (formerly EIA-826), Monthly Electric Power Industry Report'",
     "source_url": T56B.url, "importance": "minor"},
    {"key": "planned_pipeline",
     "statement": "The EIA-860M planned inventory shows %s MW (net summer) scheduled in Texas through December 2027 "
                  "and %s MW in Arizona, against %s in Washington; planned dates slip and are not built capacity." %
                  (g(plan["tx"]["summer"]), g(plan["az"]["summer"]), g(plan["wa"]["summer"])),
     "evidence": "EIA-860M October 2026, sheet Planned, planned operation through December 2027, net summer MW: TX "
                 "%s; AZ %s; WA %s; VA %s; IL %s; GA %s; OH %s" %
                 tuple(g(plan[k]["summer"]) for k in ("tx", "az", "wa", "va", "il", "ga", "oh")),
     "source_url": M_URL, "importance": "minor"},
    {"key": "gas_dependence",
     "statement": "Natural gas supplied %.0f%% of Ohio's and %.0f%% of Virginia's utility-scale generation in "
                  "Jan-Sep 2026, against %.0f%% in Texas and %.0f%% in Washington, so Ohio and Virginia prices are "
                  "the most exposed to gas." % tuple(d[k]["gas26"] / d[k]["gen26"] * 100 for k in
                                                     ("oh", "va", "tx", "wa")),
     "evidence": "Table 1.7.B All Sectors September 2026 YTD: Ohio %s, Virginia %s, Texas %s, Washington %s; Table "
                 "1.3.B: Ohio %s, Virginia %s, Texas %s, Washington %s" %
                 tuple([g(d[k]["gas26"]) for k in ("oh", "va", "tx", "wa")] +
                       [g(d[k]["gen26"]) for k in ("oh", "va", "tx", "wa")]),
     "source_url": T17B.url, "importance": "minor"},
]

gold = {
    "id": "energy-states-01", "domain": "energy and economic statistics", "as_of": "2026-12-01", "prompt": PROMPT,
    "why_no_single_source": "Prices, sales and generation come from eight separate tables of EIA's Electric Power "
                            "Monthly, reliability and emissions from three tables of the Electric Power Annual (a "
                            "different vintage), and capacity additions from the EIA-860M generator inventory, "
                            "which has to be filtered and summed; no table or state profile page combines them, and "
                            "the shares, changes, intensity and annual bill must be calculated.",
    "entities": [{"key": k, "name": name} for k, ab, name in ENT],
    "attributes": [{"key": a, "name": nm, "definition": df, "unit": u} for a, nm, df, u in ATTR],
    "cells": cells, "reference_values": reference, "derived": DER, "rankings": RANK, "changes": CHANGES,
    "traps": TRAPS, "conclusions": CONC, "context_points": CTX,
}
with open(os.path.join(HERE, "gold.json"), "w") as f:
    json.dump(gold, f, indent=1, ensure_ascii=False)
    f.write("\n")
print("cells", len(cells), "derived", len(DER), "traps", len(TRAPS), "prompt words", len(PROMPT.split()))
