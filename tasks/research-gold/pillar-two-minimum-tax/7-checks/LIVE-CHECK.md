# Live check: pillar-two-minimum-tax

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2; fairness fix applied, now sample-3 (pre-check copies in scratchpad pillar-two-minimum-tax/live/)

## N1: the US has not signed the GIR MCAA (signatures 3-12 Dec 2026)

**Verdict: CONFIRMED**

- Source: OECD, "Signatories of the Multilateral Competent Authority Agreement on the Exchange of GloBE Information (GIR-MCAA)", https://www.oecd.org/content/dam/oecd/en/topics/policy-issues/tax-transparency-and-international-co-operation/gir-mcaa-signatories.pdf , "Status as of 10 December 2026" (fetched 13 Dec 2026).
  Quotes: "Status as of 10 December 2026" / "21. IRELAND 08-07-2025" / "44. UNITED KINGDOM 01-07-2025".
- The list now has 44 jurisdictions (the pack's 3 Dec version had 43; Bulgaria 25-11-2026 and Poland 17-11-2026 appear on the current list). The United States is not listed. The only uncovered window is 11-12 Dec 2026; no report of a US signature was found.
- Fix: none.

## Fairness fixes (decided by the lead)

### Part E: Cologne Finance Court judgment added (T53, T54)

- Read in context in the pack (05f6f1a1, https://nrwe.justiz.nrw.de/fgs/koeln/j2026/3_K_2419_25_Urteil_20260624.html, Finanzgericht Köln, 3. Senat, Urteil 24.06.2026, 3 K 2419/25). The claimant (a German group parent) sought a preventive declaration that it need not file returns under the Mindeststeuergesetz because Directive (EU) 2022/2523 is invalid, relying on the arguments in C-519/25 (paras 1-3). Tenor: "Die Klage wird abgewiesen. ... Die Revision wird zugelassen." Holding: "Die als vorbeugende negative Feststellungsklage erhobene Klage ist unzulässig. Sie verstößt gegen den Subsidiaritätsgrundsatz des § 41 Abs. 2 Satz 1 FGO." The court did not rule on the directive's validity.
- Added **T53** (part E, important, A0039, 3of3): dismissed as inadmissible on 24 June 2026; no ruling on validity.
- Added **T54** (part E, minor, A0040, 3of3): leave to appeal (Revision) to the Bundesfinanzhof granted. Kept separate from T53 because each T carries one gid and one quote; A0040 is the second fact the lead named.
- map.json: new `depends_on` link A0040 -> A0039 (notes the reliance on C-519/25, Q1313, and that validity was not decided).
- GOLD.md rows added; version sample-2 -> sample-3.
- Not added: the Bundesfinanzhof docket number I R 12/26 (single-model fact only, per AUDIT.md).

## Validation

`checkgold.py pillar-two-minimum-tax`: T 54, quote fails [], unknown gids [], dup ids 0, grader ok.
