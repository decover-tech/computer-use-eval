# Independent audit: genai-privilege-courts

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> now sample-2
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/genai-privilege-courts/audit/{gold.json,QUESTION.txt,map.json}
- Not opened: 1-links/*.txt, links.csv (not needed), runs/. No web, no OpenRouter, no paid scripts.
- Validation after fixes: `checkgold.py genai-privilege-courts` -> quote fails [], unknown gids [], dup ids 0, grader ok.

## Items checked (every item, not a sample)

| Bucket | Checked |
|---|---|
| T | 52 |
| N | 2 |
| C | 6 |
| F | 8 |
| R | 4 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **86** |

Also checked: QUESTION.txt (leakage, scoring of every part), map.json. All 52 T documents exist in 3-pack/evidence and their metadata matches index.csv (bucket "evidence"; none point at a dropped duplicate). No T source is dated after as_of (latest: D. Conn. 20 Nov 2026).

Currency checks run against the latest pack documents: Rule 707 (Oct 2026 agenda books db9539/f39aba, Oct 2026 appellate book aff647, Sept 2026 Standing Committee report 1435ae, uscourts rules-suggestions page e00432 listing Rule 707 suggestions "Pending consideration" through 3 Dec 2026, published-for-comment page cb6f03); Heppner (docket d5bef5 shows only 2025 entries; post-trial reply d06343 of 7 Aug 2026; no later ruling in pack); Tremblay/Concord (no later N.D. Cal. ruling changes the counsel-prompt holdings; the 2026 N.D. Cal. orders in the pack are Kadrey/Chicken Soup v. Meta and a Concord preservation order); Judge Lee (31 Aug 2026 order a0756e is the latest); CA Practical Guidance (14 May 2026 version is current; resources page c23e47 confirms); SB 574 (see below).

## Confirmed errors (6) and fixes

1. **T23** (B). It stated SB 574's confidentiality duty as current law ("SB 574 (2026) provides that an attorney ... must not"), saying nothing about whether the bill is in force. The extracted facts support only that the bill was enrolled on 4 Sep 2026 (Q0734; b3329e bill text, version "09/04/26 - Enrolled"). The chaptering (30 Sep 2026) appears only in the version list of the unextracted bill analysis 2df2af (dated 16 Sep 2026, archived 5 Oct 2026). No pack document gives an effective date. Fix: the statement now reads "SB 574 (enrolled 4 Sep 2026) adds B&P Code 6068.1 ... (whether the bill is already in force is not scored)". Importance went from important to minor.
2. **T34** (C). Same defect, and it was worse here: part C asks what we "must certify", and this item scored SB 574's court-disclosure duty as a current obligation. The pack also does not settle whether "the court" in 6068.1(a)(3)(C) covers federal filings. Fix: the statement is now neutral on status, with "(whether the bill is already in force is not scored)". Importance went from important to minor.
3. **C3** (B). The step said "California guidance and SB 574 bar confidential inputs", which treats SB 574 as in force without support. Fix: A436 is removed from the premises and the step now rests on the protective-order rulings (Q0261, Q0009), the 2026 State Bar guidance (A372) and Heppner's confidentiality holding (A214). The conclusion is unchanged.
4. **T28** (C). The quote ("Here, it was the attorneys' signing and filing of briefs ...") comes from the court-staff summary of Lnu v. Blanche (c0be6a, 3 Jun 2026), which the document marks as "no part of the opinion of the court". The statement said "the court held". Fix: T28 now cites Q0783, a sentence from the opinion itself: "We do not sanction Sethi and Rounds for the simple fact that they or their subordinates used generative AI." The statement was adjusted to match. F7, C4 and R4 now cite Q0783 instead of Q0784, and map.json records the switch.
5. **C4** (C). The conclusion "Exposure for a fabricated citation falls on the signing lawyers, not on the client's purse" overstates what its own premise shows. The same Couvrette passage (d3bf04, D. Or. 12 Dec 2025) that denies fees against the represented plaintiffs under Rule 11(c)(5) goes on to say "Plaintiffs are still in hot water": the restriction does not limit sanctions with "collateral financial consequences upon a party". The court also struck the plaintiffs' briefs (A513). Part C asks what the client risks, so the gold gave a one-sided answer. Fix: the conclusion now says Rule 11 money sanctions fall on the lawyers but the client can still suffer non-monetary sanctions such as stricken briefs. A513 is added as a premise.
6. **C5 and reader_task 5** (D). "The AI similarity report will be tested under the existing rules (Rule 702 when AI is used by a testifying expert)" misapplies its premise. The defendant will offer the report without an expert. The same committee report behind Q0285 (5836d2, June 2026 agenda book, p. 529) says "Rule 702 is not clearly applicable if the AI output is admitted without any expert testimony", and that gap is exactly what Rule 707 is designed to fill (A103). Fix: the conclusion and the reader-task answer now say that Rule 707 is the rule aimed at AI evidence offered without an expert and is not approved, and that even the original schedule gave it an earliest effective date (1 Dec 2027) after the trial. They also say that Rule 702 governs AI only when a testifying expert uses it. A103 is added as a premise.

Error rate: 6 confirmed errors / 86 items checked = **7.0%**.

## SB 574 check (topic-specific instruction)

- After the fixes, no item treats SB 574 as either in force or not in force. T23 and T34 say "enrolled 4 Sep 2026" and state that in-force status is not scored. C3 no longer relies on it. No F, R, N or U item mentions SB 574, so an answer that calls it "signed 30 Sep 2026, effective 1 Jan 2027" or an answer that calls it "enrolled/pending" loses nothing.
- The question does not name SB 574 or require it. Part B is fully scored by the court protective-order terms (T18 to T20) and the State Bar guidance (T21). Part C is fully scored by Judge Lee's order (T24 to T26), the Ninth Circuit note (T27) and the sanctions items. With both SB 574 items minor, an answer that leaves SB 574 out loses only minor points.
- Q0739 (SB 574's CCP 128.7 bar on monetary sanctions against a represented party) is a state-court rule and is correctly unused. F6 and C4 rest on federal Rule 11(c)(5).

## Doubtful (not changed)

- **T43** (critical). "Listed ... effective date of no earlier than 1 December 2027" comes from the Oct 2025 pending-rules chart (bd4948). map.json marks Q0773 as overtaken, and F4 cites it as the origin of a wrong answer. The statement is still true as a lower bound, and the trial-date logic in C5 holds. Still, a judge could read T43 as rewarding the stale projection, and an answer saying the earliest date is now later would not contradict it. I left it unchanged and reworded C5 to call it "the original schedule".
- **T22 / T52** (ABA Formal Op. 512, important/minor). The scenario makes California the binding regime ("rules that bind us", "what the State Bar of California expects"), and ABA 512 does not bind these lawyers. A focused answer built only on the CA guidance would lose T22. This is a possible rule-2 (necessity) issue, not a factual error.
- **C6**: it says the subscription share "cannot be billed as a cost", but the guidance says such fees "typically constitute overhead ... should be absorbed" (Q0608). The wording is slightly stronger than the source. I left it because a judge would treat the two as equivalent.
- **C1 / reader_task 1**: "the bare count of failed prompts ... may be compelled". Concord (f11f0a, 12 Oct 2025) compelled counts on a fairness waiver ("if Publishers are supplying the numerator, Anthropic is entitled to discover the denominator"), but it denied Interrogatory 5 as veering close to opinion work product. The hedge "may" fits the source, but the answer is less determinate than the rest of C1.
- **N1, N2**: these still need the hand checks recorded in their basis fields (outcome of the 15 Oct 2026 Evidence Rules meeting, and whether any appellate court has ruled on AI privilege or work product). Nothing in the pack contradicts either. The rules-suggestions page (e00432, entries to 3 Dec 2026) lists Rule 707 only as "Pending consideration", which is consistent with N1.

## Extraction misses (evidence text no model extracted; not added to gold)

- 2df2af (SB 574 bill analysis): the version list shows "09/30/26 - Chaptered". No document in the pack states an effective date.
- 5836d2 / b6c8bc (Evidence Rules Committee report, May 2026): "Rule 702 is not clearly applicable if the AI output is admitted without any expert testimony". This is the direct support for the no-expert gap in part D.
- d3bf04 (Couvrette): Rule 11's restriction "does not limit the court's power to impose sanctions or remedial orders that may have collateral financial consequences upon a party". A513 and A515, which are extracted, carry the consequence.
- 7bb436 (S.D. Fla., 21 Oct 2026): this order reads Heppner as not making all materials a represented party prepares independently categorically unprotected, because Rule 26(b)(3)(A) covers materials prepared "by or for another party". It adds to the U1 split.
- c23e47 (State Bar resources page) lists 2026 public comment on "Proposed Amendments to the Rules of Professional Conduct Related to Artificial Intelligence". Its status is not in the pack, so it is not needed for the gold.

## Question

Unchanged. No leakage found: it names no case, rule number, guidance or bill, and the scenario gives raw facts (counsel-directed testing, no investigators, lawyers not testifying, CEO acting on his own, a vendor contract barring storage, training and disclosure). Every lettered part is scored by at least one T or C item.
