# Audit: t-plus-one-settlement gold

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as of 2026-12-08) -> now sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/t-plus-one-settlement/audit/{gold.json,QUESTION.txt,map.json}
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv; negative/ only for traps), agreed.json / queue.json. For each item, later pack documents were searched (dated through Dec 2026: LSE factsheet 4 Dec 2026, ESMA guidelines 23 Nov 2026, FCA Regulatory Initiatives Grid Nov 2026, Korean draft roadmap Nov 2026, HKEX conclusions Oct 2026, Delegated Regulation 2026/1536, testing plan v2 Sept 2026, EU handbook June 2026).

## Items checked

| Bucket | Checked |
|---|---|
| T | 48 |
| N | 3 |
| C | 7 |
| F | 8 |
| R | 5 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| question | 1 |
| **Total** | **86** |

## Confirmed errors (4)

1. **Question part (A): leakage.** It read "which new requirements on how and by when we send trade allocations and confirmations to our EU brokers already apply to us". That tells the reader that such requirements exist and already apply, which is the conclusion of C1 and the point F1 tests. Fix: changed to "whether any new requirements ... already apply to us, and if so which,". Changed in QUESTION.txt, gold.json "question" and GOLD.md.
2. **T48: statement too broad.** It said same-day FX trades cannot be settled via PvP systems. The BIS sentence (June 2026, doc 2e91b739) is a generalisation made after "PvP systems are generally designed for T+1 or T+2 settlement". Two other pack sources contradict it: CPMI "Facilitating increased adoption of PvP" (March 2023, 289d0bd3) and the PIE TF survey (March 2025, 7ec1498d) both list CLSNow, CLS's gross same-day PvP service ("throughout the business day", six pairs of four currencies). Fix: the statement is narrowed to what the source says ("generally designed for T+1/T+2 ... with such cut-offs, the BIS says ..."). The gid (A0224) and the quote are unchanged.
3. **C7: false part of the conclusion.** It said "same-day FX cannot settle through CLS's PvP", which CLSNow contradicts (sources as in item 2). Fix: now reads "same-day FX generally cannot be settled through CLS's standard PvP cycle (instructions are due by 00:00 CET on settlement day)". The step text is updated to match and A0784 is added as a premise.
4. **F8: penalised a true statement.** The trap's first clause, "Same-day FX can be settled through CLS", is true for CLSNow, so a correct answer that mentions CLSNow could have been marked "made". Its "truth" (A0224) was also too broad. Fix: the false statement is now "Same-day FX settles in CLS's standard settlement cycle just like next-day FX, so funding trades or creations on trade date carries no extra settlement risk". refuted_by is now A0784 and Q0359 (Q0359 was read in context in 2e91b739: "PvP systems are generally designed for T+1 or T+2 settlement ..."). The origin is updated.

**Error rate: 4 / 86 = 4.7%.**

## Clean-ups (not counted as errors)

- T05 and T07 statements had "(quote short: needs support check)" in them. The grader passes that text to the judge as part of the point. I checked support for both in context: the ESMA guidelines (b18f7bff, 23 Nov 2026, Scope "When? 3. These guidelines apply from 7 December 2026") and Regulation (EU) 2025/2075 Art. 2 ("It shall apply from 11 October 2027"). The note is removed. quote_long_enough stays false.
- map.json: the Q0820 note gave A0963 as the id for the FCA Regulatory Initiatives Grid. A0963 actually comes from the HMT policy note (cee9150d, Nov 2025). The Grid (34b53268, Nov 2026) does say "The Government will legislate for T+1 to be mandatory from 11 October 2027", but no model extracted that sentence. The note is corrected.
- map.json: added a "contradicts" entry for A0224 vs CLSNow.

## Verified items worth recording

- U1 (UK SI not yet made) holds. The FCA Regulatory Initiatives Grid of November 2026 still says "will legislate". The pack copy of the SI (5e83e079) is the draft ("Draft Regulations laid before Parliament ... for approval"). The LSE factsheet of 4 Dec 2026 gives the date but cites no made instrument. R2 and the Q0820 trap are correct.
- T01/T02: Delegated Regulation 2026/1536 Art. 2 applies from 7 Dec 2026. Some points are deferred to 1 July 2027 and 11 Oct 2027, but Art. 1 point (1), which amends Art. 2 of 2018/1229 (allocations and confirmations), is not among the deferred points, so the 23:00 CET rule applies from 7 Dec 2026. ESMA's 16 Oct 2026 release confirms this.
- T19: the testing plan v2 (Sept 2026) and the 22 Sept 2026 joint statement confirm that all five windows are the same across the EU, UK and CH, including Window 1 (1–12 Feb 2027). The SWIFT deferral to 12 June 2027 did not change the windows.
- T32 matches the final text of Regulation 2025/2075 (83dd14f2), not only the Council text it cites.
- T38/F6: the HKEX Oct 2026 conclusions (2H 2028, readiness by Sept 2028) are the latest. The Korean draft roadmap (Nov 2026) records the postponement.
- U2: no NCA or ESMA decision in the pack on treating UCITS cash breaches as passive. The June 2026 handbook still says "should be sought".
- N3: the ASX communique of 15 Sept 2026 has no T+1 decision.
- N2: Regulation 2025/2075 has no T+0 remit. The European Parliament legislative-train page (20 Nov 2026) mentions only voluntary same-day settlement.

## Doubtful (not changed)

- **T12** (UK instructions to the CSD by 05:59 on T+1, importance "important"): no lettered part asks about UK operational deadlines. It could support an action but is not required by part B. It may fail the "every point necessary" rule; possibly downgrade to minor or remove.
- **T01**: A0102 ("from 7 December 2026, subject to deferred provisions from 1 July 2027 and 11 October 2027") would be the more complete fact for part A's "what else changes, and when". T01 is not wrong as it stands.
- **F3**: its "truth" list (A0726, A0147) shows the taskforce recommendation plus the aligned dates. The direct refutation (the HMT policy note: "it was not considered necessary to provide these temporary exemptions") is not an extracted fact. The trap is correct, but its truth is indirect.
- **C1 / US trades**: Article 6(2) and Guideline 2 apply to Article 5(1) CSDR transactions. The pack does not settle whether US trades settled at DTC are covered. The gold does not claim either way, which is correct. An answer that says the 23:00 CET rule covers only EU-settled trades should not be penalised.
- **T27**: the CREST data page lists a Q3 2026 data release (23 Nov 2026) that is not in the pack. The Q2 2026 page gives no gap figure. Q1 2026 (~6%) is the latest stated figure in the pack.
- **Part B wording** "what all this means for our October dividend" hints at an impact. This is mild and was kept.

## Extraction misses (pack text no model extracted)

- 289d0bd3 (CPMI, March 2023) and 7ec1498d (PIE TF, March 2025): CLSNow is CLS's same-day gross PvP service for six pairs of four currencies.
- 34b53268 (FCA Regulatory Initiatives Grid, Nov 2026): "The Government will legislate for T+1 to be mandatory from 11 October 2027 ... from November 2025 to February 2026 welcomed technical comment on its draft SI". This is the latest UK status source and supports U1.
- a55c7316 (Korean draft roadmap, Nov 2026, s.7.1): "The transition is expected to be feasible sometime in 2028", with infrastructure by Oct 2027 and industry development by Q1 2028. Already noted in map.json.
- cee9150d (HMT policy note): no ETP or Eurobond temporary exemption because the UK and EU dates are aligned. This is the basis for N1 and F3.
- 1fd85240 (EU handbook, June 2026): return notification by 15:00 on SD and settlement of recalled securities by 15:30 on SD.
