# Independent audit: guaranteed-income-trials

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12). Result: sample-2.
- Method: method/GOLD_AUDIT.md, with GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md. Worked only from 3-pack/evidence, 3-pack/index.csv, 4-facts/agreed.json, queue.json, single.json (leads only). Did not open 1-links/*.txt (except links.csv) or runs/. No web, no paid scripts.
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/guaranteed-income-trials/audit/ (gold.json, QUESTION.txt, map.json).
- Validation after fixes: `checkgold.py guaranteed-income-trials` reports T 46, N 1, C 6, F 6, R 4, U 4; quote fails none; unknown gids none; dup ids 0; grader ok.

## Items checked

| Bucket | Checked |
|---|---|
| T | 49 |
| N | 1 |
| C | 6 |
| F | 6 |
| R | 4 |
| U | 4 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| question | 1 |
| **Total** | **82** |

Every cited gid (49 T gids plus the gids in C, F, R, U and reader_tasks) resolves to a document present in 3-pack/evidence. No T cites a fact whose document was dropped.

Currency checks (the latest document in the pack for each point):
- Kansas: HB 2101 session law (7a78190a) and enrolled bill (27281653). The bill pages (18669a3e, 7039f944) say "Became law without signature". No later Kansas amendment is in the pack, so N1 keeps its hand-check flag.
- Cook County: the county Promise page (f75ffb2d; FY2027 $12.5M, approved Nov 2026; design due early 2027) replaces the ARPA page (f225af8d; FY2026 $7.5M; design due mid to late 2026). The FY2027 budget documents (0830b63d, df72b8f1) agree.
- US employment: w32719 revised August 2026 (4.2 pp, $1,900) replaces the July 2024 versions (81df1301 and fded6aab). w35589 (August 2026) covers household spillovers.
- US health: w32711 has a revision date of August 2026 on its NBER page (ac78cb60), and d701ff38 is the same paper.
- Germany: the INET March 2026 working paper (aadf4f8b) replaces the June 2025 version (16ab3b4e); both give the same headline numbers. The DIW DP 2129 (March 2026) is the source for mental health.
- Baby's First Years (BFY): EEG at age 4 (Jan 2026), JAMA Pediatrics health paper (June 2025), Nature Human Behaviour epigenetics paper (Sept 2026), SAP (July 2026). The pack has no age-6 or age-8 results (U2 holds).
- Kenya GE: an Econometrica correction appeared in November 2026 (079d5986). Its content is not in the pack (only citation metadata), so U1 holds.

## Confirmed errors (8)

| # | Item | What was wrong | Evidence | Fix |
|---|---|---|---|---|
| 1 | T22 | Scores something the question does not ask. The German trial's fall in government revenue (about 90 euro a month) is not employment, hours, earnings or household income, which is all part (B) asks for. A focused answer would lose the point. | Question part (B); aadf4f8b (28 Mar 2026) | Removed |
| 2 | T23 | Same problem: a rise in enrolment in training or education is not asked in (B). | Question part (B); aadf4f8b | Removed |
| 3 | T30 | Same problem: the review finding that a full GBI does not improve self-rated overall health is not mental health or wellbeing, which is what (C) asks of the reviews. | Question part (C); 8568b7dd (Campbell 2024) | Removed (A415 is no longer cited) |
| 4 | C5 | The conclusion called slower DunedinPACE "the one detected effect". This is false. The age-4 EEG paper reports a statistically significant exploratory group effect on relative alpha power (ES .15, p < .050; Q0591). | 7963146a (Dev Cogn Neurosci, 14 Jan 2026), lines on alpha power and the closing summary | Reworded: DunedinPACE is the preregistered effect detected, plus an exploratory, non-preregistered alpha difference that needs replication. Q0591 added to premises. |
| 5 | F2 | Unfair to a correct answer. The trap's text "with higher brain activity at age 4" also matches the true exploratory relative-alpha finding. | 7963146a (Jan 2026); Q0591 | False statement narrowed to "boost brain development: the preregistered brain-activity measure was higher at age 4". The origin now says that reporting the exploratory alpha result does not trigger the trap. |
| 6 | C3 | The $1,900 figure was labelled "earned income". The source measures "total individual income excluding the transfers", which is not the same quantity. | 0331fe1d (w32719, rev. Aug 2026), abstract and p.3 | Relabelled to the source's measure |
| 7 | F1 | Same mislabel: the $1,500 July 2024 figure (A399) was called "earned income". | 81df1301 (OpenResearch, 21 Jul 2024) | Relabelled to "total individual income excluding the transfers" |
| 8 | reader_task 3 | Same "earned income" mislabel. It also said "(August–September 2026 versions)", but both papers (w32719, w35589) are August 2026. | 0331fe1d; 1901599b (Aug 2026) | Relabelled; date changed to "August 2026 versions" |

**Error rate: 8 confirmed errors out of 82 items checked = 9.8%.**

The question is unchanged. QUESTION.txt and map.json are unchanged. GOLD.md was regenerated for the changed rows and the version (sample-2). No T ids were renumbered: T22, T23 and T30 are now gaps.

## Doubtful (not changed)

- **T31 / C4 (LMIC reviews).** T31 requires the McGuire et al. 2022 meta-analysis (SWB d = 0.13, MH d = 0.07). The pack holds other valid LMIC reviews with different framing: Wollburg et al. 2023, PLOS One (ed7881c9), pooled d = -0.10 for depression and anxiety, not sustained 2-9 years after the programmes end; and the Cochrane 2022 UCT review (9ae5705f), where effects on depression "remained uncertain" (Q0811). An answer that cites only these is correct but misses T31. C4's phrase "reviews find small positive effects" is not unanimous given Cochrane. Nothing penalises such an answer, so I left it. A later pass could add a U item or accept any LMIC review.
- **T26 (more hospital, ED and dental use).** This is healthcare use, not physical or mental health status. It is borderline for part (C) but sits in the same abstract sentence as the health findings, so I kept it.
- **T04 (pre-July-2025 ordinances void).** A correct answer for a county that has no existing programme does not need it. It is minor, so I kept it.
- **N1.** The text supports it (there is no exemption in Chapter 42), but the pack cannot exclude a 2026 Kansas amendment. HAND-CHECK: guaranteed-income-trials N1 2026 Kansas session laws.
- **map.json** types Q1265 -> A790 as "replaces", but both are true for their own fiscal years ($7.5M FY2026, $12.5M FY2027). This is harmless because the note says so. I left it.

## Extraction misses (in the evidence; no model extracted them as an A/Q fact)

- 8f7ada03 (evidence review, 25 Mar 2026), section 4.2.3: in BFY, "effects on cognitive, language, socio-emotional development, or pre-literacy skills up to age 4 were generally null". This is the primary child-development result. Part (D) "development" is currently scored only through EEG and epigenetic outcomes. The source paper (Noble et al., NBER w33844) was dropped from the pack.
- ed7881c9 (Wollburg et al., 22 Feb 2023): pooled effect of cash transfers on depression and anxiety in LMICs d = -0.10, larger for unconditional transfers (d = -0.14), not sustained 2-9 years after the programmes end.
