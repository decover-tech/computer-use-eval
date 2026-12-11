# Audit: weight-loss-medicines gold (sample-1 -> sample-2)

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold as_of: 2026-12-07
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/weight-loss-medicines/audit/ (gold.json, QUESTION.txt, map.json)
- Method: every item checked against the frozen pack only (3-pack/evidence, agreed.json, queue.json). For each cited fact the quote was read in context, and the pack was searched for later documents (Wegovy labels through 06/2026, Zepbound DailyMed 11/2026, Foundayo PI 11/2026, Zepbound sNDA letters S-037/S-042/S-050, CMS Bridge pages and the 21 Apr 2026 HPMS memo, CY2027 MA/Part D final rule, CY2027 bidding instructions, 42 USC 1395w-102 (Oct 2026), 42 CFR 423.100 (Dec 2026), IPAY 2028 negotiated-price release (23 Nov 2026), 503B bulks notices (May/Jun 2026), Fifth Circuit 25-10600 / 25-10758, FDA retatrutide remand letter (Oct 2026), EMA Wegovy-tablet assessment, FDA 218316 clinical review).

## Items checked

| Bucket | Checked |
|---|---|
| T | 59 |
| N | 3 |
| C | 6 |
| F | 10 |
| R | 5 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 6 |
| **Total** | **98** |

The question was also checked (leakage, every part scored, nothing scored that is not asked). Unchanged.

## Confirmed errors (2)

1. **T15 (part B): pooled range presented as the main trial result.** The statement said Foundayo-treated participants lost "around 5% to 11%" after 72 weeks. In context, the EMA news item (16 Oct 2026, doc 54586ced640f0bf13baa) gives that range across two studies, one of them in adults with type 2 diabetes. Part B asks for each medicine's main placebo-controlled trial. Read as the main trial, the 5% lower bound is wrong, and an answer quoting Trial 1 (no diabetes) from the US label would look inconsistent with it. **Fix:** the statement now says the range spans both 72-week trials (one without and one with type 2 diabetes) and gives placebo at about 2% to 2.5%. The quote, gid and id are unchanged. A map.json "absent" note records that no agreed or queue fact gives Trial 1 alone.
2. **Part A answer key was missing Saxenda.** Part A asks which GLP-1-based medicines are approved in the US for long-term weight management. The gold scored Wegovy (injection and tablets), Zepbound and Foundayo, but not Saxenda (liraglutide). Saxenda is still approved and marketed: the FDA notice of 13 Jan 2026 (doc 0d037ce943f4afd61a3e) names it, and the Saxenda label was revised 02/2026 with its IFU updated 06/2026. A complete list must include it. **Fix:** added **T60** (part A, important, A0103, 3of3): "Saxenda, Wegovy, and Zepbound are each approved for weight reduction in persons with obesity or overweight." Saxenda's 3 mg maintenance dose is not scored: it appears only in a 2016 paper (A0332), so it is listed under extraction misses.

**Error rate: 2 / 98 = 2.0%**

## Checked and found current and supported (highlights)

- Bridge extension to 31 Dec 2027 and the BALANCE Part D delay (HPMS memo, 21 Apr 2026). No later document in the pack changes either.
- Bridge criteria, exclusions, products and pack types, the $50 copay, and the TrOOP/deductible and LIS rules: consistent across the June 2026 prescriber sheet, the Part D plan and provider FAQs, Medicare.gov and the June 2026 sponsor FAQ.
- The statutory exclusion still stands (42 USC 1395w-102 as of Oct 2026). The 23 Nov 2026 negotiated-price release covers 2028 prices and does not affect Wegovy's IPAY-2027 price ($385.63, effective 1 Jan 2027).
- Q0099 MACE routing: the provider FAQ is explicit, so Mr D has one answer given the scenario ("mainly to lower his risk").
- Labels: the current Zepbound label (DailyMed 11/2026) still lists only weight and OSA indications, and its contraception advice (4 weeks) is unchanged. The current Foundayo PI (11/2026) keeps 30-day contraception advice, the simvastatin 20 mg limit and the 17.2 mg maximum, and adds NAION. The Wegovy 06/2026 label keeps 2.4 mg as the usual maintenance dose with up to 7.2 mg, and the tablets at 25 mg carry the MACE indication. SI/B warnings have been removed.
- Compounding: both Fifth Circuit opinions say "we affirm". The 503B bulks-list decision is still only a proposal in the pack.
- Scenario arithmetic: Ms A BMI 37 >= 35. Mr B AHI 34 > 15 (moderate-to-severe), so he is excluded from the Bridge. Mrs C BMI 32 has no qualifying condition. Mr D BMI 29 >= 27 with a prior MI, overweight and established CVD, so the MACE indication applies.

