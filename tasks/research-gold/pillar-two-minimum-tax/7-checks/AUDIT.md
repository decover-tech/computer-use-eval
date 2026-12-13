# Independent gold audit: pillar-two-minimum-tax

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12). Result: sample-2.
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups (gold.json, QUESTION.txt, map.json): /private/tmp/claude-501/s/140619434523/scratchpad/pillar-two-minimum-tax/audit/
- Sources used: 3-pack/evidence, 3-pack/index.csv, 4-facts/agreed.json and queue.json. 1-links/*.txt and runs/ were not opened. No web, no paid scripts.

## Items checked

| Bucket | Checked | Confirmed errors |
|---|---|---|
| T | 52 | 1 (T04) |
| N | 2 | 0 |
| C | 6 | 2 (C1, C4) |
| F | 8 | 0 |
| R | 5 | 0 |
| U | 4 | 0 (U1 widened alongside the C4 fix) |
| reader_tasks | 6 | 2 (tasks 1 and 5) |
| deliverable_spec | 5 | 0 |
| **Total** | **88** | **5** |

Error rate: 5 / 88 = 5.7%. Three of the five errors are one defect: an end date that was later amended (T04, C1, reader task 1). The other two are one defect as well: C4 and reader task 5 overstate the timing of the simplified tests.

Every cited gid (T, C premises, F refuted_by/origin, R facts, U facts, reader_task from, and the gids named in N bases) resolves to a document that exists in 3-pack/evidence. None of them points to a dropped duplicate.

## Confirmed errors and fixes

1. **T04 (and C1, reader task 1, R1 facts, map): end date superseded.** T04 (Q1060) said the Transitional UTPR Safe Harbour covers fiscal years that "end before 31 December 2026". That is the July 2023 wording, which the source restates in its paragraph 1. The same document, OECD Administrative Guidance on the Transitional UTPR Safe Harbour for 52-53-week fiscal years (a297f821, approved 11 May 2026), amends the Transition Period to fiscal years that "end on or before 3 January 2027".
   Fix:
   - T04 now cites agreed fact A0764 (3of3), with that document's quote "This guidance clarifies that ... ends on or before 3 January 2027".
   - The C1 conclusion and step, the reader task 1 answer and the R1 facts were updated to match. Q1060 was replaced by A0764.
   - map.json: added "A0764 replaces Q1060", and the existing "A1082 replaces Q1060" entry now points to A0764.

   For this calendar-year group the outcome does not change (2025 is relieved either way). The gold still stated a superseded definition.
2. **C4 and reader task 5: simplified tests mis-timed and status overstated.**
   - C4 said the permanent Simplified ETR Safe Harbour becomes available "from 2027 (UK: periods beginning on or after 31 December 2026)", and reader task 5 said it "follows from 2027". Both the UK and the Irish texts also allow it for 2026 on coordination conditions. In the UK draft legislation (1ddb6ee1, updated 28 October 2026), paragraph 16(3)(a) is subject to "but see paragraph 18": an election is allowed for periods commencing on or after 31 December 2025 and before 31 December 2026 if conditions 1 to 3 are met. Section 111AKZG(2) of the Irish Finance (No. 2) Bill 2026 (2da3927f) does the same. The OECD webinar says the same (A0526, already a premise): "possible as from 2026 when no coordination issues arise". As written, the gold would treat a correct answer about 2026 as wrong.
   - C4 also said the transitional CbCR safe harbour is "now extended" to 2027. That extension is agreed at the OECD (January 2026 package) but in both countries it sits in unenacted texts: the UK draft legislation (Q0183) and the Irish Bill and Explanatory Memorandum (A0319).

   Fix:
   - C4 is reworded: the extension is described as "the January 2026 package extends ... (carried into UK draft legislation and the Irish Finance (No. 2) Bill 2026)", and the Simplified ETR Safe Harbour "applies as of 2027 ... and can be used for 2026 only where its coordination conditions are met".
   - Reader task 5 is changed to match.
   - U1 is widened to cover the other January 2026 package changes, including the CbCR extension, and now also cites A0319 and Q0183.

   No new facts were needed.

## Checks that passed (summary)

- **Current as of 2026-12-12.** I searched the whole pack for later documents on each point:
  - C-519/25: only the July 2025 summary of the reference and the Cologne judgment mention it. There is no Advocate General opinion and no judgment.
  - Section 899: the enacted text of PL 119-21 (83eafa6a, 3c06ce3b) has no section 899 or "unfair foreign tax" provision. Only the House-engrossed H.R. 1 (0be966ae) has it, and F8 already uses it as the trap's origin.
  - Revenue estimate: the July 2026 EIA update (91–155 bn) is the latest. The October 2026 Inclusive Framework statement mentions an "updated impact assessment" but gives no new figure.
  - GIR transitional approaches (HMRC b45b63f4, Revenue f975ed4b) are still limited to deadlines no later than 31 December 2026.
  - The GIR-MCAA signatory list of 3 December 2026 does not include the United States.
  - No document records enactment of the Irish Finance (No. 2) Act 2026 or of UK Finance Bill 2026-27 (OOTLAR of 5 November 2026 still says "will introduce").
  - The Irish TIR guide (December 2026) confirms the 15-month, 18-month and 30 June 2026 dates and the activation requirement.
- **Arithmetic:**
  - The 2024 return was the first period (filed by 30 June 2026), so 2025 is a later period: 31 Dec 2025 + 15 months = 31 March 2027, and 2026 gives 31 March 2028.
  - The UK payment date is the later of 30 June 2026 and 15 months after the period end, which is 31 March 2027.
  - The US rate of 21% meets the 20% test.
  - Calendar 2027 begins on or before 31 Dec 2027 and ends before 30 June 2029.
- **Rates:** 16% (2025) and 17% (2026 and 2027) for the CbCR safe harbour are confirmed by the OECD FAQ (e00b5f9c, "17% in 2026 and 2027") and the OECD webinar ("same rate (17%)"), as well as by the Dutch source used for T23.
- **Question:** the scenario gives raw facts (21% statutory rate, USD 6 bn revenue, calendar years, 2024 filed by 30 June 2026), not the conclusions of the tests. All five parts are scored (T, C, U, N and F across A to E), and so are the five-action deliverable and the unsettled-points request. Wording in (D) ("retaliatory tax") and (B) ("simplified tests") names a category, not an instrument, so it is acceptable.

## Doubtful (not changed)

- **F1**: "the transitional CbCR safe harbour ends with FYs beginning on or before 31 Dec 2026, so it cannot be used for 2027". Under UK law in force on 12 Dec 2026 the cut-off is still 31 Dec 2026, because the extension is in draft. The trap's claim that it "cannot be used for 2027" is still false: the extension is agreed and in both governments' bills before FY2027 begins. U1 now protects an answer that says the extension is not yet enacted.
- **N1**: the absence of the US is proven only up to 3 December 2026, the date of the signatory list. Signatures between 3 and 12 December are not covered, and the pack has no bilateral US qualifying competent authority agreement. The basis already says this. HAND-CHECK suggested.
- **T40** (A0910): describes the proposed section 899 in the present tense ("takes aim at"). It was never enacted, and the gold makes that clear (T42, N2, F8). It is kept as a description of what was proposed.
- **E coverage**: the Cologne Finance Court (05f6f1a1, 24 June 2026) dismissed as inadmissible a claim that the German minimum tax law is unenforceable because Directive 2022/2523 is invalid. It allowed an appeal. Agreed facts A0039 and A0040 cover this, but the gold does not use them. It answers "courts asked to invalidate the EU rules" and would be a valid addition. It is not added: the Fugro and Belgian (C-519/25) cases already answer part E, and the omission marks no correct answer wrong.
- **U2**: the pack has no list of activated exchange relationships, so whether the UK-Ireland exchange is in effect by 31 March 2027 remains open. Kept.

## Extraction misses (in evidence, no agreed or queue fact)

- 0622584e (Revenue TIR/NOF user guide, Dec 2026) §2.4 and §2.5: where the TIR is filed abroad, the Irish constituent entity or designated local entity must submit an annual Notification of Filer by the specified return date (for 2025, 31 March 2027). The only queue fact, Q0057, mentions NOF penalties alone. C5 and part C cannot score this filing.
- 1ddb6ee1 paragraph 18 (UK) and 2da3927f s.111AKZG(2) (Ireland): the specific conditions for electing the Simplified ETR Safe Harbour for 2026. Only general facts were extracted (A0526, Q1025, Q1026).
- 05f6f1a1: the appeal is pending before the Bundesfinanzhof under I R 12/26. This is only a single-model fact.

## Validation

`~/.cueval/venv/bin/python method/checkgold.py pillar-two-minimum-tax` gives: Q-facts 18, T 52, N 2, C 6, F 8, R 5, U 4, quote fails [], unknown gids [], dup ids 0, grader ok. Version bumped to sample-2. QUESTION.txt is unchanged. GOLD.md is updated (T04, C1, C4, U1, reader tasks 1 and 5, header). No ids were renumbered.
