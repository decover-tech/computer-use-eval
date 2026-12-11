# Audit: hypertension-guidelines gold (sample-1 -> sample-2)

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- As-of date checked against: 2026-12-08
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/hypertension-guidelines/audit/{gold.json,QUESTION.txt,map.json}
- Method: each cited fact's quote was read in its surrounding text in 3-pack/evidence; every pack document dated 2025-2026 was listed by date and the later ones were read for changes (AHA/ACC corrections of 10 Nov 2025 and the Johns Hopkins listing of the correction; NICE QS28 update information of Oct 2026; NICE NG136 visual summary 'Last updated October 2026'; NICE project page GID-NG10663 of 13 Jul 2026; NG136 history page; ESH 2025 MASTERplan update; 2026 ISH guideline full text; the Nov 2026 AHA OPTIMAL-DIABETES and OPTIMAL-Stroke releases; the Nov 2026 J Hypertens comparative review). Validation used checkgold.py.

## Items checked

| Bucket | Checked |
|---|---|
| T | 80 |
| N | 2 |
| C | 6 |
| F | 11 |
| R | 5 |
| U | 2 |
| reader_tasks | 7 |
| deliverable_spec | 5 |
| question (leakage, scoring coverage) | 1 |
| **Total** | **119** |

Currency findings: none of the later documents changes a gold position. The AHA/ACC corrections (Circulation, 10 Nov 2025) only fix the 'What is new' table row and the aprocitentan text. NICE's October 2026 visual summary and QS28 update keep clinic <140/90 and home <135/85 under 80, and <150/90 and <145/85 at 80 and over. The ESH 2025 MASTERplan update is a slide set with no new thresholds. No 2026 ACC/AHA, ESC hypertension, ESH or WHO guideline is in the pack.

## Confirmed errors (5)

1. **T19 (A516), wrong as worded and contradicts T15/T21.** The statement said the ESH and ESC "set the antihypertensive treatment threshold at ≥140/90". The 2024 ESC guideline also starts drugs at ≥130/80 in high-risk people with elevated BP (Q0309, J Clin Med 21 Jan 2026, doc 27a6133d66172a853597). The ESH treats high-normal BP in people at very high risk (same doc, Q0306 context). The source (Rev Cardiovasc Med, 24 Dec 2025) calls 140/90 "the classic" threshold. Fix: the statement now says the general (classic) threshold is ≥140/90, with lower thresholds only for selected higher-risk people. Quote and gid unchanged.
2. **C1, scenario wording did not fix one answer.** "A confirmed untreated blood pressure of 130–139/80–89" does not say which measurement it is, and the scenario uses both clinic and home readings. Read as a home value, 135–139/85–89 meets the NICE home/ambulatory criterion (A150) and the ESC out-of-office definition of ≥135/85 (A701, CMAJ 2025 supplementary table). The conclusion "not hypertension under NICE/ESC" would then be wrong. Fix: "clinic (office) blood pressure".
3. **Reader task 1, same defect.** "Confirmed untreated blood pressure of 135/85" is exactly the NICE/ESC home threshold. Fix: the task now says "clinic (office)", and the answer says "140/90 office threshold" for the ESH.
4. **Reader task 4, the second member's blood pressure was not given.** For the PREVENT 4% member, the answer "lifestyle first, then drugs if still ≥130/80 after 3–6 months" is right only below 140/90. At ≥140/90, drugs start at once (A655). Fix: the task now gives the same average of 134/84 mmHg.
5. **Part C was asked but not scored: the WHO diagnostic threshold.** The question asks for "the current WHO ... positions on the diagnostic threshold", but no T item scored it (A080 sat only in C1's premises). The table's WHO "start drugs" cell was also unscored. Fix: added T81 (A080, WHO news release of 23 Sep 2025: clinical hypertension is ≥140/90 on two different days; 3of3, important) and T82 (Q1430, 2of3, minor: WHO recommends drugs for existing CVD at SBP 130–139, as quoted in the CMAJ 2025 supplementary table). I read Q1430 in context: it is a verbatim WHO 2021 recommendation tabulated by Hypertension Canada.

The question text did not change. No ids were renumbered (T81 and T82 were appended). map.json needed no change. GOLD.md was regenerated.

## Doubtful (not changed)

- **T46 (A191), SPRINT all-cause mortality HR 0.73 (0.60–0.90).** This is the primary-report figure. The 2025 long-term SPRINT cohort paper (doc 0b3224638c34d4207870) gives the in-trial HR as 0.83 (0.68–1.00) (A064), and other sources give RR 0.74. An answer quoting a different valid analysis should not be marked wrong on the number. A grader should accept any in-trial estimate showing lower mortality.
- **T76 (A165), ESH starts drugs at "SBP >160" in people aged ≥80.** The secondary source says ">160". The ESH primary wording is commonly ≥160, but the ESH full text is not in the pack, so this was not verified. An answer giving "≥160" should not be penalised.
- **T41 / C2, ISH target.** The 2026 ISH guideline has two tiers: <140/90 (Essential) and <130/80 (Optimal) (doc 19c0030bb0e87b0e5512, the Q0162 context). The gold scores only the optimal tier. That is fine, but an answer giving both tiers is fully correct, and one giving "<140/90 essential" is not wrong.
- **T25 (A139), "NG136 last updated 26 February 2026".** The NG136 visual-summary resource in the pack is marked "Last updated October 2026", with targets unchanged. If a response cites the October 2026 date for the visual summary, that is not an error.
- **C4.** The harm list (symptomatic hypotension, hyperkalaemia) comes from BPROAD, a diabetes trial, but sits in the conclusion about non-diabetic and stroke populations. This was left as is because C4 is a combined harms summary.

## Extraction misses (in the evidence, no model extracted; not added)

- doc a5635c4cca22152b4bc0 (2025 AHA/ACC guideline): "Initiation of antihypertensive treatment for adults aged ≥80 years ... is recommended at ≥130/80 mm Hg when clinical judgment suggests benefits will outweigh harms and when aligned with the patient's goals of care". This is the ACC/AHA answer to part E, "when to start drugs" at 80 or over, which is currently scored only indirectly (Q1358, N2).
- doc a5635c4cca22152b4bc0: the rest of recommendation 6 (the A655 quote stops early). It reads "…and/or for selected adults with average blood pressure ≥130/80 mm Hg who have clinical cardiovascular disease, previous stroke, diabetes, chronic kidney disease, or increased 10-year predicted cardiovascular risk of ≥7.5% defined by PREVENT". This is the ACC/AHA 130/80 drug threshold for members with diabetes, which matters to this scenario.
- doc b0dd98670cc43f40c7eb (CMAJ supplementary table): the WHO recommendation to start drugs at confirmed SBP ≥140 or DBP ≥90, which sits just before Q1430 and was truncated. This is the WHO base drug-start threshold for the table.
- doc 19c0030bb0e87b0e5512 (2026 ISH): "target BP of <140/90 mmHg (Essential recommendation) or <130/80 mmHg (Optimal recommendation)", and "Individualise treatment initiation and BP targets, particularly in people aged >85 years, or younger ones with frailty…".

## Error rate

5 confirmed errors / 119 items checked = 4.2%.

Validation after the fixes (checkgold.py): quote fails [], unknown gids [], dup ids 0, grader ok; T=82 (Q-facts 18), N=2, C=6, F=11, R=5, U=2.
