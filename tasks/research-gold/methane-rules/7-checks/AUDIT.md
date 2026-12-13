# Independent audit: methane-rules

- Date: 2026-12-13 (gold as_of 2026-12-12)
- Auditor: independent model audit (Claude), not a human
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Gold version: sample-1 -> sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/methane-rules/audit/{gold.json,QUESTION.txt,map.json}
- Validation after fixes: `method/checkgold.py methane-rules` -> T 55, N 2, C 8, F 9, R 5, U 4; quote fails [], unknown gids [], dup ids 0, grader ok

## Items checked (every item, not a sample)

| Bucket | Checked |
|---|---|
| T | 56 |
| N | 2 |
| C | 8 |
| F | 9 |
| R | 5 |
| U | 4 |
| reader_tasks | 7 |
| deliverable_spec | 5 |
| question (scenario + parts) | 1 |
| **Total** | **97** |

What was checked for each item:
- Every cited A/Q id resolves, and its document is in 3-pack/evidence/ (all 70 cited ids do; no cited fact points to a dropped duplicate).
- T metadata (source, read_url, title, kind, found_by, agreement) matches index.csv and the A/Q prefix: no mismatches.
- Currency: evidence dated after each source was searched. The latest EU documents are the PE-CONS 71/26 text (2 Dec), the Council I/A item note (4 Dec) and its REV 1 ADD 1 statements (9 Dec). None records Council adoption or Official Journal publication, so U1 stands. The latest EPA items are the comment-period extension (7 Dec, to 18 Dec), the super-emitter notifier page (16 Sep 2026, still "extended until January 22, 2027"), the GHGRP interim final rule (14 Oct 2026, 10 Mar 2027) and the April 2026 OOOOb/c rule (temporary flaring and NHV only). For Canada, the equivalency registry (snapshot 31 Aug 2026) lists only the 2025 agreement, and the Implementation Agreement (15 May 2026) mentions only the agreement-in-principle. For MethaneSAT, the CEOS page is dated 7 Dec 2026. No later document overturns a gold position, apart from the scenario problems listed below.
- Support: the context of every T quote was read where the statement goes beyond the quote, for example T05/T09/T10 (amended Arts 28–29 read in full), T22 (RIA footnote: 2024-rule baseline, not the proposal), T48/T49, T50 (83% and +202% in one sentence), T51 (12 basins), T52, T54/T55 and U3 (the proposal ends subpart W reporting after RY2024, so it would reach the RY2025 report).

## Confirmed errors and fixes

