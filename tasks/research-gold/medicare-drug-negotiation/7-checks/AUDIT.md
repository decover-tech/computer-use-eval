# Gold audit: medicare-drug-negotiation

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> fixed version sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/medicare-drug-negotiation/audit/{gold.json,QUESTION.txt,map.json}
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv; negative/ only for traps and later-status signals), 4-facts/agreed.json and queue.json. All 60 T facts cite documents that exist in 3-pack/evidence (none points to a dropped duplicate). Later documents searched for: CMS-4215-F final rule (FR 9 Nov 2026) and its timeline, CMS IPAY 2028 press release and fact sheet (23 Nov 2026), CMS deselection memo (23 Nov 2026), GLOBE final rule (FR 2 Oct 2026) and 42 CFR 513.130 (eCFR to 9 Dec 2026), uscode.house.gov (current to 2 Dec 2026), CBO Part D report (29 Jul 2026), NICA en banc filings (Oct-Nov 2026), Teva en banc response (30 Oct 2026), AbbVie filings to 17 Nov 2026, BMS Pomalyst complaint (25 Nov 2026), AstraZeneca 4th Cir. argument notice (30 Nov 2026), CMS FY2026 Financial Report, White House MFN fact sheets to Sep 2026; negative/: Bloomberg Law and Georgetown tracker (9 Dec 2026), Symaptics MFN hub (1 Dec 2026).

## Items checked

| Bucket | Checked |
|---|---|
| T | 60 |
| N | 1 |
| C | 6 |
| F | 7 |
| R | 4 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **92** |

Question: checked for leakage and scoring coverage; unchanged.

## Confirmed errors (fixed)

1. **U1** - stated that the government's en banc petition against the D.C. Circuit's Teva reviewability ruling "is pending". Two secondary pages dated 9 Dec 2026 (before as_of) show it was decided: Bloomberg Law "Teva Escapes Rehearing in Suit Over Medicare Price Negotiations" (negative/8780f00c066e7d3d827a: "The order issued Tuesday ... denies the Centers for Medicare & Medicaid Services' petition to rehear the case en banc") and the Georgetown tracker docket listing "ORDER ON PETITION FOR REHEARING EN BANC (Dec 8, 2026)" (negative/131552d0d4356e719f42). The order itself is not in the primary pack. An answer stating the denial would have contradicted the gold. Fix: U1 now says the petition was filed on 2 Oct 2026 and reported denied on 8 Dec 2026 (order not in the primary pack), keeps the AstraZeneca 4th Cir. argument (26 Jan 2027), and credits either description; map.json "absent" note for U1 updated. HAND-CHECK: medicare-drug-negotiation U1 D.C. Cir. No. 25-5425 order of 8 Dec 2026.
2. **C2** - conclusion said the ceiling "is 75% of its benchmark (average non-federal average manufacturer price, or the Part B payment amount if lower)", i.e. 75% of the lower of the two. 42 U.S.C. 1320f-3(c)(1) (doc d64807f3dcff0c65e6c0, read in context) makes the ceiling the lower of (B) the Part B payment amount and (C) 75% of the non-federal AMP benchmark. Fix: conclusion now reads "the lower of its Part B payment amount and 75% of its average non-federal average manufacturer price (not 65%)". The reader_task answer was already right.
3. **T57** - statement (Q0625) read the CMS GLOBE page as a class-level spending test ("limited to eligible therapeutic classes where annual Original Medicare spending exceeds $100 million"). The final regulation, 42 CFR 513.130(b)(3) (doc 98af53152ee604695e4d, Oct 2026) and the final rule summary (doc a65a9ee548974f815a88, FR 2 Oct 2026) apply the $100 million threshold to each drug's Original Medicare Part B allowed charges over 12 months. Fix: statement now says GLOBE drugs come from the eligible classes and are limited to drugs whose annual Original Medicare spending exceeds $100 million (same quote, which supports this reading). C6 already used the per-drug reading.

Cosmetic (not counted): T58 source/read_url carried a stray "[^165" suffix from index.csv; removed.

Error rate: 3 / 92 = 3.3%.

## Verified as current and correct (highlights)

