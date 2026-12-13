# Independent audit: stablecoins

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> now sample-2
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/stablecoins/audit/{gold.json,QUESTION.txt,map.json}
- Not opened: 1-links/*.txt (except links.csv was not needed), runs/ (including runs/compare/2026-12-07-sources/)
- Validation after fixes: `checkgold.py stablecoins` -> quote fails [], unknown gids [], dup ids 0, grader ok

## Items checked (every item, not a sample)

| Bucket | Checked |
|---|---|
| T | 48 |
| N | 2 |
| C | 6 |
| F | 8 |
| R | 4 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| Total | 82 |

The question (scenario, parts A to E, table sentence) was also checked for leakage and scoring coverage.

For every T item I read the quote in its 3-pack/evidence document with the surrounding text. Every document a T item (and every C/F/R/U/reader_task fact) cites exists in 3-pack/evidence/. Then I searched the pack for later documents dated up to 12 Dec 2026. Late documents I checked:
- OCC 2026 bulletin list (through 12/02/2026): no GENIUS bulletin after 2026-50/51/52 of 21 Oct.
- OCC Corporate Decision #1399 (3 Dec 2026): a trust-bank charter decision, not about stablecoin applications.
- Fed FSR (Nov 2026): says only the OCC has final rules; others are proposed.
- EBA Report on stablecoin market developments (Dec 2026): confirms 30%/60%, says the Commission has not answered the multi-issuance Q&As, recommends strengthening.
- Commission summary of the MiCA consultation (feedback 9 Dec 2026): records that the 30%/60% minimum was widely questioned. It makes no decision.
- MAS SFF keynote (19 Nov 2026): "introducing" a regime.
- Singapore PSA 2019 page (9 Dec 2026): no stablecoin text.
- FCA CP26/36 (Oct 2026) and the FCA Perimeter Guidance (Sept 2026).
- USDC reports (26 Oct and 25 Nov 2026) and Tether Q3 2026 (30 Oct 2026).

None of these changes a gold position. The Singapore DTSP Regulations page dated 13 Dec 2026 is after as_of and was not used.

## Confirmed errors (2)

1. **C2 (part A, important): wrong arithmetic and internally inconsistent.** The conclusion said a substantially complete application by "about the start of May 2027" would "assure" OCC approval by September 2027. It quoted both the 30-day completeness step and the 120-day decision step but counted only the 120 days (4 May = 1 Sep minus 120). The OCC's 120 days run from its determination that the application is complete, and that determination comes up to 30 days after receipt (bulletin 2026-51, d5d10a637f4aef820f50, 21 Oct 2026). So the latest filing date is about 150 days before launch, not 120. Also, "assured approval" overstates a deadline to act. A correct answer ("file by early April") would have been marked against the gold.
   *Fix:* the conclusion now reads: the decision can take up to about 150 days from filing (30 + 120), so a substantially complete application would have to be filed by about early April 2027 (4 April = 1 Sep minus 150) for a decision to fall due before a September launch. The step notes that 120 days is a deadline to act, not a promise of approval. GOLD.md is updated to match.

2. **T34 (part D, critical): the statement omitted the element it is cited for.** The statement summarised s.8(1) of the Stablecoins Ordinance as barring only *carrying on* a regulated stablecoin activity without a licence. C6, R2 and reader_task 5 rely on T34 for the bar on *holding out* (active marketing). The quote and source (HKMA Explanatory Note, 9a52b97cf8443bf34b0d, July 2025) say "must not carry on ... or hold itself out as carrying on an RSA".
   *Fix:* the statement now includes "or holding itself out as carrying on one". The quote, gid and agreement are unchanged. GOLD.md is updated to match.

Error rate: 2 / 82 = 2.4%.

## Doubtful items (not changed)

- **T30 (A0214), draft source.** This is the April 2025 HM Treasury policy note on the *draft* SI. The position (issuing needs UK authorisation only from a UK establishment) is current: the FCA Perimeter Guidance of Sept 2026 (3295a8859257829dba58) sets the same territorial test for the made Regulations, and the BoE/FCA joint approach (746b6b66156e58370ed3) says the same. Neither statement was extracted (see misses). The point is correct, but its cited source is a draft.
- **T20 (A1068) and T22 (A0094), secondary sources.** T20 is a TBAC slide summarising MiCA Art 54. T22 is an NBER paper quoting Art 49. Both are accurate. A later primary-quality fact exists for T20: A0299 (EBA, Dec 2026: Art 54 30%). It could replace A1068 as the source, which is optional.
- **T44 (A0797), secondary source.** "Monthly attestation by a large audit firm" for USDC comes from an Oct 2026 journal paper (as disclosed for Q1 2026). This matches the monthly Circle reports in the pack (Oct and Nov 2026), but no fact taken from Circle's own report states the frequency.
- **C1 / F3, strictness.** By statute (s.5(f)) a waiver is open to an applicant whose substantially complete application is pending on 18 Jan 2027. The OCC is not yet accepting applications, and it says it sees no general reason to grant waivers to issuers not already operating and expects new issuers to begin only after approval. The gold says a waiver is "not a realistic route", which is fair. An answer that frames the waiver as theoretically possible but unlikely should be credited, not penalised under F3.
- **U2, undated source.** The OCC GENIUS Act page saying "not yet accepting" (A0975) is undated. The OCC bulletin list through 2 Dec 2026 shows no later GENIUS announcement, which supports it. The HAND-CHECK stays.
- **Question leakage (mild):**
  - (D) "Singapore's dedicated single-currency stablecoin framework" names the MAS-SCS framework.
  - (C) "whether that changes if the token becomes significant" signals that significance matters.
  - (C) "whether the question is settled" signals the multi-issuer dispute.
  - Each is defensible as something a GC would know or would ask, so the question is unchanged.
- **Table, US row category.** The table sentence lets the US row be called "in force" (Act enacted July 2025) or "adopted but not yet in force" (effective 18 Jan 2027). No gold point fixes the category, so this is not scored. Credit either category if the answer gives the 18 Jan 2027 key date.

## Extraction misses (not added; no model extracted them as facts)

- 3295a8859257829dba58 (FCA Perimeter Guidance, Sept 2026): issuing a qualifying stablecoin is carried on in the UK only where offering, redemption and maintaining value are carried on (or arranged) from a UK establishment. This is the final-regime source for T30.
- d5d10a637f4aef820f50 (OCC bulletin 2026-51): "the OCC generally expects prospective stablecoin issuers to begin operations in the United States after they have received the agency's approval". This directly answers part A's pending-application question.
- 385d17eb7625a540150d (EBA, Dec 2026): Commission Q&As 2024_7068 and 2024_7069 on third-country multi-issuer arrangements "remain unanswered", which supports U1. The same report says the 60% deposit level applies to significant EMTs under the EBA RTS.
- a9f46d073fa34e636e1b (Circle, Nov 2026): the report is an independent accountants' *examination* report (AICPA attestation standards, reasonable assurance). The report itself does not state that reports are monthly.

## Question change

None. QUESTION.txt and map.json are unchanged. Only gold.json (version sample-2, T34 statement, C2 conclusion and step) and GOLD.md (title version, T34 row, C2 row) changed.
