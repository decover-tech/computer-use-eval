# Audit: data-centre-electricity gold (sample-1 -> sample-2)

- Date: 2026-12-11 (gold as_of 2026-12-08)
- Auditor: independent model audit (Claude), not a human
- Method: every item re-checked against the frozen pack (3-pack/evidence, index.csv, 4-facts agreed/queue). Searched for later documents by key names, numbers and docket ids (GS-5, ER26-3515, IRAS, CRU/2025236, PUC Projects 58317/58481/59142, Governor directive, EIA-872, rating scheme, 2024/1364, 2023/1791). No 1-links/*.txt or runs/ files opened; no web, no paid scripts.
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/data-centre-electricity/audit/ (gold.json, QUESTION.txt, map.json)

## Items checked

| Bucket | Checked |
|---|---|
| T | 54 |
| N | 2 |
| C | 6 |
| F | 7 |
| R | 3 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| Total | 86 (plus the question text) |

## Confirmed errors (fixed)

1. **T44 (and C5, reader_task 5): a draft rule stated as settled.** The gold said large loads "must execute the standard interconnection agreement before the load can energise". The source is the PUC's SB 6 status filing (Project 58317 item 69, 22 Sept 2026). It lists "Rulemaking to Adopt a Standard Large Load Interconnection Agreement" as **DRAFTING RULE**, with a proposal for publication expected in October 2026, and the agreement "will be required". Nothing later in the pack shows it adopted; ERCOT's 4 Nov 2026 filing (Project 59142) does not mention it. Fix: T44 now says the rule is still being drafted and the agreement will be required once it is adopted. The C5 conclusion and step and the reader_task 5 answer were reworded to match. Added **U4**: what the agreement will require and when it will be adopted.
2. **T29: one valid basis marked as the only answer.** T29 gave only SEAI's 22.5% of all electricity demand in 2025. The CSO's release (published 7 July 2026; the evidence header wrongly says 2025) gives 23% of total metered electricity consumption in 2025 (Q2077). Both figures are correct, on different bases. Fix: T29's statement now accepts either figure.
3. **N1: a Q fact contradicts the absence claim.** N1 said EU-level data-centre requirements are "still limited to public information and reporting to the European database". It took this from the IEA 4E EDNA report (June 2026). But Directive (EU) 2023/1791 Art. 26(6) also requires data centres above 1 MW total rated energy input to use waste heat unless that is not technically or economically feasible (Q0604, Q1676; Q0602 adds a cost-benefit analysis). Fix: N1 is narrowed to "no EU minimum energy-performance standard is in force yet; the Commission is consulting, with a proposal planned for Q2 2027". map.json gains a `contradicts` entry A0545 -> Q0604.
4. **F5: a false-trap wording that could penalise a true statement.** F5 read "Google's data centres run on 100% carbon-free or renewable electricity". Google truly reports that 100% of its electricity is procured from renewable sources on an annual matching basis (Environmental Report 2026 table; A0073). So "100% renewable" in the annual-match sense is not false. Fix: F5 now reads "already run on 100% carbon-free electricity around the clock (every hour)". Its origin notes that the annual match is true. The refutation is still A1030 (65% hourly CFE).

Confirmed errors: 4 distinct defects, affecting 6 items (T44, C5, reader_task 5, T29, N1, F5).
**Error rate: 6 / 86 = 7.0%** of items checked (4 / 86 = 4.7% counting distinct defects).

Other edits: version bumped to sample-2. Added U4. map.json gains a `contradicts` entry (A0545/Q0604) and a `depends_on` entry (A1200 -> A0564). GOLD.md was updated to match. checkgold: no quote fails, no unknown gids, 0 duplicate ids, grader ok.

## Verified as current and supported (selected)

- IEA: Key Questions on Energy and AI (press release 16 Apr 2026) is the latest IEA vintage in the pack. It gives 485 TWh today, 1.5% in 2025 and a doubling by 2030. WEO 2026 (19 Nov 2026) is in the pack only as an overview without data-centre figures.
- LBNL 2025 Update (June 2026): 192 TWh / 4.7% in 2024; 649 TWh, 11.8%, 9.5-15.3% in 2030; it cites the IEA US figure at about 430 TWh. Arithmetic in C1 checked: 430/192 = 2.24 and 649/192 = 3.38.
- Google 42,415,800 MWh, hourly CFE 65% and PUE 1.09; Meta 24,523,035 MWh and PUE 1.08; Microsoft PUE 1.17 (FY25); AWS PUE 1.14. C2 growth checked: +38% and +36%.
- Nature Sustainability (16 Nov 2026): 403 US hyperscale data centres, May 2024 to April 2025; 68-99 TWh, central 82 TWh, 1.8%.
- CRU/2025236 terms. EirGrid's May 2026 suite: 50-100 MW per site on 220 kV at Galway, Limerick and Cork; mid-2030s for 220 kV substations with planned works; "figures may potentially be larger", so C3's "not assured" is the right strength.
- GS-5 is confirmed by the SCC status report (30 Oct 2026) and the Dominion IRP update (15 Oct 2026): effective 1 Jan 2027, 14-year term, 85%/60% minimum demand charges, exit fee equal to the unexpired minimums.
- HEUF: Va. Code § 15.2-2209.5 as updated in 2026 is mandatory ("shall require"); the 2025 version had been made a local option.
- FERC ER26-3515 (9 Oct 2026) accepted only the Large Load definition and Registry and rejected IRAS. PJM's page still says "Pending" on 8 Dec 2026, which the F7 origin records.
- Texas: SB 6 sets a fee of at least $100,000; ERCOT Large Load is 75 MW or more; the Governor's audit directive is dated 3 Aug 2026; ERCOT's 4 Nov 2026 update shows the verification still running, with a report due 10 Dec 2026, so U2 stands.
- EU: 2024/1364 applies at 500 kW or more. The rating-scheme delegated act was adopted on 21 Sept 2026 and is subject to 2-month scrutiny; no entry-into-force document is in the pack, so U3 stands. EIA-872 was only proposed in the Federal Register on 27 Nov 2026 (N2 still needs a hand check).

## Doubtful (not changed)

- **T30**: the NLR source says "> 25 MW". The GS-5 criteria are 25 MW or more **and** a load factor of 75% or more. The scenario's 85% load factor makes the answer determinate, and a fuller answer still satisfies T30.
- **F7**: rests on FERC's rejection of IRAS. The pack has no document after 9 Oct 2026 showing a PJM rehearing request or refiling. If PJM sought rehearing, "awaiting FERC" would be arguable. Kept.
- **U2**: ERCOT now has dated milestones (verification report 10 Dec 2026; good-cause exceptions at the 17 Dec 2026 open meeting). These are not an end date for the pause, so U2 is kept.
- **Part B unscored sub-asks**: Microsoft publishes data-centre electricity only by location (Table 15, FY25; no fleet total). AWS publishes no data-centre-only electricity figure in the pack. The gold scores electricity only for Google and Meta. An N for these absences would need a hand check.
- **Question (B) wording** "independent peer-reviewed research ... for all US hyperscale data centres together" points closely at a single study. This is mild leakage; left as is because it is facet 5.
- **T28**: CSO evidence header date "07 July 2025" is wrong; the release itself says 07 July 2026. This is metadata only.

## Extraction-supported points the gold omits (listed, not added)

- Q1911: judicial review proceedings against CRU/2025236 were under way when DCCOPP v3 was published. This is a candidate unsettled point for the Cork row.
- A0879 / Q1512: Irish transmission customers pay 50% of the least-cost connection method. Q1516: generation or storage must cover 100% of MIC after derating. Q1912: dispatchable units must be new and additional.
- Q0602 / Q0604: EED cost-benefit analysis and waste-heat use for new data centres above 1 MW. These apply to the Cork campus.
- Dominion collateral of about $1.5 million/MW (Dominion IRP update, Oct 2026; IEA table). Whether a model extracted it was not checked.
- ERCOT Batch Zero / PGRR145 batch-study process for large loads (ERCOT 4 Nov 2026). Whether a model extracted it was not checked.

## Question

Unchanged.
