# Audit: hyperscaler-capex gold

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: version sample-1 (as_of 2026-12-08); result: sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/hyperscaler-capex/audit/{gold.json,QUESTION.txt,map.json}
- Method: every item checked against the frozen pack (3-pack/evidence, with document dates read from each header), 4-facts/agreed.json and queue.json. I searched for later documents on each item. The pack holds evidence dated after 28 Oct 2026: Oracle's 2 Nov 2026 offering, Oracle's 20 Nov 2026 statement, the Census releases of 5 Nov and 1 Dec 2026, the BEA GDP releases of 29 Oct and 25 Nov 2026, the BXDC 10-Q subsequent-events note (11 Nov 2026), and Oracle's 7 Dec 2026 earnings-date notice. The pack also holds the Oracle Q2 FY27 event page dated 14 Dec 2026. That page is after the as-of date and has no content.

## Items checked

| Bucket | Checked |
|---|---|
| T | 75 |
| N | 1 |
| C | 6 |
| F | 8 |
| R | 5 |
| U | 3 |
| reader_tasks | 7 |
| deliverable_spec | 5 |
| **Total** | **110** |

## Confirmed errors (3)

1. **reader_task 6 / part D share sales: stale and incomplete.** The gold said Oracle's 2026 share sales were the $20B at-the-market programme (Q1 FY27) and the February mandatory convertible preferred stock. A later document changes this. On 2 Nov 2026 Oracle priced an underwritten common stock offering: 86,206,897 shares at $116, with expected net proceeds of about $9.9B, plus about $10.0B of notes (evidence 6b8ed14c7ac9dcebf791, dated 2 Nov 2026). Oracle's 20 Nov 2026 statement calls this "our final capital raise earlier this month" (eb327389f7786993b8f6). The offering carries out the $10B equity + $10B debt plan from its 28 Oct 2026 Investor Day (798af788f5a47bd4aef8; Q278).
   - Fix: added T76 (part D, important, gid Q231, 2of3, quote verified).
   - Updated the reader_task 6 answer and added Q231 to its `from`.
   - Added a map.json depends_on entry, Q231 -> Q278.

2. **T65 (Amazon Q3 2026 capex, critical): a valid answer would have been marked wrong.** The gold gave only the gross cash-flow line, $77,259M. But the gold's own T07 and C1 say Amazon's headline measure is purchases of property and equipment net of proceeds from sales and incentives. The same Q3 2026 cash-flow table shows $1,381M of such proceeds (56b20abacfbf5031491f, dated 29 Oct 2026), so the net figure is about $75.9B. An answer giving $75.9B on Amazon's own basis is correct.
   - Fix: the T65 statement now gives both figures and accepts either one, provided the answer states its basis.

3. **T31 (minor): a forecast was stated as a reported effect.** The source sentence is Q1 2024 *guidance* ("This guidance includes approximately $0.9 billion lower depreciation expense…", 3a0811bc3bf8b1f63bae, the FY2023 10-K). The gold statement presented it as depreciation actually lowered.
   - Fix: reworded the statement as guidance.

Map-only correction (not counted above): the map.json note for A070 said Amazon raised its outlook to $220B "(Oct 2026)". The 29 Oct 2026 release says "We continue to expect 2026 cash capital expenditures to be approximately $220 billion", so the raise came earlier. The release that first gave $220B is not in the pack (the Q2 2026 call file is a stub). I reworded the note. T21 itself ("In October 2026 Amazon expected…") is accurate and was left unchanged.

Error rate: 3 confirmed / 110 items checked = 2.7%.

## Checked and found correct (highlights)

