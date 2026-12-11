# Audit: rsv-prevention gold (sample-1 -> sample-2)

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold as_of: 2026-12-08
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv, 4-facts agreed/queue). For each item: later documents searched for the key names, numbers and programme rules (UKHSA/NHS letters and guidance up to 3 Dec 2026, Green Book 3 Jun 2026, MHRA/EMA/FDA safety documents up to 14 Sep 2026, US 2026 adult schedule, CDC/ACIP/Federal Register items to Dec 2026, STIKO/RKI documents up to Sep 2026, Eurosurveillance 3 Dec 2026). Quote context read for each cited gid. Scenario arithmetic rechecked (26+0 weeks on 8 Dec 2026 for a 16 Mar 2027 due date; 28 weeks on 22 Dec 2026; 12 weeks from 28 weeks to term).
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/rsv-prevention/audit/{gold.json,QUESTION.txt,map.json}

## Items checked

| Bucket | Checked |
|---|---|
| T | 53 |
| N | 2 |
| C | 6 |
| F | 7 |
| R | 4 |
| U | 2 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| Question (parts A-E and the deliverable sentence) | 1 |
| **Total** | **86** |

## Confirmed errors (fixed)

1. **T48 (stale product).** It said in-season newborns "should receive Beyfortus", citing STIKO's January 2025 recommendations (A0257). STIKO's September 2026 infant leaflet (doc d0c6db04, Sep 2026) recommends clesrovimab **or** nirsevimab (A1052, A1050). A correct current answer naming either antibody could have been marked as missing T48. Fix: T48 now cites Q1679 (2of3, same Sep 2026 doc): babies born in the October-March season should get passive immunisation as soon as possible after birth. A0257 stays as a premise of C6 for the discharge/U2 timing, which has not changed. map.json: added `replaces` Q1679 -> A0257.
2. **C3 (range unfair to a correct answer).** The conclusion put the GBS risk at "of the order of 7 to 25 extra cases per million doses". The pack also holds a national Scottish SCCS estimate of 46.1 excess cases per million RSVpreF doses (A0323, doc 3e0fee44, Vaccines, 24 Oct 2025), and UKHSA's current guidance gives 10-25 per million Abrysvo doses (A1153, doc e38fe812, 11 Aug 2026). An answer citing the Scottish figure was outside the gold range. Fix: the conclusion now reads "roughly 7 to 46 extra cases per million doses across studies (UKHSA's current figure for Abrysvo: 10 to 25 per million)". A1153 and A0323 were added to the premises and the step was updated. The benefit comparison still holds (1,128 admissions prevented per million doses is more than 20 times 46).
3. **reader_task "size of the GBS risk"**: same defect as C3 ("Roughly 7-25"). Fix: the answer now gives 7 to 46 across studies, with each estimate listed, and its `from` adds A1153 and A0323.
4. **R3**: same defect ("few to 25 extra cases per million"). Fix: changed to "few to several tens (about 7 to 46)", and A0323 added to its facts.
5. **C1 step (factual imprecision).** It said the mother's "lapse in eligibility after she turned 80". Under the original scheme, people who turned 80 in the first programme year stayed eligible until 31 August 2025 (A1263, doc f2984ccb, 24 Jun 2024). Her eligibility therefore lapsed on 1 September 2025, not when she turned 80 in March 2025. Fix: the step now says this. The conclusion is unchanged.
6. **Question part (B) (leakage by presupposition).** "how the US recommendation covering him has changed since he was vaccinated" told the reader that a change exists, which is a finding the research should make. Fix: it now reads "whether and how the US recommendation covering him has changed since he was vaccinated". The same points are still scored (T13, T14, T12, F3).

Error rate: 6 erroneous items out of 86 checked = **7.0%**. Items 2-4 share one root cause, so there are 4 distinct defects (4.7%).

## Checked and current (no change)

