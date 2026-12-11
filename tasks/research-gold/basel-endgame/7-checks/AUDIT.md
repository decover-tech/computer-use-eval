# Gold audit: basel-endgame

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-08) -> fixed version sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/basel-endgame/audit/{gold.json,QUESTION.txt,map.json}
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv; negative/ only for traps), 4-facts/agreed.json and queue.json. Later documents searched for: FDIC testimony 1 Dec 2026, Fed meeting notice dated 3 Dec 2026 and recent-postings page, SCB final rule (FR 2 Oct 2026), FCA/PRA Regulatory Initiatives Grid Nov 2026, Woods letter 25 Jun 2026, PRA Rulebook CRR Instrument 2026 (pra2026-1), EBA no-action letter / FRTB note (Aug 2026), Commission banking competitiveness report 17 Jul 2026, Commission Q&A 4 Jun 2026, BCBS monitoring Sep 2026, Better Markets 1 and 8 Dec 2026 (negative).

## Items checked

| Bucket | Checked |
|---|---|
| T | 51 |
| N | 2 |
| C | 6 |
| F | 9 |
| R | 4 |
| U | 3 |
| reader_tasks | 7 |
| deliverable_spec | 6 |
| **Total** | **88** |

Question: checked for leakage and scoring coverage; unchanged.

## Confirmed errors (fixed)

1. **T09** - statement truncated the matter being considered. Source (Fed recent postings, entry dated 3 Dec 2026, and the meeting notice "Dated: 12/3/2026", doc 668daa4c50c662d53bd4) reads "...for the largest, most internationally active banking organizations *and for other banking organizations subject to the capital rule*, as well as to make adjustments to the surcharge...". The omitted part is the one that covers the reader's Category III firm. Fix: T09 now cites Q1197 (2of3, same wording read in context on the notice page) with the full matter; Q2210 replaced by Q1197 in C1, F1, U1, reader task 1 and map.json.
2. **C3** - conclusion "No change to US leverage requirements affects the holding company" was unqualified. The pending standardized-approach proposal (Federal Register 27 Mar 2026, doc 52069c415b37e116a0ce) would apply a 40 percent credit conversion factor to non-unconditionally-cancelable commitments in total leverage exposure for the supplementary leverage ratio, which reaches a Category III firm; an answer saying so is correct. Fix: conclusion now says "No adopted change"; step explains the pending proposal. (Not added as a T fact: no model extracted it.)
3. **N1 basis** - said the meeting notice was "posted on 2 December 2026"; the notice is dated 3 December 2026 (2 Dec is a different, closed-meeting notice). Fix: basis and map.json note corrected. The absence itself still holds (no final rule in the pack before 8 Dec; still NEEDS a hand check).

Error rate: 3 / 88 = 3.4%.

## Verified as current and correct (highlights)

- US: no final rule as of 8 Dec 2026 (FDIC 1 Dec testimony; meeting notice 3 Dec for 10 Dec). Market risk scope $5bn trading (holding company at $8bn in scope); CVA needs $1tn notional (out of scope at $300bn); AOCI recognition with five-year transition; -3.0% CET1 for Category III/IV matches both the Fed memo and the Federal Register preamble.
- SCB: final rule FR 2 Oct 2026, effective 1 Dec 2026: current buffer kept until a new one effective 1 Jan 2028 (2027 test alone, 225.8(f)(5)); averaging of 2027+2028 tests from 1 Jan 2029. No later change in the pack.
- EU: Art. 465(1) factors 60/65/70% for 2027-29, 72.5% from 2030; FRTB from 1 Jan 2027, Art. 461a deferral exhausted; Delegated Reg. 2026/1221 in OJ 1 Sep 2026, applies 1 Jan 2027, relief to 31 Dec 2029.
- UK: leverage thresholds GBP 75bn retail deposits (3-year average, from 1 Jan 2026) / GBP 10bn non-UK assets; 3.25% expectation; Basel 3.1 from 1 Jan 2027; PRA rule 2A/5 of pra2026-1 confirms 60% (2027), 65%, 70%, 72.5% and that the floor applies to a ring-fenced body (individual or sub-consolidated), which cannot use the international subsidiary approach. Grid (Nov 2026): leverage package consultation only in early 2027 (U3 holds).

## Doubtful (not changed)

- **C1** calls the revised US market risk rule "expected-shortfall"; the proposal has both a new standardized measure and an ES-based models measure. An answer naming the standardized measure is not wrong; the C1 wording is loose but the scored point (the rule reaches the firm) is right.
- **T49** (PRA "<1%" from PS9/24, Sep 2024) as "most recent": PS1/26 (Jan 2026) and the FPC capital-review FSIF were dropped from the pack, so a later PRA/FPC figure cannot be ruled out. Secondary coverage of PS1/26 in negative/ shows no new estimate.
- **T47/T48** (EBA CRR3/CRD6 dashboard, Dec 2025 data): the dashboard is published twice a year; a later release with June 2026 data may exist but is not in the pack.
- **T51** (BCBS EUR 1.4bn shortfall): arguably not asked by part E (which asks for the change in requirements); kept as minor.
- **U coverage**: the Commission's 17 Jul 2026 competitiveness report lists output-floor scope, single-stack application and individual-level application as issues for the Q1 2027 legislative proposal, so the EU output floor itself (not only post-2029 market risk) is open to change. Not added because no extracted fact states it as a planned change.
- **F6** bundles "GBP 50bn (or GBP 70bn)" with "so the UK bank is in scope"; the GBP 70bn variant would not put a GBP 60bn bank in scope, so that half rarely triggers. Harmless.

## Extraction misses (no model extracted; not added)

- 52069c415b37e116a0ce (FR 27 Mar 2026, standardized-approach proposal): 40% CCF for commitments in SLR total leverage exposure.
- 41a9ed02f60c3ddc3e76 (FR 27 Mar 2026, Cat I/II proposal): current market-risk threshold is $1bn trading activity (so the holding company is already under today's market risk rule).
- 26c8ac5e7daad880d035 (pra2026-1): Required Level of Own Funds rule 2A/5 and Permission 5.1 (floor factors 60/65/70%; ring-fenced bodies excluded from the international subsidiary approach). Already noted in map.json for the factors.
- 668daa4c50c662d53bd4 / b526993e50fc827c606e: the 10 Dec meeting also covers GSIB surcharge adjustments (not needed for this reader).
- aa1a398b6fa6423230ce (Commission report 17 Jul 2026): output-floor issues flagged for review.

## Validation

`checkgold.py basel-endgame`: T 51, N 2, C 6, F 9, R 4, U 3; quote fails none; unknown gids none; dup ids 0; grader ok. Version bumped to sample-2. GOLD.md regenerated from gold.json.
