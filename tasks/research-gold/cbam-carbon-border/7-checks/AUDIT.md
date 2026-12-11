# Independent audit: cbam-carbon-border gold

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-08); result: sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/cbam-carbon-border/audit/ (gold.json, QUESTION.txt, map.json)
- Method: every item checked against the frozen pack only (3-pack/evidence, index.csv, agreed.json, queue.json; single.json for leads). For each item: later documents searched by key names, numbers and dates (all pack documents dated Oct-Dec 2026 were scanned); quote read in its surrounding text; scenario determinacy and dates checked by hand.

## Items checked

| Bucket | Checked |
|---|---|
| T | 55 |
| N | 3 |
| C | 7 |
| F | 9 |
| R | 5 |
| U | 4 |
| reader_tasks | 7 |
| deliverable_spec | 5 |
| Question (leakage, scoring coverage) | 1 |
| **Total** | **96** |

Later documents specifically checked against the gold: Commission Delegated Regulation C(2026) 8367 of 25.11.2026 on the sale of certificates (confirms sales on the common central platform from 1 February 2027, bought from the Member State of establishment); draft Implementing Regulation on CBAM declarations, 19.11.2026 (confirms first declaration by 30 September 2027; draft only); Commission news on Implementing Regulation 2026/2498, 16.11.2026; HMRC policy summary updated 23.11.2026; HMRC draft legislation page 23.11.2026; EEA extension news 18.11.2026; UK-EU linking explainers 20.11.2026; draft linking agreement text (deposited 26.11.2026); Council ETS review presidency report 7.12.2026; General Court judgments 2.12.2026 (ETS benchmarks, not CBAM); DS639 pages (latest event: panel established 25.09.2026); EP legislative train 20.11.2026.

## Confirmed errors (fixed)

1. **T21 (part B) - stale "may" position.** Gold stated (A0120, Commission news of 20 October 2025) that "from 2027 the Commission *may* make default carbon prices available". The later Commission news of 16 November 2026 (doc 9517a9e8bf0e58361c74, on Implementing Regulation 2026/2498) says default carbon prices "will be provided for all countries with national carbon pricing mechanisms, so that they can be used in the first CBAM declarations, due by 30 September 2027". The old wording left open whether the default carbon price is available at all, and suggested it may not cover 2026 imports. Fix: T21 now cites Q1004 (2of3, quote verified in context) with the current position; C3 premise A0120 -> Q1004; map.json depends_on A0371 now points to Q1004, and a new "replaces" Q1004 -> A0120 entry records the change.
2. **T37 (part D) - draft law stated as settled.** "From 1 January 2027, UK CBAM will not be charged on eligible goods originating in the EU, EEA or Switzerland" was stated without qualification. The same HMRC policy summary (updated 23 November 2026) and the draft legislation page (23 November 2026) say the legislation is expected to be enacted after 1 January 2027 and apply retrospectively, and until then the law in force applies. A correct answer saying "under current law the German billet is still within UK CBAM until the exemption is enacted" could have been marked as contradicting T37. Fix: statement reworded to "is not to be charged ... imported from 1 January 2027; the legislation ... is expected to be enacted after that date and to apply retrospectively". Same gid and quote.
3. **T38 (part D) - draft law stated as settled.** "EU/EEA/Swiss-origin goods will not count towards the GBP 50,000 threshold" is taken from the draft legislation page, where it describes what the draft legislation provides. Fix: statement now begins "Under the draft legislation, ...". Same gid and quote.

## Doubtful items (not changed)

- **C6 / T45 (part E):** C6 says the Oslo subsidiary "must apply for authorisation". The 18 November 2026 Commission news says importers established in Norway "or their indirect customs representatives" must become authorised declarants. An answer that uses an indirect customs representative who is an authorised declarant is arguably also correct. The scenario does not rule that route out. Left as is because the information notice (c5d222835720d66438c0) addresses operators established in Norway directly. A reviewer may want to add "(or use an authorised indirect customs representative)".
- **T43 (part E):** the Annex III deletion of Iceland and Norway is quoted from Council Decision (EU) 2026/2240, which is the Union's position on a draft EEA Joint Committee decision, not the adopted decision. The 18 November 2026 Commission news confirms that JCD 283/2026 entered into force, so the substance is right, but the cited source is a position document.
- **T04 / C1 (part A):** T04 says certificates are bought "from the national competent authority". The Delegated Regulation of 25 November 2026 says "from the Member State where they are established", and T03 says "on the common central platform". This is consistent but loosely worded. Naming the NEa as the seller (C1) is an inference from the NCA list.
- **T18 (part B):** the CBAM factor schedule is quoted from the Court of Justice judgment of 12 November 2026, which recites Article 10a(1a) of Directive 2003/87. It is correct as current law, but the source is secondary to the Directive.
- **Question part (E), "by 2028":** together with the scenario's "from 2028 we plan to import ... fabricated components", this mildly echoes the proposed 1 January 2028 start of the downstream extension. It is the reader's own plan, so it was kept.
- **Question part (A):** the question does not say whether a declarant whose application is still pending (registered status) can buy certificates or hold a registry account before authorisation. The gold assumes it can buy from February 2027. The pack does not address this.

## Extraction misses (in evidence, extracted by no model; not added)

- 72c69b1f70c9a8a3d470 (HMRC CBAM policy summary, updated 23 Nov 2026): "Ordinarily, the liable person will have 30 days to register with HMRC from the day they become liable. However, during the first calendar year of CBAM, businesses will have until 31 January 2028 to register." This is the UK registration **deadline**, which part (D) ("whether and when the company must register") and the six dated actions need. Gold only has "registration opens 1 January 2028" (T30). It is not in agreed, queue or single.json.
- 72c69b1f70c9a8a3d470 / ce9204b85155d46ca034: businesses importing goods expected to qualify for the EU/EEA/Swiss exemption "should continue to keep appropriate records, including evidence of the origin of those goods". This is partly covered by Q1385, but the origin-evidence part is not.
- d9044ca3f791c8d9c58a / c5d222835720d66438c0: the 50-tonne threshold applies cumulatively across the EU, Norway and Iceland. Extracted facts exist but are not in the gold. This is not needed for this scenario (all volumes are far above 50 t).

## Error rate

3 confirmed errors / 96 items checked = **3.1%**.

## Validation after fixes

`checkgold.py cbam-carbon-border`: T 55, N 3, C 7, F 9, R 5, U 4; Q-facts in T: 6; quote fails none; unknown gids none; dup ids 0; grader ok. Version bumped sample-1 -> sample-2. QUESTION.txt unchanged.
