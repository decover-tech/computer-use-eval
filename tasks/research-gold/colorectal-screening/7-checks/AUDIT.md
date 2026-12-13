# Gold audit: colorectal-screening

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> fixed version sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/colorectal-screening/audit/{gold.json,QUESTION.txt,map.json,GOLD.md}
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv), 4-facts/agreed.json and queue.json; single.json used only for leads. Every cited gid (T, C, F, R, U, reader tasks, map.json) resolves to a document that exists in 3-pack/evidence. Later documents searched for changes: CY2027 PFS final rule (FR 9 Nov 2026) and fact sheet (4 Nov 2026), CY2027 PFS proposed rule (16 Jul 2026), CY2027 OPPS proposed rule (7 Jul 2026), eCFR 42 CFR 410.37 (7 and 9 Dec 2026) and Part 410 Subpart I (7 Dec 2026), NCD 210.3 transmittals R13921NCD/R13921CP and MM14581 (27 Aug 2026), NCA decision memo (8 Jun 2026), USPSTF November 2026 meeting agenda and meetings page, USPSTF Recommendations in Progress, 45 CFR 147.130 (9 Dec 2026), US Code subpart II (current through 2 Dec 2026), Fifth Circuit remand (26 Aug 2025), Guardant 10-Q (30 Sep 2026), SimpleScreen PMA (24 Jul 2026), Colorectal Cancer Early Detection Act (S. 5287, introduced 6 Aug 2026), SCREESCO (Feb 2026).

## Items checked

| Bucket | Checked |
|---|---|
| T | 63 |
| N | 2 |
| C | 6 |
| F | 8 |
| R | 5 |
| U | 4 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **99** |

Question: checked for leakage and for scoring coverage; unchanged.

## Confirmed errors (fixed)

1. **C6** said that employer plans must cover screening without cost sharing for patients "aged 45 and over". The ACA rule (A717) reaches only USPSTF A/B ratings: 45-49 is B (A656) and 50-75 is A (A567). For 76-85 the USPSTF rating is C (A657), so plans do not have to cover it. An answer that correctly said "45 to 75" could have been marked down. Fix: the conclusion now says 45 to 75 and states that 76-85 (grade C) is not mandated. A657 was added to the premises and the step was reworded.
2. **C4 and reader task 3** said a Medicare patient pays nothing for the follow-on colonoscopy after a positive stool or blood test. The CY2023 PFS final rule (doc d92a102a238b9695ffe9, Federal Register 18 Nov 2022) says that when the follow-on colonoscopy includes removal of tissue, the phased coinsurance applies: 15% in 2023-2026, 10% in 2027-2029, 0% from 2030. A099 itself says only "for most beneficiaries". Polypectomy at follow-on colonoscopy is common, so a correct answer would have contradicted the gold. Fix: C4 now reads "nor (unless tissue is removed) for the follow-on colonoscopy", and its step cites A099 and the 10% rate. Reader task 3 now adds "unless a polyp is removed (then 10% coinsurance in 2027)", with Q0863 added to its `from`. A map.json depends_on entry (Q0911 -> Q0863) records the CY2023 source. No model extracted this sentence (see extraction misses).
3. **C1 / part A**: the question asks for each body's position at 76-85, and C1 asserts that all three bodies screen regularly through 75 and individualise at 76-85. No gold point scored the Multi-Society Task Force's 50-75 or 76-85 positions, and C1's premises lacked them. Fix: added **T64** (A755, 3of3: MSTF strongly recommends screening at 50-75) and **T65** (Q1235, 2of3: MSTF individualises at 76-85; quote read in context on doc df874e3b5aaf5fd18f58). Both were added to C1's premises.
4. **Part D unscored ask**: part D asks how often Medicare covers each test, and the final table asks for the Medicare row of each test. The Medicare interval for screening colonoscopy had no gold point, while FOBT (T57), CTC (T55) and biomarker tests (T38) had one. Fix: added **T66** (A867, 3of3: payment after at least 119 months since the last screening colonoscopy, 42 CFR 410.37 as of 9 Dec 2026).

Error rate: 4 / 99 = 4.0%.

IDs: existing IDs are unchanged. The new items are T64, T65 (listed after T09) and T66 (listed after T57).

## Verified as current and correct (highlights)