- England older adults: the 80+ extension from 1 Apr 2026 (doc 5a097de5, 2 Feb 2026) is confirmed by UKHSA guidance of 11 Aug 2026: no upper age limit, people not yet vaccinated "remain indefinitely eligible", Abrysvo only, a single dose, no revaccination. The vaccine has not changed for 2026.
- US: the 2026 adult schedule (one dose; 50-74 at increased risk and 75+; previously vaccinated: no additional doses) is consistent with later sources (CDC dashboard May 2026, LA County Oct 2026, CMS). No 2026 ACIP or CDC change to adult RSV was found. The 2026 ACIP and Federal Register items and the executive orders concern childhood schedules or meetings only. The schedule's 2026-27 RSV Addendum is not in the pack (see gaps).
- GBS regulatory actions (US label Jan 2025, MHRA DSU Jul 2025, EU ADR for Abrysvo and Arexvy): no later reversal. The FDA "insufficient to establish causal relationship" wording is still in the 12/2025 Abrysvo label, so U2 is genuinely unsettled.
- England maternal: offered in every pregnancy from 28 weeks to birth, year-round (UKHSA 11 Aug 2026; coverage report 3 Dec 2026). Infant mAb is still selective (2 groups) in the Aug 2026 guidance and the Sep 2026 EoE guideline, so N1 holds.
- Germany: the STIKO leaflet (Sep 2026) and RKI FAQ (Stand 15.09.2026) still have no maternal recommendation. No later German document is in the pack.

## Doubtful (not changed)

- **Deliverable "ordered by date, each with its date or time window"**: the father-in-law's correct action is "no further dose now". It has no natural date, so ordering the four actions does not have one fixed answer. The gold does not score the order position, so no change was made.
- **Maternal safety, preterm birth**: England data show no signal (T40, WHO WER Aug 2026). The US label keeps a 32-36 week restriction for a potential preterm-birth risk (T41), and a 2026 VAERS analysis (doc a061a781) "highlights the previously observed safety signal for preterm birth". This could be a U item ("whether a preterm-birth risk exists is not settled internationally"). It is left as is because England's position, which applies to the daughter, is determinate.
- **T11**: the statement extends Q1758 (the 75+ line) to the 50-74 group. The source text says the same for both groups, so it is supported, but it goes beyond the extracted statement.
- **T21**: the MHRA's preliminary 15-25 per million (Jul 2025) was later refined (final England SCCS 23 per million; UKHSA guidance 10-25 per million). The T is worded as "preliminary", so it stays true.
- **T06 / T08** overlap (both include the 55.7% second-season figure). This is not an error.
- **Scenario "his doctor confirms that this puts him at increased risk"** states the outcome of an eligibility test. It is kept because COPD-as-risk is what fixes one answer, and the reader would know it from their doctor.

## Extraction misses / gaps (not added)

- doc e38fe812 (UKHSA, 11 Aug 2026): "Current trial data shows protection from Abrysvo and Arexvy lasts for at least 24 months". This is a direct answer to part A's "for how long" and is not in agreed or queue.
- doc 4a2b47d7 (UKHSA surveillance, 13 Aug 2026): the UK four-nation meta-analysis gives VE of 74% in England and 75% pooled against RSV hospitalisation in 75-79 year-olds. This England programme figure is not extracted (only Q1859 "75% in the UK" from another doc).
- doc b6719973 (Eurosurveillance, 3 Dec 2026): maternal VE wanes with infant age (84.5% at 0-90 days, 54.7% at 91-182 days, 14.3% at 183-365 days; A0929-A0931). The facts are extracted but not used. They bear on part D: a mid-March baby meets its first full winter at about 7 months.
- EU action on Arexvy GBS (A0706 ADR added; A0097 PRAC causality) appears only in U2, not as a T for part C.
- The US 2026-27 RSV Addendum referenced by the 2026 schedule is not in the pack.

## Validation

`checkgold.py rsv-prevention`: Q-facts 5, T 53 / N 2 / C 6 / F 7 / R 4 / U 2, quote fails none, unknown gids none, 0 duplicate ids, grader ok. Version bumped to sample-2.
