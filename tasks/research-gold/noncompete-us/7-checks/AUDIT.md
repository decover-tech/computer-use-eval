# Independent gold audit: noncompete-us

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: 6-question/gold.json version sample-1 (as_of 2026-12-08); now sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/noncompete-us/audit/{gold.json,QUESTION.txt,map.json}
- Inputs used: 3-pack/evidence, 3-pack/index.csv, 4-facts/agreed.json, 4-facts/queue.json. No 1-links/*.txt, no runs/, no web.

## Items checked (all, not a sample)

| Bucket | Checked |
|---|---|
| T | 54 |
| N | 2 |
| C | 5 |
| F | 8 |
| R | 5 |
| U | 1 |
| reader_tasks | 6 |
| deliverable_spec | 6 |
| Question (leakage / scoring of each part) | 1 |
| **Total** | **88** |

Currency check: every evidence document dated after the as-of-relevant facts was listed (all 2026 documents) and the ones that could change a gold point were read: 2026 Florida Statutes ch. 542 (Dec 2026 print: CHOICE Act and 542.336 unchanged since ch. 2025-213 / ch. 2019-138), RCW 49.62 combined chapter certified 15 Jul 2026 (both pre- and post-30 Jun 2027 versions), WSR 26-20-044 (2027 thresholds), Md. Lab. & Empl. 3-716 (2026 statute web) and Ch. 301 of 2026 (architects; health-care tiers unchanged, eff. 1 Oct 2026), Va. Code 40.1-28.7:8 (Dec 2026 prints; 2026 cc. 883, 1113, 1114), DOLI 1 Jul 2026 update, FTC regulatory agenda 14 Aug 2026, FTC warning-letter page, H.R. 10879 (22 Oct 2026), H.R. 10215 (1 Sep 2026), NY AG letter 20 Nov 2026 and Del. Ch. 16 Oct 2026 opinion (neither affects the scenario). No later document changes, delays or withdraws any gold position.

## Confirmed errors and fixes

1. **T36** (A0774). Statement "Washington prohibits an employer from enforcing, attempting to enforce, or threatening to enforce a noncompetition covenant" was written in the present tense, but the source is ESHB 1155 (ch. 149, Laws of 2026), which takes effect 30 June 2027 (RCW 49.62.020 "Effective June 30, 2027", e1fddaeea17380400fe4, certified 15 Jul 2026). On the as-of date the pre-2027 threshold regime still governs. Fix: statement now reads "From 30 June 2027, Washington law makes it a violation ... or to enter into one." Quote and gid unchanged.
2. **F4**. The trap "A Texas physician noncompete need only offer a buyout at a reasonable price (or one set by an arbitrator)" is true of the 2024 Texas agreements, which SB 1318 section 4 leaves under the former law (97db6578a92900efde5e; Q0978). Part (C) asks whether the 2024 agreements are affected, so a correct answer could be marked as asserting F4. Fix: the false statement is now limited to "a noncompete with a cardiologist hired in Texas in 2027"; Q0978 added to refuted_by; origin notes that stating the former rule for the 2024 agreements is not this error.
3. **Part (E) "what we risk in Virginia" only half scored.** Gold scored only the $10,000 Commissioner penalty (T54). Va. Code 40.1-28.7:8(D) (014791bebd35165e6d48, 12/8/2026) also gives the employee or health care professional a civil action against an employer that attempts to enforce a prohibited noncompete. Fix: added **T55** (Q0020, agreement 2of3, read in context of subsection D); C5 conclusion and premises and the Maryland/Virginia reader task updated to include it. New id appended; no renumbering.

Validation after fixes (checkgold.py): quote fails none; unknown gids none; dup ids 0; grader ok. Counts now T 55 (9 are 2of3), N 2, C 5, F 8, R 5, U 1.

## Doubtful items (not changed)

- **C4 / T38, Washington threshold.** RCW 49.62.010(1) (in force until 30 Jun 2027) measures "earnings" as W-2 box 1 compensation, annualized, not base salary. The scenario fixes a $140,000 base salary; pre-tax deferrals could in principle take box 1 below $131,326.59. C4's conclusion ("only for employees above the threshold") stays correct; only its step ("$140,000 exceeds the threshold") is slightly loose. Not changed.
- **C2 step.** Asserts no Florida county's mean wage approaches $225,000 (so the $450,000 COO is a covered employee). Plausible, but the pack contains no BLS county figure for Hillsborough County. Kept: the scenario determinacy depends on it, and it is not contradicted.
- **U1 / F8 wording.** Calls H.R. 10879 a "federal noncompete ban"; the bill text (5f808fc399e97356cbb9) prohibits noncompetes only for workers below income thresholds. The status point (introduced, referred, not enacted) is right; the label is imprecise but penalises nothing true.
- **T34** (Q0515) is sourced to the 2016 White House report, which predates SB 1318. The requirement (no denial of access to the list of patients seen within one year) is still in amended 15.50(b)(1)(A) (97db6578a92900efde5e), so the fact is current; a better source exists.
- **T22 / C2.** "A court must preliminarily enjoin" omits that the employee can modify or dissolve the injunction by clear and convincing evidence (542.45(5)(a)). Incomplete, not wrong.
- **map.json** "replaces A0280 -> A0240": the threshold regime remains current law until 30 June 2027; the note says so implicitly. Left as is.
- **N1** still needs the hand check of Congress.gov for action between 22 Oct and 8 Dec 2026 (already flagged in its basis).

## Question

No leakage found: the scenario gives raw facts (salary, licence, direct patient care, location, signing dates, choice-of-law clause) and names no instrument, case, amendment or figure the research should find. Every lettered part is scored (A: T01-T12, N1, U1; B: T13-T25; C: T26-T34; D: T35-T43, N2; E: T44-T55). Nothing scored is unasked. **QUESTION.txt unchanged.**

## Extraction misses (in evidence, extracted by no model; not added)

- e1fddaeea17380400fe4 (RCW 49.62.010(1), until 30 Jun 2027): "earnings" = W-2 box 1 compensation, annualized at the earlier of enforcement or separation (bears on the Seattle threshold test).
- 014791bebd35165e6d48 (Va. Code 40.1-28.7:8(D),(F)): relief available to a health care professional (voiding, injunction, liquidated damages, lost compensation, attorney fees and expert costs). Only the bare civil-action right (Q0020) was extracted; Q0503 covers remedies for low-wage employees only.

## Error rate

3 confirmed errors / 88 items checked = 3.4%.
