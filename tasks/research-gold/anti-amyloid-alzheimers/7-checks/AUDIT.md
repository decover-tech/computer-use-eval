# Gold audit: anti-amyloid-alzheimers

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: version sample-1 (as_of 2026-12-08) -> now sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/anti-amyloid-alzheimers/audit/ (gold.json, QUESTION.txt, map.json)
- Method: frozen pack only (3-pack/evidence, index.csv, negative/ for traps, 4-facts agreed/queue/single). No 1-links/*.txt, no runs/, no web.

## Items checked

| Bucket | Checked |
|---|---|
| T | 63 |
| N | 2 |
| C | 5 |
| F | 6 |
| R | 5 |
| U | 4 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| QUESTION (leakage / scoring coverage) | 1 |
| **Total** | **97** |

Currency checks: I searched every 2026 document in the pack that mentions lecanemab or donanemab for later changes. These included the NICE project pages (pauses 29/30 Jul 2026, docs page updated 06 Aug 2026), the NICE draft guidance 3 documents (Mar 2026), the EMA CHMP minutes of 20-23 Jul 2026 (published 17 Sep 2026), the PRAC agenda of 26-29 Oct 2026, the PRAC minutes of 8-11 Jun 2026, the Leqembi EPAR procedural steps (11 Jun 2026), the BioArctic Q3 2026 report (25 Nov 2026), the ABN/RCPsych blood-biomarker guidance (Oct 2026), the SMC donanemab resubmission (Feb 2026) and the Health Canada Kisunla SBD (25 Nov 2026). None of them records a NICE outcome after the pauses, an EU decision on the lecanemab posology variation EMA/VR/0000321440, or a UK authorisation of subcutaneous or 4-weekly dosing. So T45-T50, N1, N2, U1 and U3 are still current.

## Confirmed errors (fixed)

| ID | What was wrong | Evidence (doc, date) | Fix |
|---|---|---|---|
| T30 | The donanemab ARIA-E figure (24% vs 1.9%) is from the whole TRAILBLAZER-ALZ 2 safety population, which includes APOE4 homozygotes. The gold gave it no population label and made it critical. The gold's own R5 penalises the same move for lecanemab: quoting a whole-trial figure as a licensed patient's risk. The same SMC advice gives a separate indicated-population figure (ARIA-E 21%, 170/816), so a correct answer quoting that figure would have missed a critical point. | SMC donanemab resubmission, dcee5ce765c2b2776806 (published 9 Feb 2026), lines 293-307 | Statement now names the population; importance changed from critical to important |
| T31 | Same unlabelled population problem for ARIA-H (20% vs 7.4%) | same | Statement now names the population |
| C3 | Compared donanemab's whole-population 24% with lecanemab's licensed-population 8.9% without saying the populations differ | same | Conclusion and step now say the 24% is from the whole safety population, including homozygotes |
| reader_task 4 (ARIA risk for patient 1) | Gave the donanemab 24% / 20% figures as patient 1's risk without the population | same | Answer now says these are whole-population figures that include homozygotes |
| T32 | The statement did not name a drug. The 12% / 19% / 45% figures come from a lecanemab meta-analysis, and donanemab's genotype figures are different (25% / 36% / 55% in the US label), so a judge could read a correct donanemab answer as contradicting it | PMC12988368, 57d0ad84ec7f96be394a (2026); Kisunla USPI, 96bd1b34acd4126ac289 (rev. 7/2026) | Statement now says "with lecanemab (2026 systematic review and meta-analysis)" |
| T33 | Also did not name a drug. The "almost three times" figure comes from lecanemab Study 301 core | HAS LEQEMBI opinion, 89b7277f37368b6f390e (22 Oct 2025) | Statement now says "on lecanemab in Clarity AD (Study 301 core)" |
| T58 | Stale position. It required the answer to say that NICE noted in March 2026 that an amyloid blood test "is not currently used in the UK". The later ABN/RCPsych guidance (Oct 2026) says blood tests for AD "are already becoming available in the NHS" and recommends plasma p-tau217 as the blood test of choice (Q1484, already T61). A correct current answer need not repeat the March 2026 remark, and it implies blood tests are not in NHS use. | bf12aa3ab4314bd8bbd8 (Practical Neurology, 21 Oct 2026), line 189 | Removed from T. The map entry "Q1484 replaces Q0744" is kept. Q0744 was also removed from C5's premises and from reader_task 6's "from" list |
| C5 | Said that "in the UK, NICE noted in March 2026 that a blood test was not yet in use". That is out of date as of the as-of date (see T58) | same | Replaced with: "in the UK, October 2026 professional guidance (ABN and RCPsych) recommends plasma p-tau217 as the blood test of choice but supports it only as an adjunct ..." |

Also fixed (not a scored item): 5-map/map.json had 7 entries duplicated verbatim (25 entries, 18 unique). Removed the duplicates.

Question: unchanged.

Validation after the fixes: checkgold.py shows quote fails [] / unknown gids [] / dup ids 0 / grader ok. Bucket counts: T 62 (12 of them Q facts), N 2, C 5, F 6, R 5, U 4.

## Doubtful (not changed)

- **F6 / T13 (lecanemab MRI schedule).** F6 penalises "MRI only at baseline and before the 5th, 7th and 14th infusions". The schedule with an added pre-3rd-infusion scan comes from EU and US sources (EU DHPC Oct 2025, EU SmPC, US label, G-BA, NCPE Oct 2026). The GB SmPC is not in the pack. The latest England-specific document, NICE lecanemab draft guidance 3 (9de35294e774d668d298, March 2026, around line 307), still lists "routine MRIs before starting treatment, and before the fifth, seventh and 14th infusions" (carried over from June 2025, Q0824). If the GB SmPC was not updated, F6 would penalise a correct UK answer. Needs a hand check of the GB SmPC / MHRA DHPC. If it is not updated, drop F6 and turn the point into a U.
- **T14 / T15 (donanemab MRI schedule).** Taken from the EU product information (via G-BA). The UK licence may use different titration dosing: the MHRA page describes 700 mg for the first 3 doses, while the EU uses a modified titration. The US label gives the same MRI points (before the 2nd, 3rd, 4th and 7th infusions), so a mismatch is unlikely, but the GB SmPC is not in the pack.
- **C1 / reader_task 1 / table (patient 1 = yes).** The scenario does not give baseline MRI findings (microhaemorrhages, CAA). "Yes, subject to baseline MRI" is the right answer. The gold's bare "yes" is acceptable as long as the judge does not penalise that condition.
- **R5.** Fair for lecanemab, but the gold had treated donanemab inconsistently (fixed above). The licensed-population donanemab figure (21%) cannot be added because no model extracted it (see below).
- **T32.** The meta-analysis's 12% / 19% / 45% closely mirrors the MHRA's composite "symptomatic, serious radiographic and recurrent" figures (13% / 19% / 45%, T38). It may be the same data relabelled as "ARIA incidence". The quote is accurate to its source.
- **T19.** NICE's "4-6 months" delay comes from the June 2025 news release. It is not restated in the March 2026 drafts that I checked, but nothing in the pack contradicts it.
- **C5.** "FDA-cleared plasma tests are accepted as amyloid evidence in the US" rests on the VA Criteria for Use (A0325), which is VA-specific.
- **N1, N2.** As recorded in the gold, both still need a hand check: the NICE project pages after Aug 2026, and the MHRA product information for Leqembi.

## Extraction misses (in the evidence, not extracted by two or more model families; not added)

- dcee5ce765c2b2776806 (SMC donanemab, Feb 2026): ARIA-E in 21% (170/816) of the indicated population (excluding APOE4 homozygotes), pooled TRAILBLAZER-ALZ / -ALZ 2.
- bf12aa3ab4314bd8bbd8 (ABN/RCPsych, Oct 2026): "blood tests for AD are already becoming available in the NHS and private healthcare" (single-model only). Also: in the indeterminate range, consider CSF or PET where amyloid immunotherapy is being considered (single-model only).
- 9de35294e774d668d298 (NICE lecanemab draft guidance 3, Mar 2026): the NHS pathway lists routine MRIs at baseline and before the 5th, 7th and 14th infusions. Only the June 2025 version was extracted (Q0824).
- 5b2d3559e2c935d3231b (NICE donanemab draft guidance 3, Mar 2026): company ICER about £27,000, EAG about £68,000, committee-preferred about £69,000 per QALY. The £69,000 figure is used in the C4 text but has no fact id.

## Error rate

8 confirmed item errors out of 97 items checked = **8.2%**. They come from 3 root causes: donanemab whole-population ARIA figures without a population label (T30, T31, C3, reader_task 4), no drug named on genotype-ARIA statements (T32, T33), and a stale UK blood-test position (T58, C5).