## Doubtful (not changed)

- **U2 / C4 wording.** "Whether Wegovy tablets lower CV events ... has not been tested in an outcome trial" is literally true for Wegovy tablets in obesity (A0783). However, the FDA clinical review (doc 13658a73b658a9939581) bases the tablet MACE indication on exposure-response extrapolation that uses SOUL and PIONEER 6, which are outcome trials of oral semaglutide 14 mg in type 2 diabetes. An answer that cites SOUL is correct. U2 marks no side wrong, so I made no change. A future pass could add that nuance if a SOUL fact is extracted.
- **Reader task 5 / C5: "No" on compounded products.** This is correct for copies, which is what the shortage basis allowed. However, 503A compounding of a version that is not "essentially a copy" (a prescriber-documented clinically significant difference) is outside the shortage question. No F penalises that nuance, so I left it.
- **U3 relevance.** The 503B bulks-list decision concerns outsourcing facilities. The scenario's pharmacy is a 503A pharmacy filling individual prescriptions, so U3 does not change the reader's answer. It is harmless as a U, so I kept it.
- **T59** does not name the guideline. It is the 2025 Canadian (CMAJ) adult obesity pharmacotherapy guideline, which counts as an "international guideline" under part E. The statement is accurate.
- **C2 premise Q1418.** The AHI > 15 definition comes from the BALANCE State Medicaid RFA, a different programme. The conclusion does not depend on it, because Q2732 (AASM >= 15) and any standard grading put AHI 34 at moderate-to-severe.
- **Mrs C's cost.** The gold says she pays the "full price". The pack also has TrumpRx/manufacturer cash prices (White House fact sheet, 5 Feb 2026). These are not Medicare and are not scored. An answer that cites them is not penalised.

## Extraction misses (in the evidence, no agreed or queue fact)

- Foundayo US PI (a9512944945af73e47b6, section 14): Trial 1 (NCT05869903) weight-loss results in adults without diabetes.
- Saxenda US label (f7f6a1b3c589f9269c94): 3 mg once-daily maintenance dose.
- Fifth Circuit 25-10600 and 25-10758: "we AFFIRM" and "not arbitrary or capricious" (one model only).
- Zepbound multiple-dose single-patient vial (S-037 letter, d102992fbe52eb375f8d) and Wegovy FlexTouch multi-dose pen (label 06/2026). The Bridge prescriber sheet excludes all Zepbound vials ("Zepbound vials are NOT covered"), but T47/F4 name only single-dose vials and pens.
- Oral semaglutide SOUL MACE result and its use in the US Wegovy-tablet MACE indication (13658a73b658a9939581).

## Files changed

- 6-question/gold.json: T15 statement reworded, T60 added, version sample-1 -> sample-2. No ids renumbered.
- 6-question/GOLD.md: header version, T15 row, T60 row.
- 5-map/map.json: one "absent" note added (T15 basis; Saxenda dose).
- 6-question/QUESTION.txt: unchanged.
- Validation (checkgold.py): T 60, N 3, C 6, F 10, R 5, U 3; 0 quote fails, 0 unknown gids, 0 duplicate ids, grader ok.