1. **Question: the scenario thresholds leaked a scored figure and a test result.** "their reported methane emissions exceed 0.2% of the natural gas we send to sale" repeated the statutory production threshold that part (C) asks for ("at what rate and threshold") and that T34/C6 score, so an answer could echo it without research. "well over 25,000 tonnes" is the result of the applicable-facility test (A0393, A0689, Q1911). Both are now raw operating figures that keep the point determinate: "reports about 80,000 tonnes of CO2-equivalent a year … reported methane emissions are about 0.5% of the natural gas we send to sale." C6 `step` was updated to match. Evidence: 42 U.S.C. 7436 (ee14f8a3, 2 Dec 2026). The checks for "fair" and "rule-test" both pass now: the figures are the reader's own reported data, and the WEC answer does not depend on them for 2025/2026.
2. **Question (B), C4 and reader task 3: false premise about the older wells.** "when and how EPA's methane requirements will reach our older wells" assumed that no EPA methane requirement applies to wells drilled in 2019–2021. The pack shows that NSPS OOOOa covers sources built after 18 September 2015 (A0506, A0179), that it includes methane limits (Q0906), and that those standards remain in effect after the 2021 CRA resolution (Q1678; 65b2a743…, d85adbca 18 May 2023). C4's "requirements will reach them only through a Texas state plan" would have marked a correct "already under OOOOa" answer as contradicting the gold. Fix: (B) now reads "when and how EPA's 2024 methane rules will reach our older wells". C4 is scoped to the 2024 requirements, and its step says that earlier standards are not denied. Reader task 3 now reads "EPA's 2024 methane requirements". R4 was already scoped to the 2024 requirements and is unchanged.
3. **T18 / C3: a report deadline that the scenario does not determine.** C3 said the new wells' "initial annual reports were due by 30 November 2026". Under the December 2025 rule (010b26b1, 3 Dec 2025; restated 664b4a44, 9 Apr 2026), 30 November 2026 is only the date by which reports *otherwise due before then* must be filed. The relief targeted the first round of reports that were due in August 2025. An initial report is otherwise due 90 days after the end of the initial compliance period, which runs from startup. For wells whose construction began in 2026, whether any report fell before 30 November 2026 depends on startup dates that the scenario does not give. Fix: T18 removed (id retired, no renumbering), and the clause and premise A0524 removed from C3.
4. **T52: only one of two valid national figures was credited.** T52 scored only the +17% figure (2019–2022, TROPOMI+GOSAT; Communications Earth & Environment, 13 Oct 2026, 29ae02e1). The pack also has a 2026 TROPOMI inversion for 2019–2024 that finds US oil and gas emissions 64% above the GHGI (Q0856, ACP 26/10629, 5fccc9f4, the same paper as T50's +202% Permian figure). An answer citing that study would have been scored "absent". Fix: T52's statement now gives both figures and says either is correct when attributed to its study and period. Importance was lowered from important to minor, because part (E) asks about Reeves County and the Permian, not national totals. R5 now reads "a national-level average excess (17% or 64%)" and adds Q0856 to its facts.
5. **C8: the Reeves County figure was misread.** C8 said that "oil and gas methane" in Reeves County is about 10 times the inventory. The source (ACP 26/5961, 7f5a2a1a, 5 May 2026) says that *total* methane estimates are about 10 times the gridded EPA-GHGI, with the difference "driven by oil and gas". C8 now says "total methane in Reeves County about 10 times the gridded inventory (the gap driven by oil and gas)". It also states the national figures as "17% for 2019–2022 or 64% for 2019–2024, depending on the study" and adds Q0856 to its premises.

Error rate: **5 confirmed errors / 97 items checked = 5.2%**. Two of the errors are in the question; the other three affect three T/C items.

## Doubtful (not changed)

- **T42** (Canada's target of 75% below 2012 by 2030): this is a policy target, not a requirement of the regulations. It is arguably not necessary for part (D) under rule 2, but it is harmless and true.
- **T53** (all 26 reviewed articles found inventories underestimate by 1.2–10x): this is a general finding, not specific to the Permian or Reeves County, so it is arguably not necessary for part (E). It is minor and true.
- **T20/T21** source: the quote is the IFR regulatory text reproduced inside an EDF petition for review (court document, 31 Jul 2025). The statement is correct and matches the December 2025 final rule ("we extended the deadline for State plan submittal until January 22, 2027"). A regulatory source would be a cleaner citation.
- **C3, "in January 2027"**: the deferred OOOOb provisions apply from 22 January 2027, or on startup if that is later. For wells under construction in 2026, "January 2027" is right unless startup slips. This is acceptable as written.
- **C6, "next annual report"**: the RY2025 report (due 10 March 2027) is the next one. An answer that also notes the regular 31 March deadline for RY2026 data is not penalised by any F, so no change.

## Extraction misses / notes

- No new facts were added. The OOOOa applicability facts (A0506, A0179, Q0906, Q1678) exist in agreed/queue but are not used as T, because part (B) was reworded so it no longer asks for them.
- extraction missed: 010b26b1ef3a2a79e810 (Dec 2025 final rule): the 60.5420b(b) text saying the initial annual report is due 90 days after the end of the initial compliance period, with "no annual report … due before November 30, 2026". This is not needed after the T18 removal.

## Question: changed sentences only

- Before: "Each of our Permian facilities reports well over 25,000 tonnes of CO2-equivalent a year to EPA under its greenhouse gas reporting program, and their reported methane emissions exceed 0.2% of the natural gas we send to sale."
  After: "Each of our Permian facilities reports about 80,000 tonnes of CO2-equivalent a year to EPA under its greenhouse gas reporting program, and their reported methane emissions are about 0.5% of the natural gas we send to sale."
- (B) before: "… when and how EPA's methane requirements will reach our older wells, …"
  After: "… when and how EPA's 2024 methane rules will reach our older wells, …"

Files changed: 6-question/gold.json, QUESTION.txt and GOLD.md (regenerated). 5-map/map.json was unchanged: its +17%/+64% "contradicts" entry ("both stand") was already correct.
