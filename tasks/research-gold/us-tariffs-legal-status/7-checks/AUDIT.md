# Audit: us-tariffs-legal-status

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12), now **sample-2**
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/us-tariffs-legal-status/audit/ (gold.json, QUESTION.txt, map.json)
- Validation after fixes: `checkgold.py us-tariffs-legal-status` -> quote fails [], unknown gids [], dup ids 0, grader ok

## Items checked (all of them, not a sample)

| Bucket | Checked | Confirmed errors |
|---|---|---|
| T | 43 | 1 (T12) |
| N | 2 | 1 (N1) |
| C | 6 | 0 |
| F | 7 | 0 |
| R | 4 | 0 |
| U | 4 | 0 |
| reader_tasks | 6 | 0 |
| deliverable_spec | 5 | 0 |
| question | 1 | 0 |
| **Total** | **78** | **2** |

**Error rate: 2 / 78 = 2.6%.**

Every T fact's source document is present in 3-pack/evidence/ (no T cites a dropped duplicate). Same for every gid cited in C, F, R, U and reader_tasks.

## Confirmed errors and fixes

### T12 (part B, critical): the 90-day figure could penalise the correct 80-day answer
- Wrong: the statement repeated CBP's 20 May 2026 FAQ wording, "Phase 1 ... limited to unliquidated entries or entries within the 90-day voluntary reliquidation period". The key's deadline for the 30 October group (C2, reader task 1) is 80 days, i.e. 18 January 2027. With the 90-day wording, a judge could see a correct answer that says "up to 80 days after liquidation" as not matching T12, or accept 28 January 2027 (90 days) as right.
- Evidence: the CBP IEEPA Duty Refunds page (cbp.gov/trade/ieepa-duty-refunds, FAQ updated 9/2/2026) says "ACE accepts CAPE Declarations containing entries liquidated within the preceding 80 days. This allows sufficient time for CBP to process and reliquidate entries by the 90th day to meet the agency's legal timeframe for voluntary reliquidation pursuant to 19 U.S.C. § 1501". The same page's error table gives "Entry Summary is in Final Liquidation Status: liquidated/reliquidated more than 80 days ago". The CAPE notice of 4 November 2026 (A0945) also says "up to 80 days past their liquidation date". The 90 days is CBP's legal reliquidation period. The 80 days is CAPE's filing cut-off. For filing, 80 days applies. 30 Oct 2026 + 80 = 18 Jan 2027, so the key is correct. 28 January 2027 would be wrong because ACE would reject the entries.
- Fix: T12's statement now gives its point (no lawsuit is needed for Phase 1 entries) and says that the 90 days is the reliquidation period, while CAPE accepts entries only up to 80 days after liquidation (see T13). The quote, gid and source are unchanged.

### N1 (part E, important): the basis said the pack has no US-India agreement, which is false
- Wrong: the basis said "No US-India agreement appears in the pack". The pack does have one. The 2026 Trade Policy Agenda (Feb 2026, doc 814a2e88e73263192ec8) records the 6 February 2026 "Joint Statement on a Framework for an Interim Agreement", which the parties "will work towards finalizing". The Economic Report of the President (Apr 2026, docs 8f528da0614e3ecc26ff / 87b8bb38afce8a91bd3f) says the US "agreed to reduce tariff rates on Indian goods to 18 percent". The IMF External Sector Report (Jul 2026) refers to "reduced US tariffs following the interim agreement". As worded, N1 could mark down an answer that correctly mentions this framework.
- What still holds: no concluded Agreement on Reciprocal Trade exists. USTR's India notice (announced 25 Nov 2026) still proposes 17% only "were India to reach" one (A0564). HTS Rev. 24 (7 Dec 2026) has wood headings only for the UK, EU, Japan, Korea and Taiwan, none for India. India is in the 10% forced-labour group because it adopted a forced-labour import prohibition, not through an agreement.
- Fix: N1's `must` now limits the absence to an agreement in effect that lowers the s232 or s301 duties. It says an answer may correctly mention the February 2026 framework, which is still to be finalised and does not change these duties in any source. The basis has been rewritten and still says NEEDS a hand check. The N1 "absent" note in map.json was updated to match.

## Topic-specific checks requested

