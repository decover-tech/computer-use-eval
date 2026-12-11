# Live check: t-plus-one-settlement

- Date checked: 2026-12-11
- Checker: model web check (Claude), not a human
- Gold as_of: 2026-12-08 (gold version sample-2 -> sample-3 after the N3 fix)

## N1: no UK temporary exemption for ETPs or Eurobonds

- Verdict: **CONFIRMED** (on the draft SI; the final SI could not be found as made)
- Sources:
  - HM Treasury, "Policy note – Mandating T+1 settlement in the UK", https://www.gov.uk/government/publications/accelerated-settlement-t1/policy-note-mandating-t1-settlement-in-the-uk (updated 20 Nov 2025). Quote: "The AST recommended temporary exemptions from the T+1 requirement for Eurobonds and exchange-traded products (ETPs) ... in the event that the UK moved to T+1 before the EU. As the UK and the EU are both committed to moving to T+1 on 11 October 2027, it was not considered necessary to provide these temporary exemptions in this SI."
  - Draft SI, The Central Securities Depositories (Amendment) (Intended Settlement Date) Regulations 2026, https://assets.publishing.service.gov.uk/media/691c8fab5a253e2c40d706f6/T+1_draft_SI.pdf (20 Nov 2025). New Art 5(2) exempts only privately negotiated transactions on a venue, bilaterally executed transactions reported to a venue, first-recording transactions, and securities financing transactions ("securities or commodities lending ... repurchase transactions"). No ETP or Eurobond exemption.
  - GOV.UK content API for the policy paper (https://www.gov.uk/api/content/government/publications/accelerated-settlement-t1): last change 2025-11-20; no final SI published there. Web searches found no made instrument; legislation.gov.uk and the Parliament SI tracker did not load for automated fetch (empty / 403).
- Note: the made SI's text could not be checked. If it is made later with an ETP exemption, that would be a change after as_of.
- Fix: none.

## N2: no US, EU, UK or Swiss T+0 mandate or date

- Verdict: **CONFIRMED**
- Sources:
  - SEC, "Petition for Rulemaking to request the implementation of T+0 (same-day) settlement for standard U.S. equities across all standard investment accounts, excluding margin accounts", File No. 4-944, https://www.sec.gov/rules-regulations/2026/10/petition-rulemaking-request-implementation-t0-same-day-settlement-standard-us-equities-across-all (19 Oct 2026). Rule type "Petition": a request to the SEC, not a rule or proposal.
  - EU/UK/CH: the live sources found (HMT draft SI above; ESMA final report on settlement discipline, Oct 2025, https://www.esma.europa.eu/sites/default/files/2025-10/ESMA74-2119945926-3430_Final_Report_-_CSDR_RTS_on_Settlement_Discipline_and_tools_to_improve_settlement_efficiency.pdf) set T+1 from 11 Oct 2027 and same-day allocation/confirmation duties, not T+0 settlement. No source found adopting a T+0 settlement requirement or date.
- Note: an answer that mentions the SEC T+0 petition is not contradicting N2 (a petition is not adoption).
- Fix: none.

## N3: Australia has not decided to move to T+1; any move would follow CHESS Release 2

- Verdict: **WRONG** (second clause). First clause (no decision) CONFIRMED.
- Sources:
  - Reuters, "New ASX boss wants to accelerate move to one-day settlement in Australia", via https://www.investing.com/news/stock-market-news/new-asx-boss-wants-to-accelerate-move-to-oneday-settlement-in-australia-4948314 (14 Oct 2026, before as_of). Quote (Attia): "I think it's too late. So I'm very willing to engage with the market to bring that forward"; article: the final CHESS upgrade is not due until 2029 "but Attia said a faster settlement period could be introduced beforehand." No date given. (Secondary source, used because it reports the CEO's statement directly.)
  - ASX Cash Equities Clearing and Settlement Advisory Group Communique, 9 Dec 2026 (meeting held 26 Nov 2026, before as_of; published after as_of), https://www.asx.com.au/content/dam/asx/about/advisory-group/advisory-group-communique-20261209.pdf. Quote: "ASX management provided an update on its plans to reconsider the timing of Australia's transition to a T+1 settlement cycle, in light of progress with the CHESS Project and international developments ... the sequencing of T+1 implementation alongside CHESS Release 2. ASX will undertake further industry consultation through the T+1 Working Group, with the proposed transition timeframe to be considered further by the Advisory Group in 2027."
  - Briefs.co, 19 Oct 2026, reporting Attia: "The discussions we've been having with market participants are not a question of whether we should do it or not ... The question is when." CHESS replacement keeps T+2 for now.
- Reasoning: by as_of, ASX's public position was no longer simply "after Release 2": the CEO said publicly (14 Oct 2026) that T+1 could come before the final CHESS upgrade, and ASX management was reconsidering timing at the 26 Nov 2026 meeting. No decision or date had been made.
- Fix (gold sample-2 -> sample-3):
  - N3 `must` narrowed to: "Australia has not decided to move to T+1 and has set no date for it." Basis appended with the live-check note.
  - Reader task "Say when Hong Kong, South Korea and Australia move to T+1": answer's Australia clause narrowed from "any move would come at least 12 months after CHESS Release 2" to "no decision or date (ASX's April 2026 basis put any move at least 12 months after CHESS Release 2)".
  - map.json: the A0709->A0708 note and the N3 absent note dated accordingly. GOLD.md kept in step.
  - Backups of the pre-check files: /private/tmp/claude-501/s/140619434523/scratchpad/t-plus-one-settlement/live/
  - checkgold.py: quote fails [], unknown gids [], dup ids 0, grader ok.
- Not changed, flagged for the lead: T41 (A0708) and T42 (A0709) state the 1 April 2026 position in the present tense ("ASX intends to proceed on the basis that ... after implementation of Release 2"; "T+1 go-live ... at least 12 months after the Release 2 go-live"). Their quotes are accurate for April 2026, but as of 8 Dec 2026 ASX was reconsidering that timing. Suggest dating them ("In its 1 April 2026 communique, ...") or lowering them to minor.

## Lead follow-up (T41, T42)
Both stated ASX's 1 April 2026 position in the present tense. By 8 Dec 2026 ASX had moved off it (see N3 above). Fix: dated to the April communique and downgraded from important to minor (weight 0), so an answer saying ASX is reconsidering the timing is not penalised.
