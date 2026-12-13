# Live check: genai-privilege-courts

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold: sample-2 -> sample-3 (T43 fairness fix). Pre-check backups: /private/tmp/claude-501/s/140619434523/scratchpad/genai-privilege-courts/live/
- Validation: `checkgold.py genai-privilege-courts` -> quote fails [], unknown gids [], dup ids 0, grader ok.

## N1: no AI-evidence Federal Rule in force or out for comment
**Verdict: CONFIRMED.**
- uscourts.gov "Pending Rules and Forms Amendments" (live 2026-12-13; latest cited material Sept 2026 Standing Committee report, revised 27 Aug 2026): the only Evidence Rules in the pipeline are "Evidence Rules 104 and 902" (effective no earlier than 1 Dec 2028). The 1 Dec 2027 group has no Evidence Rule; footnote: "the proposed amendments to Evidence Rule 609 were withdrawn". Rule 707 is not listed. https://www.uscourts.gov/forms-rules/pending-rules-and-forms-amendments
- Advisory Committee on Evidence Rules agenda book for 15 Oct 2026 (file created 22 Sep 2026), pending-amendments chart "Revised September 2, 2026" (pp. 120-125): lists EV 801 (Dec 2027 group), EV 104 and EV 902 ("Published for public comment (Aug 2026 – Feb 2027)"); no Rule 707 entry. Minutes of 7 May 2026 reproduced at pp. 26-27: "the question for the Committee was whether to republish a revised version of Rule 707 for additional public comment, or to table further consideration ... Committee members then unanimously agreed that discussions regarding Rule 707 should continue at the Fall 2026 mini-conference". https://www.uscourts.gov/sites/default/files/document/2026-10_evidence_rules_agenda_book_9-23_final.pdf
- Outcome of the 15 Oct 2026 meeting: no official minutes are posted (uscourts agenda-books page lists nothing for Evidence after Oct 2026 and no Jan 2027 Standing Committee book). Secondary reports conflict; none reports a vote to republish. Even a republication vote could not put Rule 707 out for comment before Standing Committee approval (June 2027), so N1 holds either way.
- Fix: none.

## N2: no federal appellate ruling on privilege/work product for a party's own AI chats
**Verdict: CONFIRMED** (negative proved only as far as current reporting goes).
- Bloomberg Law, "Don't Wait for Appellate Courts to Set Your AI Discovery Tactics", 11 Sep 2026: "Because these discovery issues are being litigated now, no appellate court has yet had the opportunity to weigh in." https://news.bloomberglaw.com/litigation/dont-wait-for-appellate-courts-to-set-your-ai-discovery-tactics
- Debevoise, 28 Oct 2026 (Fontainebleau v. Botach, S.D. Fla. 21 Oct 2026) discusses only district-court rulings. https://www.debevoise.com/insights/publications/2026/10/ai-chats-may-be-work-product-even-when-lawyers
- Searches for Ninth, Second or Fifth Circuit (or any circuit) rulings through Dec 2026 found none; Heppner has no reported appellate decision.
- Fix: none.

## T43: current Rule 707 schedule
**Verdict: WRONG as a statement of the current schedule (overtaken before as_of, by the chart revised 2 Sep 2026); still true as a lower bound.** Fixed as a fairness fix (below).
- The Oct/Nov 2025 charts listed Rule 707 at "Effective (no earlier than) December 1, 2027". The chart "Revised September 2, 2026" (Oct 2026 Evidence agenda book, pp. 120-125) and the live uscourts pending-amendments page no longer list Rule 707 in any group. Quote (agenda book p. 121): "Effective (no earlier than) December 1, 2027 ... Approved by Standing Committee (June 2026 unless otherwise noted)" with no Rule 707 among the Evidence entries.
- Timing logic stated by the Committee chair at the same meeting for the companion AI rule: "Rule 901(c) would not go into effect until December 1, 2028 – even if published this summer" (agenda book p. 20 of 221, minutes of the 7 May 2026 meeting). By the same cycle, a Rule 707 republished in Aug 2027 could not take effect before 1 Dec 2029 (inference, not a published date). Secondary source (Redgrave LLP) says the earliest publication of any AI evidence amendment slips to August 2027.
- Position on 12 Dec 2026: Rule 707 has no scheduled effective date; it is off the pending list and under study. 1 Dec 2027 remains true only as a lower bound. In all readings it cannot apply at a September 2027 trial.

## SB 574 (record only; not scored)
**Verdict: recorded.** Holland & Knight, 1 Oct 2026: "California Gov. Gavin Newsom signed Senate Bill (SB) 574 on September 30, 2026." and "Effective January 1, 2027". https://www.hklaw.com/en/insights/publications/2026/10/california-enacts-rules-governing-lawyers-use-of-generative-ai . Secondary sources give Chapter 858, Statutes of 2026 (leginfo and CalMatters returned 403, so the chapter number is unverified). Consistent with the audit: chaptered 30 Sep 2026; in force 1 Jan 2027, i.e. after as_of. T23/T34 (status not scored) need no change.

## Fairness fixes
- **T43** (critical, part D). Old statement: "The rules committees listed proposed Rule 707 with an effective date of no earlier than 1 December 2027." It rewarded the overtaken 2025 projection (map.json marks Q0773 as replaced by Q0718). New statement (gid Q0773 and quote unchanged; the 2026 non-approval rests on Q0718): "Proposed Rule 707 cannot be in force for the September 2027 trial: the rules committees' 2025 schedule listed it as effective no earlier than 1 December 2027, and because it was not approved in 2026 any effective date is later still. Credit an answer that gives 1 December 2027 as the original or earliest possible date, or that gives the current position (the date has slipped, no effective date is set, or Rule 707 is no longer on the committees' pending-amendments list); stating the 1 December 2027 figure is not required." Importance unchanged.
- Sweep of other items for penalising the current schedule: F4 (approved, takes effect 1 Dec 2027) and F5 (in force 1 Dec 2026) are hit only by false claims; R2, U2, N1, C5 ("even the original schedule gave it an earliest effective date of 1 December 2027") and reader task 5 ("could not take effect before 1 December 2027") are all true under the current position. No other change needed.
- GOLD.md updated to match; map.json Q0773->Q0718 note extended with the live-check finding; version sample-3.