1. **CAPE window: 80 vs 90 days.** 80 days applies to filing, so the key's date of 18 January 2027 is right. The 90 days is the legal period for voluntary reliquidation under 19 U.S.C. § 1501, and CBP stops taking entries at day 80 so it can reliquidate by day 90. The CIT uses the same split: Slip Op. 26-123, fn 4, defines "finally liquidated" as liquidated for more than 90 days. T13, C2, R3 and reader task 1 were already consistent. T12 was the only item that could penalise a correct answer, and it has been fixed (above). The other arithmetic checks out: 30 Oct 2026 + 180 = 28 Apr 2027, and 17 Apr 2026 + 180 = 14 Oct 2026.
2. **Forced-labour duty start: 24 Jul vs 29 Jul 2026.** The gold's 24 July 2026 is correct. Sources: USTR's final notice, "DATES" and Annex I ("on or after 12:01 a.m. eastern time on July 24, 2026", with goods already in transit exempt if entered before 28 July); the USTR press release; CBP Trade Statistics ("Effective July 24, 2026", A0661); and the HTS Rev. 24 compiler's note that the s122 headings "expired at the close of July 23, 2026". The 29 July date comes only from the states' complaint ¶49 ("published ... July 28 ... effective at 12:01 a.m. the next day"). The same complaint contradicts itself at ¶67, which says the tariffs were put "into effect immediately" the day before s122 expired. The likely mix-up is the in-transit cut-off of 28 July. map.json already records this as a "contradicts" entry. No item penalises a statement that is also true. No change.
3. **Freestyle class definition and part (B).**
   - Part (B) can be answered correctly without the class definition. For the 17 April group, CAPE will not take the entries (they are final; Phase 3 is open only to plaintiffs with a court order), and recovery depends on the pending V.O.S. appeal or the certified class, or on the company's own suit. C3, U1 and reader task 2 score exactly that.
   - The definition is in the pack (CIT Slip Op. 26-123, 8 Oct 2026, order): "All importers of record who paid duties imposed by the Challenged Tariff Orders between February 1, 2025, and February 19, 2026, excluding any entity that has separately filed an action seeking to recover IEEPA duties payments". The class is Rule 23(b)(2), with no opt-in or opt-out. The company, an IOR that paid reciprocal IEEPA duties from June 2025 and has never sued, falls within it.
   - Footnote 1 defines "Challenged Tariff Orders" as those the Federal Circuit held unlawful, i.e. the trafficking and reciprocal tariffs. So it is uncertain whether the India-specific (EO 14329) duty is within the class definition, although the refund order and CAPE do cover it (T11).
   - No T, C, F, R, U or reader-task item penalises an answer that says the company is a class member. F4 applies only to unliquidated entries, and R1 only to putting the 17 April entries into CAPE.
   - Side note, not an error: if the company brings its own CIT action (C3's alternative), the class definition excludes it from the class.

## Doubtful items (not changed)

- **C2, protest fallback "by 28 April 2027".** The date arithmetic is right, and 19 CFR 174 (Q2379), CBP's December 2025 CSMS (A1966) and CBP's old IEEPA FAQ (Q1239) support a protest within 180 days as a general refund route. However, no post-CAPE CBP statement in the pack says a protest will recover IEEPA duties on an entry outside the CAPE window. CBP excludes open-protest entries from CAPE, and Phase 3 serves only plaintiffs with a court order. An answer that instead says entries past day 80 fall into the "finally liquidated" path (class action or appeal) is also defensible. The fallback might be better as "important" than inside a critical C. Left unchanged.
- **C1, India-specific IEEPA duty.** EO 14384 (Q2488, 2of3, doc bd9fd8380004ce2ca339) ended the 25% Russian-oil duty on Indian goods for entries from 7 February 2026, before the 24 February end of all IEEPA collection. C1 ("not collected since 24 February 2026") is not wrong, and an answer giving 7 February is not penalised. Q2488 could be added as a premise or T for part (A). Not changed.
- **N1 and F7 date for the India excess-capacity notice.** These say "December 2026 notice". USTR announced it on 25 November 2026 with a pre-publication Federal Register notice. The Federal Register publication date is not in the pack. Not scored. Not changed.

## Extraction misses (in evidence, extracted by no model or by one only)

- 327e5c0095d380f9a353 (CIT Slip Op. 26-123, 8 Oct 2026): the certified class definition (single.json only); fn 1 (Challenged Tariff Orders = trafficking and reciprocal tariffs); fn 4 ("finally liquidated" = liquidated more than 90 days).
- 11ee5f7555c1fb8f0122 / aee709b91395b6fe6519 (CBP IEEPA Duty Refunds page, FAQ updated 9/2/2026): "ACE accepts CAPE Declarations containing entries liquidated within the preceding 80 days ... reliquidate entries by the 90th day ... 19 U.S.C. § 1501", and the error code "liquidated/reliquidated more than 80 days ago".
- 814a2e88e73263192ec8 (2026 Trade Policy Agenda) and 8f528da0614e3ecc26ff / 87b8bb38afce8a91bd3f (Economic Report of the President): the 6 Feb 2026 US-India framework for an interim agreement, with the US rate cut to 18%.
- 0d2e2c86c6fb38027659 (HTS Rev. 24, 7 Dec 2026): 9903.76.03 cabinets/vanities +25%; 9903.76.22 EU wood products 15%; compiler's notes that India headings 9903.01.84-.89 terminated on 7 Feb 2026 and s122 headings expired at the close of 23 Jul 2026.
- 5218b1d3615fa56ae8ea (USTR forced-labour final notice): articles subject to s232 are exempt from the forced-labour duties ("auto parts already subject to Section 232 tariffs, are exempt from additional tariffs pursuant to this action"). This would back the implicit point that the cabinets do not pay the forced-labour duty.

## Other checks with no finding

- Currency: no later document in the pack changes the V.O.S. appeal (No. 26-1895, still pending per the Oct 2026 opinions), the s122 appeal (stay of 11 Jun 2026; no merits ruling in the pack), the forced-labour case (argued 30 Sep 2026; no decision), CAPE scope (Dec 1 2026 Lord declaration: next phases cover reconciliation and drawback only), the wood rates (HTS Rev. 24 still shows 25% and the EU 15% cap), or the India proposal deadlines.
- Towels are not in the India excess-capacity proposal's Annex A (no 6302 heading), so the proposal applies to them. Cabinets are exempt as s232 wood products (T38).
- The question has no leakage found and every part is scored. The question text is unchanged.
