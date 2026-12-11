# Audit: biometric-privacy gold (sample-1 -> sample-2)

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold as_of: 2026-12-08
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/biometric-privacy/audit/ (gold.json, QUESTION.txt, map.json)
- Method: every item was checked against the frozen pack (3-pack/evidence, index.csv, 4-facts agreed/queue). For each item: later documents (grep by name, number, docket or regulation id), quote in context, fit to the scenario, fairness to a correct answer, and leakage in the question. 1-links/*.txt and runs/ were not opened.

## Items checked

| Bucket | Checked |
|---|---|
| T | 59 |
| N | 2 |
| C | 7 |
| F | 8 |
| R | 4 |
| U | 1 |
| reader_tasks | 7 |
| deliverable_spec | 5 |
| Question (leakage, scored parts) | 1 |
| **Total** | **94** |

## Confirmed errors (fixed)

1. **T57 (Q1674): out of date.** It said that under proposed GDPR Art 9(2)(l), biometric verification "must be authorised by Union or Member State law". That condition came from the Council presidency compromise text of 20 Feb 2026 (doc e932bf). The Council's later negotiating mandate, agreed by Coreper on 21 Oct 2026 (ST 14756/26, doc c12c73, dated 22 Oct 2026, p. 133), drops it. Art 9(2)(l) now requires sole control by the data subject and, "where applicable", safeguards "as laid down in Union law or Member State law". The 2 Oct 2026 draft mandate (doc 1c4028) says the same. **Fix:** T57 removed. The other ids are unchanged, so T57 is intentionally missing. The map.json entry for Q1674 is now "replaces", with to = null and a note naming the October mandate. No model extracted the mandate's text, so it cannot become a T fact.
2. **U1: out of date and overstated.** The parenthetical relied on the February compromise text. The claim that adoption "would not by itself make attendance tracking by fingerprint lawful in Italy" rested on that text's requirement for authorisation by law. Under the October mandate, a sole-control verification exception could in principle reach an attendance clock where the worker alone holds the template. This is undecided, not settled against. **Fix:** U1 now says the Digital Omnibus is still a proposal and the current Article 9 and Italian position applies today. It leaves open whether, if adopted, the exception would cover attendance verification. Facts are A0712, A0593 and Q1127 (Parliament procedure 2025/0360(COD) "awaiting committee decision", doc a34b8d, read in context). Q1674 was dropped from U1.
3. **Reader task 3: wrong description of the BNSF case.** The task called BNSF a "comparable employee fingerprint case". The BNSF class were truck drivers fingerprinted at the Auto-Gate System at BNSF's Illinois rail yards. They were not BNSF employees (doc 93d318, lines 320-324; doc 91d263). The pack has an actual employee case with an agreed fact: Walmart, employees' palm scans, $10,000,000 gross fund, final approval 16 June 2021 (A0515, doc 90d52c). **Fix:** the task now reads "comparable workplace biometric (fingerprint or hand) cases". The answer describes BNSF correctly, accepts Walmart or any comparable case with correct figures, and adds A0515 to `from`. The question was not changed.

Version bumped to sample-2. GOLD.md was regenerated from gold.json. checkgold.py: no quote fails, no unknown gids, 0 duplicate ids, grader ok.

## Checked and found current and correct (selected notes)

- **A (Illinois).** Clay v. Union Pacific (7th Cir., 1 Apr 2026, 171 F.4th 975) is the latest word on retroactivity. Later documents apply it and none contradict it: S.D. Ill. 29 May 2026 (doc b393ca) and Popoca v. Paylocity (Ill. App. 1st Dist., 1 Dec 2026, doc c1407c). No rehearing or certiorari appears in the pack. BNSF's final approval of 18 June 2024 (Q1663) is the latest BNSF event. SB 2979 electronic signature (Q0019) was enacted on 2 Aug 2024.
- **B (Texas).** The current codified Bus. & Com. Code 503.001 (doc d7ca8d, amended by HB 149, effective 1 Jan 2026) keeps (c)(3) and (c-2). The penalty of up to $25,000 is enforced by the AG. C3's date of 30 June 2027 follows from these provisions.
- **B (Colorado).** The CPA rules text in T24 comes from the Oct 2024 proposed draft (doc f73377). The same sentence appears in the adopted rules (docs 1bb37a, 00feff, 1fb257), so the statement is current. T21, T23, T28, Q1439, Q1443 and Q1445 match HB 24-1130 as enacted.
- **B (Washington).** RCW 19.375.010 excludes a security purpose, and the RCW 19.373.010 definition of consumer excludes employees. Both are current in the pack.
- **C (Italy).** The 2026 Garante decisions (Depac, 26 Feb 2026, EUR 15,000 with deletion within 60 days; Brendolan, 29 Apr 2026, EUR 55,000) are the latest in the pack. The 27 Mar 2025 decision states that consent cannot cure the lack of a legal basis.
- **C (AI Act).** Regulation (EU) 2026/1744 (AI Omnibus, in force 27 Jul 2026, docs dfcd56 and b90411) adds a prohibition on nudification and delays the Annex III high-risk obligations to 2 Dec 2027. It does not change Art 5(1)(e) or (f), so T40-T42 and T46 stand. No gold item says the AI Omnibus is pending.
- **D (Clearview).** The consent order was entered on 11 May 2022 (doc 07aa1e), so the five-year Illinois ban runs to May 2027. The 7th Cir. decision of 13 Jul 2026 (doc 6fa34c) vacated approval of the MDL settlement but confirms the ACLU injunction stands. The Rite Aid order was modified on 5 Mar 2024 and keeps the five-year ban.

## Doubtful (not changed)

- **C3, reader task 4 and the Texas table row: possible new Texas exemption.** HB 149 added 503.001(e)(3), in force since 1 Jan 2026. It exempts "the development or deployment of an artificial intelligence ... system" for preventing or detecting security incidents, fraud or "any other illegal activity". HB 149 defines an AI system broadly ("infers from the inputs ... how to generate outputs, including ... decisions"). Whether a fingerprint matcher on an anti-theft cage door counts is untested, and no model extracted the exemption. An answer that raises it should not be marked wrong. If it is not hand-checked, consider adding it to U.
- **C7 and reader task 7 (Italy): reach of AI Act Art 5(1)(e).** The Commission guidelines say the prohibition applies to deployers' "use" (para 225). They also say Art 5(1)(e) "is targeted at the creation or expansion" of databases and that "the concrete act of biometric identification is subject to specific rules" (para 237, doc 5aed2d). The retailer's use is unlawful in any case under the GDPR (para 238) and the Garante ban (A0151). Only the AI Act route to that conclusion is uncertain.
- **C5 and reader task 5 (Colorado): incomplete.** C.R.S. 6-1-1314(6)(a)(II) also lets an employer require consent to "record the commencement and conclusion of the employee's full work day" (doc cfa7e9, p. 8). That covers the planned Denver time clocks, but no model extracted it. C5 is not false, because it names only the cage-door purpose, but a reader could take it to exclude time clocks.
- **C1 and reader task 1: maximum per worker.** C1 counts one recovery under 15(b) and one under 15(d). A separate 15(a) claim, for having no retention policy and not complying with it, may add a further recovery. The pack does not settle this. C1 does not deny it.
- **T13-T15 and T50 (BNSF) at "important".** The question asks about "cases" in general, so another correctly reported case answers the part. Importance was not changed.
- **C2 and the Illinois destruction date.** The pending 2023 case may create a duty to preserve evidence, which could conflict with destroying templates on departure. The pack does not address this.

## Extraction misses (in evidence, no A or Q fact)

- doc c12c73 (Council mandate, 22 Oct 2026), p. 133: the Art 9(2)(l) text without the authorisation-by-law condition.
- doc d7ca8d / 5108a4 (Texas HB 149): 503.001(e)(2)-(3) AI exemptions, and the definition of an AI system in 551.001.
- doc cfa7e9 (HB 24-1130): 6-1-1314(6)(a)(II)-(IV), the further purposes for which consent may be required as a condition of employment, including recording the work day.
- doc 07aa1e: the consent order's entry date, "ENTERED ... MAY 11 2022" (already noted in C7 and map.json).
- doc 5aed2d: guidelines para 237 on the scope of Art 5(1)(e).

## Unscored

- Part B, "with what penalty", for Colorado: the CPA civil penalty amount is not in the pack. The AG FAQ page (doc edb3ef) shows the question but no answer text. Texas is scored (T20). Washington is moot because RCW 19.375 does not apply.

## Error rate

3 confirmed errors / 94 items checked = **3.2%**. All three are fixed. 6 items are doubtful.
