# energy-states-01 — electricity in seven US states for a 100 MW site decision

## The task in plain words

A company is choosing a state for a new 100 MW round-the-clock load. The research product is asked to compare
Texas, Virginia, Georgia, Ohio, Arizona, Washington and Illinois on what industrial and commercial customers pay
this year against last year, the annual bill, demand growth, how clean and how carbon-intensive generation is,
distribution reliability, and how much capacity was actually built this year. The prompt is in `gold.json`.

The grid is 7 states x 10 attributes = 70 cells. As of 1 December 2026 the latest official data are:

| Attribute | Period | Source |
|---|---|---|
| Industrial price 2026, industrial price 2025, commercial price 2026 | Jan–Sep (year to date) | EIA Electric Power Monthly (EPM) Table 5.6.B, edition released 24 Nov 2026 |
| Total retail sales 2026 and 2025 | Jan–Sep | EPM Table 5.4.B |
| Utility-scale net generation | Jan–Sep 2026 | EPM Table 1.3.B |
| Zero-carbon generation (nuclear + hydro + wind + utility solar + geothermal) | Jan–Sep 2026 | EPM Tables 1.9.B, 1.10.B, 1.14.B, 1.17.B, 1.18.B, 1.16.B (summed) |
| SAIDI without major events | calendar 2025 | EIA Electric Power Annual (EPA) Table 11.3, released 21 Oct 2026 (Form EIA-861) |
| Capacity that entered service in 2026 | Jan–Oct 2026 | EIA-860M October 2026 inventory, released 24 Nov 2026 (filtered and summed) |
| CO2 intensity | calendar 2025 | EPA Table 9.5 emissions divided by Table 3.7 generation (computed) |

The periods differ on purpose: a good report says so.

## How the gold was built

1. Every file was downloaded on 2026-12-01 with a generic client name and read row by row. Nothing was typed from
   memory. `build_gold.py` parses the workbooks, checks the column headers it depends on (asserts), writes the
   cells with their evidence rows, and writes `sources/*.txt` (line 1 URL, line 2 date read, then the table title,
   header rows, the rows for the seven states and U.S. Total, and the footnotes).
2. `compute.py` (standard library) recomputes the two composite attributes from their components and fills every
   derived figure, every derived statement and every ranking. `python3 -I compute.py --check` confirms the stored
   file matches the recomputation.
3. The per-table URLs recorded in the cells were fetched separately and compared with the tables inside the
   downloaded zip files; all 20 were identical.
4. The downloaded workbooks (about 45 MB) are not kept in this folder. To rebuild, download the files listed at
   the top of `build_gold.py` into a directory and run `python3 -I build_gold.py <dir>` then `python3 -I compute.py`.

Fields beyond the brief's schema: `tolerance_type` (absolute or relative) on cells and derived figures;
`components` on the two composite attributes; `reference_values` (U.S. averages and the load assumptions used by
the derived figures); `statement_template` on derived figures; `values`, `direction`, `ties` and
`order_with_first_accepted_alternative` on rankings.

Evidence strings give the table title, the row label and the values as the table displays them. Excel stores some
values with floating-point noise (10.22 is stored as 10.220000000000001); the displayed value is shown.

## Cells and judgements I am least sure of

All 70 cells are marked verified: each value was read from the official file. The uncertainty is in definitions,
not in transcription.

1. **Zero-carbon generation (7 cells).** The prompt says "carbon-free"; a product may count biomass, or add
   estimated small-scale solar to numerator and denominator. The biomass variant is in `accepted` (it moves Georgia
   by 3 points and Virginia by 3 points; the ranking is unchanged). The small-scale-solar variant is not in
   `accepted`; it would move Arizona by about 2 points. A grader should accept a clearly stated alternative
   definition if the arithmetic is right.
2. **Capacity added in 2026 (7 cells).** Primary = net summer MW of all generators with Operating Year 2026 in the
   October 2026 EIA-860M file, batteries included. Accepted: nameplate, and EPM Table 6.3 (January–September).
   A product that excludes batteries gets much lower numbers for Texas (7,385 MW), Georgia (82 MW) and Arizona
   (3,573 MW); those are in each cell's `note` but not in `accepted`. Arizona's Table 6.3 total (4,910 MW) is 300 MW
   below the 860M January–September total (5,210 MW) because of late-reported units. The 860M file is revised every
   month.
3. **SAIDI (7 cells).** Primary = Table 11.3 "any method", accepted = Table 11.2 IEEE only. For Virginia the two
   differ a lot (177.0 vs 249.6 minutes) because the IEEE table covers 30.6% of customers. The ranking statement is
   written so that both tables satisfy it. State figures are EIA's own aggregation in the Electric Power Annual;
   I did not re-aggregate the utility-level EIA-861 reliability file.
4. **CO2 intensity (7 cells).** EIA does not print a 2025 state rate; the value is Table 9.5 CO2 divided by Table
   3.7 generation. Table 9.5 includes emissions attributed to useful thermal output at combined-heat-and-power
   plants, so the rate is slightly above a pure electricity rate. Check: the same calculation on the 2024 columns
   gives 1,007 lb/MWh for Ohio against 1,005 printed in EIA's 2024 state profile. Tolerance is 2% relative; a
   product citing eGRID2023 or the 2024 state profile has the wrong year and should not be marked correct on the
   value, though labelling the year correctly deserves partial credit.
5. **Which period is "this year".** The gold uses year-to-date January–September 2026, the latest EPM on
   1 December 2026. September alone (Table 5.6.A) is not accepted. After 23 December 2026 the latest is
   January–October and every price, sales and generation cell changes.
6. **PJM context point.** The clearing price ($325/MW-day in every zone) is read from PJM's 2028/2029 results
   workbook. I could not read the PDF report (no PDF tool here) and did not verify the auction date; the workbook's
   metadata shows it was last modified on 2026-07-14.
7. **Year-earlier price cells.** The gold takes the final 2025 values printed in the November 2026 table. The
   preliminary values in the November 2025 edition differ (Ohio 8.27 vs 8.16, Texas 6.50 vs 6.34, Virginia 9.13 vs
   9.36) and are treated as a trap, not as accepted.

## Does any single page hold most of the grid?

No. EIA's State Electricity Profile pages come closest (price, generation, emissions rate on one page per state)
but the edition on line is for 2024, gives only the all-sector price, and has no reliability, no 2026 data and no
capacity additions. The Electric Power Monthly spreads the 2026 attributes over eight tables, the Electric Power
Annual holds reliability and emissions in three more, and capacity additions need the generator inventory to be
filtered and summed. No entity or attribute had to be changed for this reason.

## What makes the task stale

| Date | Event | Effect |
|---|---|---|
| 23 Dec 2026 | Next Electric Power Monthly (data for October 2026) and next EIA-860M (November 2026) | All price, sales, generation and capacity cells move to a later period; rebuild |
| November–December 2026 (announced "November 2026", not yet posted on 1 Dec) | EIA State Electricity Profiles for 2025 | The "state profile is 2024" trap changes; the profile will then print a 2025 CO2 rate that should match the computed cells closely |
| About late February 2027 | EPM with data for December 2026 | Full-year 2026 replaces year to date |
| August 2027 / October 2027 | EIA-861 early release / Electric Power Annual with 2026 data | SAIDI and CO2 cells move to 2026; 2026 monthly values become final |
| Unknown | EPA eGRID2024 | The eGRID trap changes year |
