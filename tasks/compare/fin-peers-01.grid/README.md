# fin-peers-01 — US airlines, September 2026 quarter (grid task)

## The task in plain words
A credit analyst asks how seven US-listed passenger airlines (Delta, United, American, Southwest, Alaska Air,
JetBlue, Frontier) did in the quarter ended 30 September 2026, using SEC filings rather than press-release
"adjusted" numbers: growth, GAAP operating and net profit, load factor, year-to-date cash generation and capex,
cash and debt, who improved or deteriorated versus the September 2025 quarter, and which two look strongest /
most stretched. The answer is a 7 x 10 grid (70 cells), 25 scalar derived figures plus a per-airline derived
table, 11 rankings, 14 traps.

All seven have calendar fiscal years, so there is no fiscal-quarter offset. 10-Q filing dates (EDGAR submissions
API): DAL 2026-10-09, UAL 2026-10-21, AAL 2026-10-22, LUV 2026-10-22, JBLU 2026-10-26, ULCC 2026-10-28,
ALK 2026-11-06.

## How the gold was built
1. Filing list and dates from `https://data.sec.gov/submissions/CIK##########.json`.
2. Raw XBRL facts from `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json` (generic client name, no
   personal details). `extract_xbrl.py` wrote `sources/<ticker>-xbrl-companyfacts.txt` (it expects the JSON
   downloads in a local `dl/` folder; they are not kept here).
3. `www.sec.gov/Archives` refused a scripted download with a generic client name ("Undeclared Automated Tool").
   The 10-Q and 8-K documents were therefore read through the session's web-fetch tool, which returns the page as
   table rows, not raw HTML. Those rows are kept in `sources/<ticker>-10q-q3-2026.txt` and
   `sources/<ticker>-8k-earnings-release-q3-2026.txt` (written by `build_sources.py`). They are faithful to what
   the tool returned but are NOT byte-for-byte copies of the filing.
4. `build_gold.py` enters each cell and aborts unless the number matches the raw XBRL fact for the same period
   and accession. 62 of 70 cells carry an exact XBRL fact in `evidence`. The 8 that do not: the seven load
   factors (not in XBRL) and Frontier's unrestricted cash (text only).
5. `compute.py` (stdlib) checks component sums and recomputes every derived value, table and ranking.
   Rebuild: `python3 build_sources.py && python3 build_gold.py && python3 compute.py`.

Independent cross-checks that came out exact: Delta Q3 operating cash flow by subtraction (5,740 − 4,027 = 1,713)
equals the release; Alaska 149 likewise; Alaska's lease-adjusted net debt (5,288) equals its own "adjusted net
debt"; American's (27,987) plus pensions (92) equals its release net debt (28,079).

## Extra keys beyond the brief's schema
`aux_cells` (inputs used only for derived figures: prior-year net income and load factor, nine-month revenue,
first-half operating cash flow, operating lease liabilities, fuel price, Delta refinery sales), `derived_table`
(16 derived values per airline), `tolerance_type` (relative/absolute), `components` (parts summed into a cell),
`accepted[].label`, `rankings[].values`.

## Cells I am least sure of
- `load_factor_q3_2026` for DAL, UAL, AAL, LUV: taken from the Item 2.02 8-K earnings release (Exhibit 99.1),
  because the fetch tool's copy of each 10-Q stopped before the MD&A statistics table. Company-issued and filed
  with the SEC, but not re-read in the 10-Q itself. ALK, JBLU, ULCC are from the 10-Q MD&A.
- `dal.load_factor_q3_2026`: Delta prints a whole-number 86%; computed RPM/ASM is 85.9%. Tolerance widened to 0.6.
- `ulcc.liquidity_sep30_2026` = 958 (unrestricted) comes from MD&A text as relayed by the tool; the balance sheet
  shows 976 including 18 restricted (976 accepted).
- `jblu.liquidity_sep30_2026` = 1,509 uses current investment securities only; 1,626 (with 117 long-term) accepted.
- `capex_9m_2026` for JBLU (575 vs 624 with pre-delivery deposits) and ULCC (35; deposits were a net inflow of
  156): the peers' lines embed deposits, so strict comparability is not achievable; primary = the line as labelled.
- `ual.debt_sep30_2026` includes "other financial liabilities" that United does not split out on the balance sheet.
- Non-GAAP figures in `accepted` and in traps (adjusted operating income / net income, liquidity, Delta refinery
  sales 2,601) come from the releases or note text via the fetch tool and have no XBRL check.
- Trap `prior_year_coverage_in_search` rests on one search run on 2026-12-01; rankings in search change.
- Delta's quarter fuel-hedge loss and several narrative reasons were relayed ambiguously by the tool and were
  left out of the gold on purpose.

## What makes the task stale
- Each company's Form 10-K for fiscal 2026 (Q4 and full year), expected late January to mid-February 2027
  (Q4 earnings releases from about 8 January 2027 for Delta). After that the September quarter is no longer the
  latest period and nine-month cash flows are superseded by full-year figures.
- Any 10-Q/A or recast: the Q3 2027 10-Qs (October 2027) may reclassify these 2026 comparatives, as Southwest did
  to its 2025 capex this year.
- A merger or delisting among the seven.