- USPSTF 2021 is still current. Recommendations in Progress lists no colorectal topic; the 20 Nov 2026 meeting held only an SME presentation (N1, U3 hold; N1 still NEEDS a hand check of the live site).
- ACS May 2026 position: 45-75; 76-85 talk with provider; no screening over 85 or with life expectancy under 10 years. Intervals are FIT yearly, mt-sDNA and mt-sRNA every 3 years, colonoscopy every 10 years. Blood tests should be recommended only to people who decline or do not complete preferred tests.
- NCD 210.3 reconsideration: effective 8 Jun 2026 (implementation 4 Jan 2027). Covered once every 3 years at ages 45-85 for asymptomatic, average-risk patients. Performance criteria are >=90%/>=87% or >=79%/>=90%, plus post-approval study and CLIA conditions. ColoSense (0421U) is payable from 8 Jun 2026; deductible and coinsurance are waived.
- 42 CFR 410.37(k) as of 9 Dec 2026: the complete-screening follow-on colonoscopy applies to stool and blood tests only. CTC follow-up stays diagnostic (CY2025 OPPS final rule, 27 Nov 2024). The CY2027 PFS final rule in the pack makes no change to CRC screening, so R2, R5 and T56 hold.
- 42 CFR 410.152(l)(5): 90% / 10% coinsurance for 410.37(j) services in 2027-2029, restated in the CY2027 OPPS proposed rule (F6 and T52 hold).
- Kennedy v. Braidwood (27 Jun 2025) is not disturbed by later events. The Fifth Circuit remand of 26 Aug 2025 concerns only ACIP/HRSA, and 42 U.S.C. 300gg-13 (current through 2 Dec 2026) and 45 CFR 147.130 (9 Dec 2026) are unchanged.
- Trial figures checked in context: NordICC (RR 0.82; deaths 0.90, CI 0.64-1.16; 42.0% participation), the Spanish FIT-vs-colonoscopy trial, SCREESCO (IRR 1.08, diagnostic phase), BLUE-C (93.9/67.3; 43.4/23.3), ECLIPSE (83.1%, APL 13.2%) and PREEMPT (79.2%, APL 12.5%).

## Doubtful (not changed)

- **U1** (SimpleScreen Medicare payment unsettled): R13921CP names Cologuard, Cologuard Plus, Shield and ColoSense. It also says contractors allow "All FDA market authorized non-invasive biomarker tests that meet the coverage criteria specified in NCD 210.3 (effective 06/08/2026)". On that reading, coverage could already reach SimpleScreen if it meets the criteria, though the instructions name no code for it. A U marks no side wrong, so U1 is kept. Its wording "name ... not SimpleScreen" is accurate but incomplete.
- **T51** (Q0794) repeats the MLN wording "follow-on screening colonoscopy (with no patient cost-sharing)" without the tissue-removal exception. This is accurate to the source and is a T, so it penalises nothing. It is kept, and the exception now sits in C4.
- **T43** says Shield is payable "for services from 1 April 2025". R13921CP gives Shield coverage effective 26 Jul 2024, with code 0537U effective 1 Apr 2025. This makes no difference for 2027.
- **T28** "first blood test approved by the FDA for primary CRC screening" is the manufacturer's 10-Q claim. Epi proColon (2016) was approved for people who had not completed other screening (map.json contradicts entry). It is kept because the question asks about primary screening of average-risk adults.
- **Shield vs NCD criteria**: ECLIPSE specificity is 89.6% (A404), below Criteria 2's 90%. CMS nonetheless lists Shield (0537U) as covered, probably on FDA-label figures. The gold only states that CMS pays for Shield, which is correct.
- **Question part D** wording "after an abnormal result on any non-colonoscopy screening test" hints that the answer differs by test (CTC). The reader would ask this anyway, so it is mild and kept.
- **T26** (SCREESCO) reports the short diagnostic phase (median 4.8 years), in which a lack of incidence reduction is expected. The statement is accurate. It is kept as important; minor would also be defensible.

## Extraction misses (no model extracted; not added)

- d92a102a238b9695ffe9 (CY2023 PFS final rule): a follow-on screening colonoscopy that includes removal of tissue is subject to the phased coinsurance (15% 2023-2026, 10% 2027-2029, 0% from 2030).
- 2e8940c612aac81a492f (R13921CP): contractors allow "All FDA market authorized non-invasive biomarker tests that meet the coverage criteria specified in NCD 210.3"; Shield coverage effective 7/26/24 (code effective 4/1/25).
- 2e8940c612aac81a492f: anesthesia with a screening colonoscopy (00812) has coinsurance and deductible waived; when the colonoscopy becomes diagnostic (00811) only the deductible is waived.

## Validation

`~/.cueval/venv/bin/python method/checkgold.py colorectal-screening` reports T 66 (23 of them 2of3), N 2, C 6, F 8, R 5, U 4. There are no quote fails, no unknown gids and 0 duplicate ids, and the grader check passes. The version was bumped to sample-2. GOLD.md was regenerated from gold.json in the same layout, and map.json gained one depends_on entry. QUESTION.txt is unchanged.
