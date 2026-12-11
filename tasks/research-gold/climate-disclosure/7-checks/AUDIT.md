# Gold audit: climate-disclosure (sample-2 -> sample-3)

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold as_of: 2026-12-07
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/climate-disclosure/audit/{gold.json,QUESTION.txt,map.json}
- Inputs used: 3-pack/evidence, 3-pack/index.csv, 3-pack/negative (only to check for later events and common wrong answers), 4-facts/agreed.json, queue.json. No 1-links answer files, no runs/, no web.

## Items checked (every item, not a sample)

| Bucket | Checked |
|---|---|
| T | 40 |
| N | 2 |
| C | 6 |
| F | 7 |
| R | 5 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **74** |

Currency was checked against the latest documents in the pack on each thread:
- SEC: Federal Register rescission proposal (06/03/2026, dated May 29 2026); Eighth Circuit orders of 05/21/2026 and 10/05/2026; secondary pages dated up to 7 Dec 2026 (negative/727ca0, f833a4), which still describe the rescission as proposed. No adopted rescission anywhere in the pack.
- California: Final Regulation Order (cb95cc), OAL approval and effective date of 12 Oct 2026 (2a2ebb, 1420f2), CARB 2026 reporting guidance (3148ba, 1 Sep 2026), CARB Board presentation (5e912a, 22 Oct 2026), Ninth Circuit opinion (2d3db8 / 318c83, 9 Nov 2026), and secondaries of 10, 18 and 24 Nov 2026 (negative/551df3, a09a17, f68f7c). No later change to the 10 Nov 2026 deadline, the fee notice date, the assurance statute, the penalty caps or the SB 261 injunction.
- EU: Directive (EU) 2026/470 full text (695fdc: Art 5(2)(b) thresholds, recital 31, Art 5 transposition), Delegated Regulation 2026/1563 (af0673), Commission page on entry into force (dbda7f), Taxonomy news of 26 Nov 2026. No later change to scope, dates or transposition deadline.
- Statutes: SB 219 text (3902f2) confirms the SB 253 assurance, Scope 3 penalty and $500,000 / $50,000 caps quoted from the 2023 bill pages are unchanged in the amended statute.

## Confirmed errors

| ID | What was wrong | Evidence | Fix |
|---|---|---|---|
| C1 | Said the Eighth Circuit case is "held in abeyance pending the SEC's next status report due by 31 December 2026". That is not what the court ordered. The abeyance lasts until the SEC reconsiders the rules by notice-and-comment rulemaking or renews its defence. The 31 Dec 2026 status report is only a periodic filing. As written, a judge could require an answer to tie the abeyance to the status report. | A179 (Nebraska AG letter quoting the 12 Sep 2025 order, doc 49777b, 3 Aug 2026); 8th Cir. order of 10/05/2026 (A533, doc dbdfa2) | Reworded C1: "held in abeyance until the SEC reconsiders the rules by notice-and-comment rulemaking or renews its defence, with the SEC's next status report due by 31 December 2026". The matching map.json note (A180 depends_on A533) and GOLD.md were changed to match. |

No other item was found stale, unsupported, wrong for the scenario or unfair to a correct answer.

**Error rate: 1 confirmed error / 74 items checked = 1.4%.**

## Doubtful items (not changed)

1. **T29 / T31 / C4 (assurance "from when").** The statute requires limited assurance "beginning in 2026". The 18 Nov and 24 Nov 2026 secondaries say limited assurance applies "beginning in 2027", because CARB used enforcement discretion for the 2026 cycle (T30). The gold covers both points, so it is correct. A grader should still accept an answer that says "the statute says 2026, but in practice it first applies to the 2027 report" as satisfying T29.
2. **C6, parenthetical "plus per-day violations for an unpaid fee".** §96075(a) assesses fee penalties "consistent with" HSC 38532, and HSC 38532 carries the $500,000 per-year cap. So it is unclear whether fee-payment violations sit inside or outside that cap. The §96074(c) late fee is expressly "in addition to any penalty". An answer that gives $500,000 as the overall cap should not be marked wrong. Left as is.
3. **C4 / T14 (fee).** The regulation assesses the fee on covered entities (SB 261) as well as reporting entities. The pack does not say whether CARB can collect the SB 261 part of the fee while SB 261 is enjoined. A Nov 2026 secondary (negative/f68f7c) quotes proposed flat fees of $3,106 for SB 253 and $1,403 for SB 261. The gold claims only the SB 253 fee, so it is consistent.
4. **N2.** A 24 Nov 2026 secondary (negative/f68f7c) says CARB "had proposed retaining November 10 as the annual deadline" for 2027 and later, in workshops. Nothing has been adopted, so N2 ("not yet set") stands. An answer that reports this as a proposal must not be penalised. N2 still NEEDS a hand check of CARB's rulemaking page.
5. **U2 against C5.** C5 says EU preparation "can stop", while U2 notes that this depends on national transposition by 19 March 2027, which is after FY2027 has already begun. The two items are consistent only if C5 is read on the assumption of timely transposition. Kept both.
6. **T26.** "Transpose Directive (EU) 2026/470 by 19 March 2027" is accurate only for Articles 1-3. Article 4 (CSDDD) has a 26 July 2028 deadline (Q429). This is correct for the CSRD point the scenario needs.
7. **T03.** The rescission is dated "proposed May 29, 2026", which is the release date. It was published in the Federal Register on 3 June 2026. Both dates are correct, and no F trap penalises either.
8. **Question wording.** The scenario puts the revenue and doing-business facts in the regulation's own terms ("gross receipts as reported to the FTB", "sales exceed the FTB's sales threshold") and states "not an insurer" / "not a bank or insurer". This hints at which elements the tests use. It is kept because the points need it to have a single correct answer (pass-2 rule 3).
9. **map.json "replaces A463 -> Q081".** The note calls doc 1a9087 "a July 2026 report". It is actually the Oregon State Treasury's comment letter to the SEC. This is cosmetic and was left unchanged.

## Extraction misses (in the evidence; no model extracted them)

- cb95cc (Final Regulation Order) §96072(a)(7)-(8): "doing business in California" = R&TC §23101(a) plus §23101(b)(1) or (b)(2), evaluated per entity. §96072(a)(13): "Revenue" = gross receipts under R&TC §25120(f)(2), evaluated per entity, with intercompany transactions within a combined reporting group excluded. These are the primary-law basis for C2/C3 (T09 rests on the Feb 2026 news release instead).
- 5e912a (CARB Board, 22 Oct 2026), "Next Steps": the subsequent regulation still awaits a public workshop, 45-day comment release and Board consideration. This is the basis for N2.
- 695fdc (Directive 2026/470) recital 31: Member States may exempt undertakings that drop out of scope from FY2025-2026 reporting. Not needed for this scenario.

## Question

Unchanged.

## Validation

`checkgold.py climate-disclosure`: T 40, N 2, C 6, F 7, R 5, U 3; quote fails none; unknown gids none; dup ids 0; grader ok. Version bumped to sample-3 (gold.json and GOLD.md header).