- Part A: Pub. L. 119-21 s.71203 (4 Jul 2025) "one or more rare diseases", applies to IPAY from 1 Jan 2028, so the drug is excluded for the 1 Feb 2027 (IPAY 2029) selection. Former-orphan clock: the final rule's 42 CFR 429.125(c)(3) (FR 9 Nov 2026) starts the 7 years on the date of the first non-rare approval, so June 2027 + 7 years -> first 1 Feb selection date is 1 Feb 2035, IPAY 2037 (C1, R1, F2 correct). Pending bills (EPIC Act, ORPHAN Cures Act, Sanders/Welch floor amendments) were not enacted.
- Part B: CMS-4215-F timeline (Nov 2026) dates 1 Feb, 28 Feb, 1 Mar, 1 Jun (+30 days), 30 Sep, 31 Oct, 1 Nov, 30 Nov 2027, 1 Mar 2028, 1 Jan 2029 all match. 1320f-3(c)(4)(B)(ii) excludes agreements for IPAY before 2030 from the extended-monopoly tier, so 75% applies to a 2014 licensure.
- Part C: 10/15/13 MFPs, effective 2026/2027/2028; CMS 22% ($6bn), 44% ($12bn), 45% ($9.2bn); CBO original ~50%, revised 25-50% (midpoint 37.5%) in July 2026; no later CBO restatement in the pack.
- Part D: Teva (D.C. Cir. 18 Aug 2026) review-bar holding; AbbVie Botox vacatur 29 Oct 2026 with ongoing post-judgment filings (17 Nov 2026); cert denied in six cases 18 May 2026; NICA (5th Cir.) affirmed, mandate withheld, en banc petition still undecided in the pack; AstraZeneca 4th Cir. argument 26 Jan 2027.
- Part E: GLOBE final rule (2 Oct 2026), mandatory, first performance quarter 1 Apr 2027, ~25% of OM Part B enrollees, MFP exclusion; GUARD still proposed (CMS FY2026 Financial Report; secondary hub to 1 Dec 2026 says the final rule is still at OIRA); 26 MFN deals (31 Aug 2026) is the latest count.

## Doubtful (not changed)

- **T28 / T31** cite CBO's restatement (A1156, A1157) for what part C asks as "how much CMS says". CMS's own figures are in queue facts Q1085/Q1358 ($6bn, about 22%) and Q0309 ($12bn, about 44%). Same percentages, so no correct answer is marked wrong; the dollar amounts CMS gives are unscored for cycles 1-2 while $9.2bn is scored for cycle 3.
- **C3** ties the $1 million-a-day penalty to failing to honour the agreed price. 42 U.S.C. 1320f-6(c) (doc b17f5f4b1007ff73be88) applies it to violations of requirements under 1320f-2(a)(5) (e.g. information submission); the gold wording follows the Third Circuit's summary (A0102). Harmless to a correct answer.
- **T56** uses CMS's web-page class list (oncology, rheumatology, immunology, ophthalmology, endocrinology); the regulation lists USP DC categories (antigout, antineoplastics, blood products and modifiers, CNS agents, immunological agents, metabolic bone disease agents, ophthalmic agents). The scenario point (an RA biologic is covered as an immunological agent) is unaffected.
- **F7** says no court can review how CMS "defines or applies" the exclusions. Under Teva the application to a specific drug stays barred, so the "applies" half alone is close to true; the statement as a whole (bars any review) is false, and the trap is unlikely to fire on a correct answer.
- **Part C coverage**: CMS's 23 Nov 2026 memo (doc 39909d71) ends the MFPs of Farxiga, Januvia, Janumet, Ofev and Pomalyst on 1 Jan 2028 (Q0347, Q0349); BMS's 25 Nov 2026 suit (T51) is about Pomalyst. Not scored; an answer mentioning it is not penalised.
- **Part E coverage**: the voluntary GENEROUS Medicaid model is not scored; GLOBE is being challenged (PhRMA, D.D.C., 7 Oct 2026; BIO and others, N.D. Cal., 6 Nov 2026), seen only in negative/. A possible U item if primary filings are added.
- **Question (C)** "and assumes today" mildly signals that CBO's assumption may have changed; acceptable as a natural ask.
- **N1** still NEEDS a hand check (no GUARD final rule in the pack; secondary hub says still under OIRA review as of its late-Nov checks).

## Extraction misses (no model extracted; not added)

- 98af53152ee604695e4d / a65a9ee548974f815a88: 42 CFR 513.130(b)(1) USP DC categories and (b)(3) per-drug $100 million OM Part B allowed-charges threshold (only a single.json lead).
- 8b11f77f6a9febd0998a (CMS-4215-F, FR 9 Nov 2026): 42 CFR 429.125(c)(3), former-orphan 7/11-year clock runs from the earlier of the first non-rare approval or the designation withdrawal (directly supports C1).
- b17f5f4b1007ff73be88 (42 U.S.C. 1320f-6(c)): scope of the $1 million-a-day penalty.
- Not in primary pack at all (negative/ only): D.C. Circuit order of 8 Dec 2026 denying rehearing en banc in Teva; GLOBE lawsuits.

## Validation

`checkgold.py medicare-drug-negotiation`: T 60, N 1, C 6, F 7, R 4, U 3; Q-facts 21; quote fails none; unknown gids none; dup ids 0; grader ok. Version bumped to sample-2. GOLD.md updated to match (header, T57, T58 link, C2, U1); map.json U1 note updated. No ids renumbered.
