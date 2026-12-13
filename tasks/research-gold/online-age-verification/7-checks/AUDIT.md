# Independent audit: online-age-verification

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> now **sample-2**
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/online-age-verification/audit/ (gold.json, QUESTION.txt, map.json)
- Validation after fixes: `method/checkgold.py online-age-verification` -> quote fails [], unknown gids [], dup ids 0, grader ok
- Not opened: 1-links/*.txt (except links.csv), runs/. No web, no OpenRouter, no paid scripts.

## Items checked (every item, not a sample)

| Bucket | Checked |
|---|---|
| T | 60 |
| N | 3 |
| C | 6 |
| F | 8 |
| R | 4 |
| U | 4 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **96** |

Every T fact's document exists in 3-pack/evidence/ (none of them is a dropped duplicate). For each item I searched the evidence for later documents (Australian Rules compilation and amending instrument, Strengthening Enforcement Act page, Online Safety Act compilation of 2 Dec 2026, High Court papers, UK EM / Ofcom 10 Dec 2026 consultation and rapid assessment, Commission DSA supervision page of 3 Dec 2026, French Senate report of 3 Dec 2026, Eleventh Circuit opinions of 14 and 15 Oct 2026, Fifth/Sixth Circuit filings, Louisiana ruling).

## Confirmed errors (fixed)

| ID | What was wrong | Evidence (doc, date) | Fix |
|---|---|---|---|
| T13 | The statement named a non-existent title ("Strengthening Enforcement for the Social Media Minimum Age Act 2026") and called it an Act. The quote is the bill summary. | 57590fc7 (APH bill page; assent 11 Sep 2026) | Reworded to the bill's actual title and the summary's words (amends the OSA 2021; expands information-gathering powers; increases civil penalties). |
| T14 | The statement added "by the Full Court" and "challenges ... to the social media minimum age law". Neither is in the quote. | 4fd16ae7 (HCA short particulars, Nov 2026) | Trimmed to the two case names and the hearing dates. The subject matter of the challenge stays with T15. |
| T27 | The statement added "on the under-16 restriction duties", which is not in the quote. | 44751e7e (Ofcom, 10 Dec 2026) | Trimmed to "draft guidance published 10 Dec 2026; responses close 27 Jan 2027". |
| T34 | The decision number, the date and "which barred under-15s" came from the page header, not from the A0776 quote ("Article 1 ... est contraire à la Constitution"). | ae51e2d7 and 4be9eaae (Conseil constitutionnel, 14 Aug 2026) | Re-based on agreed fact A0335 (press release, doc 4be9eaae, in the pack). That quote says Article 1 provided for barring under-15s from social networks. The decision number and date were dropped. Source fields were updated from index.csv. |
| T41 | The case name, decision date, "Texas" and what H.B. 1181 requires all came from the header and title. The quote says only that "H. B. 1181 triggers only intermediate scrutiny". | 6fda2b01 (SCOTUS, 27 Jun 2025) | Trimmed to the quote's content. T42 and R3 still carry the holding. |
| T46 | (a) "against Florida's HB3" is not in the quote, which comes from a Sixth Circuit Ohio motion citing "CCIA v. Uthmeier ... (same)". (b) The point is stale as the critical answer on Florida. On 14 Oct 2026 the Eleventh Circuit decided the appeal (doc 79523e87, 25-11881, p. 45): it affirmed standing and refused Younger abstention, held HB3 likely passes intermediate scrutiny, reversed the preliminary injunction as applied to CCIA's members, vacated it on the facial challenge, and remanded. A current correct answer would cite that ruling and need not mention the 2025 stay. | 05ea6de5 (11 Aug 2026), 79523e87 (14 Oct 2026) | Statement trimmed to the quote ("stayed the preliminary injunction in CCIA v. Uthmeier on 25 November 2025"). Importance lowered from critical to minor. No model extracted the Oct 2026 holding, so it cannot become a T fact (see Extraction misses). |
| C3 | The conclusion said the Commission "preliminarily found that an unchecked self-declared birth date fails that duty", where "that duty" is Art. 28(1). The Meta finding is a failure to "identify, assess and mitigate the risks" of under-13s accessing Instagram and Facebook. That is risk-assessment language, and the pack does not tie it to Art. 28(1). The app (12m EU users) is not shown to be in that regime. | 95f24de3 and 42c48e3b (Commission, 29 Apr 2026) | Reworded: the Commission preliminarily found Meta in breach of the DSA where under-13s could enter a false birth date with no effective check. Premise A0776 was replaced by A0335. |
| C5 | Florida was enforceable "because the Eleventh Circuit stayed the injunction". That reason is stale: the injunction was reversed and vacated on 14 Oct 2026. | 79523e87 (14 Oct 2026) | Reworded to "the preliminary injunction does not block it (stayed pending appeal)". The step notes the 14 Oct 2026 reversal and vacatur and that no model extracted it. The bottom line (enforceable now) is unchanged and correct. |
| reader_task 5 | Same stale reason as C5. | 79523e87 | The answer now says the injunction does not block enforcement (stayed by the Eleventh Circuit). This no longer reads as if the stay were the latest event. |

Consequential edits, not counted separately:
- F7 origin now records both events: stayed 25 Nov 2025, then reversed and vacated 14 Oct 2026.
- reader_task 4 `from` now also cites A0335.
- GOLD.md rows regenerated and its footnote updated.
- version is now sample-2.

QUESTION.txt is unchanged. map.json is unchanged: its first entry already records the 14 Oct 2026 reversal and that no model extracted it.

### Florida, Eleventh Circuit, 14 Oct 2026 (doc 79523e87): checked against the gold
The gold's position that Florida's HB3 can be enforced now is **correct and strengthened** by this ruling. The Eleventh Circuit:
- reversed the preliminary injunction as applied to CCIA's members;
- vacated it on the facial claim;
- held that HB3 likely survives intermediate scrutiny as a content-neutral regulation.

Nothing in the pack shows a later injunction on remand. A Dec 2026 secondary page (negative/b273e609) also says "Can be enforced ... reversed and vacated it on 14 Oct 2026". The gold was wrong only in giving the 2025 stay as the reason (fixed in C5, T46 and reader_task 5). The F7 trap stays valid.

The opinion also confirms the descriptions of HB3 in T44 and T45, which come from NetChoice's complaint: no accounts under 14, and parental consent at 14 and 15. These points have no item of their own because the audit found nothing wrong with them.

## Doubtful (not changed)

- **T31 / C3.** The guidelines recommend age estimation when the terms set a minimum age below 18 "due to identified risks to minors". The scenario does not say why the app's minimum age is 13. This is probably fine because the guidelines are the Art. 28 benchmark either way, but the trigger is not strictly fixed by the scenario.
- **T44, T45 and T48, T49.** These describe statutes through party filings: NetChoice's complaint for Florida, and Louisiana's appellate brief. They are accurate: the Eleventh Circuit opinion (79523e87, p. 5) and the Louisiana ruling (a1abd773) say the same.
- **T09.** "Subject to exceptions" is in the agreed fact's statement but not in the quote. It is harmless and accurate to s 63F, so it was left as is.
- **T12.** The bill title is the page subject (in the body as well as the header). The passage and assent details are in the quote. Left as is.
- **T11.** eSafety said it "aims to make a decision about any enforcement action by the middle of 2026". The evidence holds no later primary eSafety outcome. One secondary page (negative/8dfc0093, 10 Dec 2026) reports a first penalty against TikTok on 9 Dec 2026, for failing to produce documents. This is a possible hand check, and the statement's past tense is not wrong.
- **F2.** The increase is supported by the bill summary (Q0617) and the DDoC committee report (A0648). No primary text in the pack states the new maximum for s 63D. The trap marks only "still 30,000 units / A$49.5m" as false, which is fair.
- **T04, T05, C1 and the Australian Rules s 4A.** The recommender and logged-in condition was added by F2026L00370, which commenced on 26 Mar 2026 (b6118c46 endnotes). Before that date the Act's other limbs alone applied, so "binds us since 10 Dec 2025" still holds. Today the app meets s 4A through both its recommender feature and its logged-in feature (endless feed, feedback metrics).
- **N2.** The hand check of Légifrance for 3-12 Dec 2026 is still needed. The Senate report (315d0a4f) also notes that France's 2023 "majorité numérique" law (under-15 sign-up without parental consent) never applied, because its decree was not published. N2 and F5 are still correct.
- **U4.** No Fifth Circuit decision in NetChoice v. Murrill is in the pack. The latest is "fully briefed June 16, 2026" (05ea6de5) and a secondary status of 28 Oct 2026, "Louisiana appealed". U4 stands.

## Extraction misses (in evidence, extracted by no model, or only by one; not added)

- 79523e87 (CA11, 14 Oct 2026), p. 45: AFFIRM standing and Younger; REVERSE the preliminary injunction as applied to CCIA's members; VACATE it on the facial challenge; REMAND. Also p. 3 and p. 45: HB3 is likely content-neutral and satisfies intermediate scrutiny.
- 79523e87, p. 4: HB3's coverage test has four limbs: (1) at least 10% of daily active users under 16 spend an average of at least 2 hours a day; (2) users can upload or view others' content; (3) algorithms select content; (4) at least one addictive feature, such as infinite scrolling or personal interactive metrics. This is the test the scenario's "fifth of users under 16" fact targets.
- b6118c46 endnotes and c7fff32e: s 4A was inserted by F2026L00370, commencing 26 Mar 2026.
- 9880a962 (Ofcom, 10 Dec 2026), paras 4.41 and 4.56-4.57: Ofcom proposes that self-declaration and age inference are not HEAA at 16, for new or existing users. Inference may be used as an anti-circumvention tool.
- 315d0a4f (Senate, 3 Dec 2026): the Commission issued a detailed opinion on 7 Jul 2026 on France's notified text. The 2026 law is loi n° 2026-813 of 24 Aug 2026, promulgated without Article 1. The notification of 14 Sep 2026 is n° 2026/0500/FR1.
- e48753c8 (Commission DSA supervision page, 3 Dec 2026): "30.11.2026: Commission accepts Meta's commitments". A secondary page ties these commitments to Arts 16, 20 and 25, not to minors. This does not affect T32 or T33.

## Error rate

9 confirmed errors / 96 items checked = **9.4%**.
- 6 of the 9 are T statements that said more than their fact and quote (T13, T14, T27, T34, T41, T46). T46 was also stale.
- 1 is a conclusion that went beyond its premises (C3).
- 2 gave the stale Florida reason (C5, reader_task 5).
- No error changed a bottom-line answer.
