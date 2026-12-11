# Audit: ai-hiring-rules gold (sample-1 -> sample-2)

- Date: 2026-12-11 (gold as_of 2026-12-08)
- Auditor: independent model audit (Claude), not a human
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv, 4-facts agreed/queue/single). The auditor did not open 1-links/*.txt or runs/. No web access.
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/ai-hiring-rules/audit/ (gold.json, QUESTION.txt, map.json, GOLD.md.pre)

## Items checked

| Bucket | Checked |
|---|---|
| T | 65 |
| N | 2 |
| C | 7 |
| F | 10 |
| R | 7 |
| U | 4 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **106** |

The question was checked for leakage and coverage. It was not changed.

Currency checks covered: the AI Omnibus (Reg. 2026/1744, corrigendum 29.9.2026), its changes to Art. 5, 99, 111 and 113, and whether it changes Art. 26 (it does not). Colorado: the SB 26-189 session-law text, the 27 April 2026 minute order in X.AI v. Weiser, and the AG rulemaking page (rules adopted 19 Nov 2026, not yet final). Illinois: the PA 103-0804 text, the IDHR rules page (Subpart J not adopted) and SB 3777 (effective 1 June 2027). California: the chaptered SB 947 text (Ch. 859, 30 Sep 2026), including enforcement s.1526.1, and the CCPA ADMT regulations (no later delay found). Texas: the enrolled HB 149 (HB00149F), whose wording matches the H version the gold cites. NYC: DCWP pages and the Sept 2026 Council proposals (none amends LL 144). Federal: the EEOC UGESP vote of 8 Dec 2026, the NEP of June 2026, the OLC opinion of 9 June 2026, the FTC policy-statement page (Dec 2026, EO 14365 statement still only proposed) and the CFPB withdrawal. Litigation: the Mobley dockets through 3 Nov 2026, Knight-Bell v. Assurant (N.D. Ala., Oct 2026) and Deyerler v. HireVue.

## Confirmed errors (2 root causes, 6 items changed)

1. **T04** (A232). The gold said "The enforcement rules (penalties) for the AI Act prohibitions apply from 2 August 2026."
   - The source, the Commission Art. 112 report of 20.5.2026, says only that "the rules on the enforcement of that chapter" apply from 2 August 2026. It does not mention penalties.
   - The penalty chapter (Chapter XII) has applied since 2 August 2025 under Art. 113(b) of Reg. 2024/1689 (74b46d9019c32b1ecb2d). The Commission prohibited-practices guidelines of 29.7.2025 say the same at para 430 (26049c97cbb23fe19246): "the provisions on penalties for non-compliance with the prohibitions in Article 5 AI Act will not apply before 2 August 2025."
   - With "(penalties)" in the statement, the gold would mark a correct answer ("fines possible since 2 August 2025") wrong.
   - Fix: the statement now reads "The rules on enforcing the AI Act prohibitions (Chapter II) apply from 2 August 2026, while the prohibitions themselves have applied since 2 February 2025."
2. **C1**. It had the same error: "since 2 August 2026 it can be fined up to EUR 35 million". Fix: the conclusion and step now say that fines of up to EUR 35M/7% apply and that the enforcement rules apply from 2 August 2026. They also say expressly that an answer dating the penalty provisions to 2 August 2025 is correct.
3. **reader_tasks[0]** (Dublin video tool). It had the same error: "fines ... enforceable since 2 August 2026". Fix: reworded to match C1.
4. **C4**. It stated as settled that Illinois "requires, since 1 January 2026, notice to candidates".
   - The statutory duty (775 ILCS 5/2-102(L)(2), PA 103-0804, e86436d6f18784c4a399) is to notify "an employee".
   - Under s.2-101(A), "employee" covers people performing services, apprentices and applicants for apprenticeship. It does not cover job applicants generally.
   - Only the proposed IDHR rules of 15 May 2026 (A587, A589; not adopted, as the IDHR rules page lists Part 2520 Subparts A-H only) extend notice to prospective employees through the job posting.
   - Fix: C4 now states the notice duty as the statute states it and points to the proposed rules for applicants. A587 was added to its premises. It now ties the click-through notice to the consent duty only.
5. **U2**. Changed as a consequence of item 4: whether and how the notice must reach job applicants is now part of the unsettled point. A589 was added to its facts.
6. **F5**. Changed as a consequence of item 4. The trap "the notice requirement does not apply until IDHR adopts its rules" could penalise the defensible reading that applicants are covered only once the rules are adopted. It is narrowed to "has no effect for anyone, including current employees, until the Department of Human Rights adopts its rules". That version is still refuted by A580 and A107.

Matching changes:
- 5-map/map.json: the note on A587->A582 now covers applicant coverage. A new "contradicts" entry records the 2 August 2025 penalties date against the 2 August 2026 enforcement date for A232.
- GOLD.md was regenerated.
- version: sample-1 -> sample-2.
- No ids were renumbered.

Validation after the fixes (checkgold.py): quote fails [], unknown gids [], dup ids 0, grader ok. T=65, N=2, C=7, F=10, R=7, U=4.

## Doubtful (not changed)

- **F4** ("employees can sue directly under SB 947"). The chaptered text gives no private right of action: s.1526.1 provides for the Labor Commissioner and public prosecutors, and A332 records that the Assembly struck the right to sue. But a violation carries a Labor Code civil penalty ($500), so a PAGA representative claim may be available. PAGA is not in the pack. A grader should not apply F4 to an answer that mentions only PAGA.
- **C6 / T45** (NYC notice). DCWP's New Laws page (9ff4e11cd8492454a1ec) says notice is owed to candidates "that reside in the city". C6 says "candidates get notice" without that limit. This is minor and was not changed.
- **T20 / C3 / U1** (Colorado stay). The 27 April 2026 minute order (75944381be9b8e8efbaa) bars enforcement for violations that "occurred or may occur on or before 14 days after" the ruling on xAI's preliminary-injunction motion. Conduct during the stay may therefore never be enforceable, which goes beyond a simple delay. The fiscal-note paraphrase in T20 is acceptable. An answer making this point should not be penalised under R2.
- **C2 / T10** (EUR 15M/3%, "whichever is higher"). Reg. 2026/1744 added Art. 99(6a), which caps fines for small mid-caps at "whichever is lower". The Irish subsidiary has 300 staff, but its group has more than 750 staff, so it is not an SMC. That rests on the linked-enterprise rule in Recommendation 2025/1099, which is not an agreed fact.
- **T49 / T50** are sourced from a 2024 EEOC page. The OLC opinion of 9 June 2026 (751ea48baf9c01e899ef) calls the EEOC's historic disparate-impact reading unconstitutional. The statements remain true of the statute (42 U.S.C. 2000e-2(k)) as courts apply it, and Q0419 confirms that liability remains. They were kept.
- **Scenario** "we are a covered business under California's consumer privacy law" states the result of an eligibility test. The pack has no CCPA revenue-threshold fact, so the raw facts cannot fix the point. It was kept.
- **T37-T39** cite the House committee version (HB00149H). The enrolled text (HB00149F, f8f97deff9766e82525e) is word-identical. This affects only the locator.
- **T16** is sourced from the summary of the introduced bill (statebillinfo _01). The enacted session law (f2cab24bf2df75df110e) confirms "within thirty days".

## Extraction misses / gaps (not added: no A or Q fact, or not an error)

- Extraction missed:
  - Art. 113(b) of Reg. 2024/1689 (Chapter XII penalties from 2 August 2025) exists only as single-model facts (74b46d90, 88b2d762).
  - Guidelines para 430 (26049c97) was not extracted.
  - IHRA s.2-101(A) "employee" definition (e86436d6) was not extracted.
  - The exact terms of the 27 April 2026 X.AI v. Weiser minute order (75944381) were not extracted as a T-usable fact.
- Unscored asks in part B: Illinois enforcer and penalties (IDHR/IHRC); CCPA enforcer and penalties; CCPA duties for the performance module (pre-use notice, and a risk assessment before new processing starts in Sept 2027).
- Agreed facts relevant but unused:
  - California Civil Rights Council ADS employment regulations, effective 1 Oct 2025 (A380, A381; Q1076, Q1077). These are a California rule that applies "today" to the scoring tool.
  - Kistler v. Eightfold AI (N.D. Cal., FCRA; motion to dismiss pending, hearing vacated 24 July 2026; A172-A178). This is an undecided case for part E.
  - Baker v. CVS (HireVue, Massachusetts lie-detector notice; Q0223-Q0228) and the complaint against Intuit/HireVue (Q0557, Q0560) are part E candidates.

## Error rate

6 items changed / 106 items checked = 5.7%. They come from 2 root causes: the AI Act penalty date (T04, C1, reader task 1) and Illinois notice to applicants (C4, U2, F5).
