# Audit: pfas-drinking-water

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> now sample-2
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/pfas-drinking-water/audit/ (gold.json, QUESTION.txt, map.json)
- Not opened: 1-links/*.txt (other than links.csv), runs/. No web, no OpenRouter, no paid scripts.

## Items checked (all of them, not a sample)

| Bucket | Checked | Confirmed errors |
|---|---|---|
| T | 50 | 0 |
| N | 3 | 0 |
| C | 6 | 0 |
| F | 8 | 0 |
| R | 4 | 0 |
| U | 4 | 0 |
| reader_tasks | 7 | 1 |
| deliverable_spec | 5 | 0 |
| Question (leakage, scoring coverage) | 1 | 0 |
| **Total** | **88** | **1** |

Error rate: 1 / 88 = 1.1%.

Every fact id cited in gold.json and map.json (84 ids) was checked: each one resolves in agreed.json or queue.json, and its
document is in 3-pack/evidence/. None of the cited facts comes from a dropped duplicate. Every T quote was found in its
source (checkgold).

## How currency was checked

Every evidence document dated 2026 (about 60) and every undated official page that bears on a T item was checked for a later
change. The latest evidence on each point:
- US federal: eCFR 40 CFR 141.61 and subpart Z "up to date as of 12/07/2026" still list all six MCLs, with compliance by
  26 April 2029. The EPA PFAS page and the SDWA page (28 Oct 2026) show the two May 2026 actions as proposals only.
  Secondary reports (negative/, 1 Dec and 9 Dec 2026) say neither proposal has been finalised.
- Litigation: the docket (93210446…) confirms the 21 January 2026 per curiam order (Doc. 2155270) that denied
  partial vacatur, so T10's date is correct. A Harvard EELP secondary timeline gives 12 January; the docket and both
  court filings say 21 January. Argument was 18 September 2026 (T11). NRDC (30 Sep 2026) and the 1 December 2026 secondary
  report say no decision yet. The 18 August 2026 "unanimously upheld" in negative/19c72e… is the CERCLA case, not No. 24-1188.
- Vermont: the Water Supply Rule effective 1 January 2026 (b9c8bc…, c5acd4…) agrees with the DEC slides. §6.12.2.3
  bases compliance on the running annual average (RAA). §6.12.2.4 caps the extension at 1 April 2031. §6.12.2.8 requires a
  24-hour notice for a first violation. Scenario arithmetic: four 2026 quarters of 5-8 ppt give an RAA of at least 5.0,
  which is above 4.0 (two significant figures), so the system is in violation. C1, T17 and T18 stand.
- EU and Sweden: the Directive values have applied since 12 January 2026 (Commission news of 12 Jan 2026 and the ECA
  report of Nov 2026). Directive (EU) 2026/805 amends the WFD, groundwater and EQS directives and calls for a review of
  the Directive's PFAS values, but it does not change them. Livsmedelsverket confirms PFAS 4 at 4.0 ng/l and PFAS 21 at 100 ng/l
  from 1 Jan 2026 (Analysparametrar, 4 Feb 2026).
- England: the DWI Chief Inspector's 2025 report page and the PFAS Plan updated 17 Aug 2026 still describe guidance (tiers,
  0.1 µg/L) and a statutory limit that is planned but not yet made. No later document in the pack shows otherwise.
- Queensland: the Business Queensland page (last reviewed 25 Jun 2025) and the Senate report Table 7.1 (ADWG v4.0,
  25 June 2025) show the current values. No later ADWG revision is in the pack. The undated NHMRC statement with PFOS
  4 ng/L is the consultation draft, and F5 already covers it.
- **Ontario (topic-specific check).** T32, T35 and T36 rest on the Minister's Annual Report on Drinking Water (2024). The pack
  also holds Public Health Ontario, *Focus On: PFAS*, 1st revision March 2026 (183c3e…, not extracted for the 70 ng/L line).
  It says: "the MECP introduced a drinking water guidance value of 70 ng/L for 11 PFAS which is applied where PFAS have
  been detected in water in Ontario. It is anticipated that Ontario drinking water guidance will be reviewed in
  response to the recent publication of the federal drinking water objective". A secondary source in negative/ (CBC, 9 Dec
  2026) says Ontario "has not yet adopted Health Canada's drinking water objective" and that both values remain
  "recommendations that aren't legally enforceable". The ministry says it continues to evaluate. **Verdict: the gold's
  Ontario position is current as of 12 Dec 2026 and fair.** The gold says 70 ng/L for 11 PFAS is applied as guidance,
  Health Canada's 30 ng/L for 25 PFAS is a non-enforceable objective, neither is legally binding, and adoption is under
  review (T32-T36, C5, R3, U4). The 2024 report is an older source, but its position has not changed. Nothing is stale and no
  correct answer is marked wrong. Citing the PHO 2026 document would only strengthen the currency evidence, but no model
  extracted that line (see extraction misses).

## Confirmed errors

1. **Reader task 7 (cost comparison): a correct answer could be marked wrong.** The question asks how EPA's estimate
   compares with "estimates published by water-utility associations". The expected answer accepted only the Black &
   Veatch $2.5-3.2 billion/yr figure for PFOA and PFOS (Q0146; Chamber of Commerce amicus, 16 Oct 2024). The gold's own
   T50 (A0517; NACWA amicus, 12 Dec 2025, citing Black & Veatch & Corona, *Estimating the National Cost to Remove PFAS
   from Drinking Water Using UCMR 5 Data*, 11 Jul 2024) gives the associations' newer figure of $2.7-3.5 billion/yr nationwide.
   An answer that compares EPA's $1.5 billion with that figure is correct, but the old answer text did not accept it.
   **Fix:** the answer now accepts either association figure against EPA's about $1.5 billion/yr, and A0517 is added to
   `from`. gold.json and GOLD.md were changed.

No T, N, C, F, R or U item was found stale, unsupported, wrong for the scenario or unfair. No ids changed.

## Doubtful (not changed)

- **C1, "must ... install treatment".** Vermont §6.12.2.4(a) asks for a state-set timeline to address PFAS by "installation
  of treatment, development of a new source, or other means". The scenario says the company is planning new treatment,
  so the conclusion fits, but it is narrower than the rule. A judge should not penalise "treatment or a new source".
- **Reader task 2, "compliance is due now".** This is true: the MCL has applied since 1 Jan 2026 and the system is in
  violation. However, under §6.12.2.4(a) the fix follows a timeline the Secretary sets, and it can be extended to no later than 1 April 2031. An
  answer framed as "by the state-set schedule, at the latest 1 April 2031" is correct. The current wording should not
  penalise it, but it is less precise than the rule. No agreed or queue fact covers the Secretary-set timeline.
- **T44 (A0411)** comes from the NHMRC statement issued for public consultation. The statement describes EPA's approach (MCLG of
  zero) and is not a proposal itself. It is true and is also backed by T45, T12 and C6. Kept.
- **T34 (Q0655)** comes from a 2014 article about CDWQG *guidelines*, not the 2024 *objective*. The point (national values are
  voluntary and non-enforceable until a province adopts them) still holds and is supported by T33 and by the CBC
  report of Dec 2026. Kept.
- **England row date.** The final table asks for the date each limit applies from. No gold point gives a date for England.
  T29 cites the March 2025 revised guidance (Information Letter 03/2025) only implicitly. Listed as partly unscored and
  not changed.
- **N1 and N2 hand checks.** The window can be narrowed: secondary reports in negative/ dated 1 Dec and 9 Dec 2026 say that
  neither proposal is final and the D.C. Circuit has not ruled. A hand check is still needed for 9-12 Dec 2026, so the
  basis text was left as it is.

## Extraction misses (in evidence, no model extracted them; not added)

- 183c3e… (Public Health Ontario, *Focus On: PFAS*, 1st revision March 2026): MECP's 70 ng/L for 11 PFAS "is applied
  where PFAS have been detected in water in Ontario", and Ontario's guidance is "anticipated" to be reviewed. Only the Health
  Canada 30 ng/L line (A0096) was extracted from this document.
- b9c8bc… / c5acd4… (Vermont Water Supply Rule, effective 1 Jan 2026): §6.12.2.3(c) says there is no violation until one
  year of quarterly sampling has been completed, unless the RAA is already exceeded. §6.12.2.4(a) says the Secretary sets
  the timeline for addressing an exceedance.
- 8235a2… (AWWA/AMWA opening brief, 7 Oct 2024): Black & Veatch national annualized cost of $2.45 billion for PFOA/PFOS
  against EPA's proposal-stage $0.772 billion. This is another valid association figure.
- 93210446… (CourtListener docket): the 21 Jan 2026 order also set the remaining briefing schedule (final briefs due
  6 Mar 2026).
- Secondary only (negative/): the D.C. Circuit denied EPA's motion to sever and hold the Index-PFAS challenges on
  19 Mar 2026 (Harvard EELP timeline, 26 Oct 2026). The primary order is not in the evidence.

## Question

Not changed. No leakage was found. The scenario gives raw facts (population, age of the system, sample results), not
test outcomes. Every lettered part is scored. The England "from when" cell is only partly scored (see doubtful items).

## Validation

`~/.cueval/venv/bin/python method/checkgold.py pfas-drinking-water` returned: Q-facts 14, {'T': 50, 'N': 3, 'C': 6,
'F': 8, 'R': 4, 'U': 4}, quote fails [], unknown gids [], dup ids 0, grader ok. The version was raised from sample-1 to sample-2.