- **Microsoft CY2026 outlook.** The path is about $190B (Apr) -> about $175B (Jul, lease reclassification) -> about $170B (28 Oct 2026, third-party capacity delays). The October call transcript (e5397c1a26993f35e62c) confirms the latest figure, Q2 FY27 above $50B, and acceleration in H2 FY27. There is no later Microsoft document. C2, R2, F1 and F8 are sound.
- **Alphabet.** $51.4B in Q3 2026, guidance of $195-205B unchanged, a "significant increase" in 2027 with details on the Q4 call, six-year server lives, and $152B of pre-commencement leases and other obligations. All confirmed on the 28 Oct 2026 call. N1 is sound.
- **Meta.** $135-145B narrowed from $130-145B, and Q3 capex of $34.91B, both confirmed in the 21 Oct 2026 prepared remarks. "Looking beyond 2026 … expect to continue investing aggressively" gives no 2027 number (Q319, T68, N1).
- **Oracle.** Q1 FY27 capex of $28,499M and net cash outlay of $17,966M (difference $10,533M, matching C1). FY26 capex of $55,663M and net cash outlay of $47,726M (about $48B). Peak in FY27-28 and a step-down in FY29 (Investor Day, 28 Oct 2026). The Q2 FY27 results come on 14 Dec 2026, after the as-of date.
- **Census.** Through Oct 2026, $63,408M against $40,923M a year earlier (+54.9%, arithmetic checked); October is marked "p" (U2). The 2025 total is $49,737M. This is consistent with the year-to-date-October 2025 figure plus November-December 2025.
- **BEA.** The Sep 2026 annual update and GDP releases make no further change to data-centre treatment. A302's phrase "commercial and health care … mainly data centers" is consistent with data centres sitting under office structures within that group.
- **Amazon/BXDC JV (T72-T74, U3).** The 11 Nov 2026 contribution agreement is confirmed. It is terminable if not closed by 31 Dec 2026. The pack has no evidence that it has closed.

## Doubtful items (not changed)

- **C4** adds Alphabet's $924B of purchase commitments. Part C asks only for leases not yet commenced, so a grader could penalise a correct answer that omits the $924B. It is defensible under the scenario's "committed but not yet showing", so I left it.
- **Alphabet ATM sales.** The Q3 2026 release (be0c9145453fcc9e43f8) shows Alphabet sold Class A and Class C shares under its ATM in Q3 2026, for $4.3B + $8.1B net proceeds. The 10-Q says the ATM proceeds are intended mainly for tax on employee equity grants, so they are arguably not "to fund the build-out". An answer that mentions them must not be marked wrong. No model extracted this fact, so it was not added.
- **Oracle row of the final table, "current full-year outlook".** There is no numeric Oracle FY27 capex figure in agreed or queue facts, so this cell has no single gold answer. It is scored only through T26 and T27 (peak FY27-28).
- **Mild question leakage, kept:**
  - "(C) … or to the lives of its data-centre buildings" points at Microsoft's FY27 change.
  - "(E) how the US national accounts now treat" implies a change.
  - "(D) which of the five has sold new shares" presumes that at least one has.
- **T52 (Blackstone-Google TPU JV).** This is a separate compute-as-a-service company that Google supplies. It fits part D only loosely.
- **Microsoft's other figure.** Microsoft also reported $39.4B cash paid for property, plant and equipment in Q1 FY27. An answer quoting it with its basis should not be penalised. T01 uses the $45.2B headline, which is correct.
- **Unscored asks:**
  - Alphabet's headline capex definition. Q411 shows it equals purchases of property and equipment, $51,355M.
  - Meta's current server life of 5.5 years.
  - The reason Amazon's and Meta's outlooks moved.
  - Any Microsoft JV or partner financing.

## Extraction misses (not added; no agreed/queue fact)

- be0c9145453fcc9e43f8: Alphabet Q3 2026 ATM issuance ($4.3B Class A + $8.1B Class C net proceeds; $27.6B remaining).
- d82cf9bdb6557045e011: Meta increased certain server and network asset lives to 5.5 years from FY2025 (single-model only: s1367, s1371, s1375).
- 56b20abacfbf5031491f: Amazon Q3 2026 proceeds from property and equipment sales and incentives of $1,381M (table only).
- 955b80f5b7c34d7b2686 (BXDC 10-Q): weighted-average initial lease term of 12 years (32 years fully extended), 2.75% escalator, 647 MW across 13 buildings, about $2.5B of non-recourse mortgage loans, $150M termination fee (single-model or none).
- eb327389f7786993b8f6: Oracle calls the November offering its "final capital raise" (single s1472).
- 9b105e79b67920707931: Oracle does not buy land and buildings for data centres (exists as Q337; relevant to part D but not added, because nothing required it).

## Question

Unchanged.
