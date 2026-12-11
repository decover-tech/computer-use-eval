# Audit: cyber-resilience-act gold (sample-1 -> sample-2)

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold as_of: 2026-12-08
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/cyber-resilience-act/audit/{gold.json,QUESTION.txt,map.json}
- Method: frozen pack only (3-pack/evidence, index.csv, 4-facts agreed/queue). No 1-links/*.txt, no runs/, no web.

## Items checked

| Bucket | Checked |
|---|---|
| T | 45 |
| N | 3 |
| C | 6 |
| F | 8 |
| R | 5 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| Total | 81 (plus the question text) |

Each was checked for later documents in the pack (all evidence headers sorted by date; the newest relevant ones are the Commission standardisation page of 23 Nov 2026, CEN/CENELEC and Commission EN 40000 news of 19 Nov 2026, the DIN/DKE status of Dec 2026, the ENISA SRP FAQ of 17 Nov 2026, the AR user manual of 1 Dec 2026, the ENISA 2026 state-of-cybersecurity report, the EP legislative train for the Digital Omnibus (updated 20 Nov 2026), the Council mandate of 22 Oct 2026, the BSI press release of 16 Oct 2026 and the BMI page), for support in context, for scenario fit (firewall = Annex III class II per Implementing Regulation 2025/2392; 600 employees / EUR 140m is not micro/small; X1 units all placed before 11 Dec 2027; X2 after; PLD cut-over 9 Dec 2026), and for fairness to correct answers.

## Confirmed errors (fixed)

1. **F2 (fairness).** The trap read "The product-specific (vertical) harmonised standards ... were due by 30 October 2026." That sentence is literally true as history (Annex I of C(2025)618, 3.2.2025, sets 30/10/2026 for items 16-41, including item 36, firewalls), so an answer correctly saying "originally due 30 Oct 2026, extended on 10 Nov 2026" could be marked as making the trap. Evidence: 058c03948fbb9383c9dc (M/606 annexes, 3.2.2025); 53b1de086661757db540 (Commission CRA standardisation page, 23 Nov 2026, A258). Fix: reworded to the stale *current* claim: "The current delivery deadline ... is 30 October 2026, as in the original standardisation request; it has not been extended." refuted_by unchanged (A258).
2. **T39 (locator).** source/read_url ended in a footnote artefact "[^150", giving a broken URL. Inherited from index.csv / evidence header of a131edeaa0767a3f56b7. Fix: suffix removed in gold.json and GOLD.md. Fact, quote and gid unchanged.
3. **T45 (locator).** Same artefact "[^149" on the BSI press release of 16.10.2026 (968a1a374a071ad6d5c8). Fix: suffix removed in gold.json and GOLD.md.

No item was found stale: no later pack document decides, delays or withdraws any T/C/N/U position as of 2026-12-08.

Error rate: 3 / 81 = 3.7% (substantive: 1 / 81 = 1.2%; the other two are citation-locator defects).

## Doubtful items (not changed)

- **T16 / U2 / map "replaces A258 -> A213".** The amending decision C(2026) 7861 of 10 Nov 2026 ceases to apply if CEN, Cenelec or ETSI say within a month of receipt that they do not accept it (Q0432, 433fd82a13c9a2057258). As of 8 Dec 2026 the month may not have run and the pack has no acceptance notice. The Commission page (23 Nov 2026) states the request "was amended", so T16 stands; an answer noting the lapse condition is not penalised (U2 already treats the standards timetable as unsettled). Q0432 could be added to U2's facts.
- **T21 (Ireland NCSC guidance, "only SRP notifications count").** Different jurisdiction from the scenario. The BSI says the SRP is the only way to meet the CRA duty in Germany, but also allows e-mail to CERT-Bund if the SRP is temporarily unavailable (9c2824d3e3c8a626aa01). Substance holds for Germany; left as is.
- **T43 (ENISA advisory, public-consultation draft, Oct 2026).** "Inform impacted users, if necessary before a fix is available" is ENISA's reading of Art. 14(8) in a consultation draft, not final guidance. Art. 14(8) itself supports informing users after awareness, so the point is kept.
- **T37** cites the Commission reporting-obligations printable PDF dated 09/12/2026, one day after as_of; the identical sentence is on the same page dated 23 Nov 2026 (c16a4411ae7a41d98652) and in the ENISA SRP FAQ of 17 Nov 2026. Not stale; source date only.
- **T08** is sourced from the leaked draft Commission guidance (law.co.il); it restates Art. 7(1), which is true in the adopted Regulation. Kept.
- **T07 / T17** come from ETSI EN 304 636 V1.0.0, now filed under "Outdated drafts" (directory listing 2–3 Dec 2026). T07's classification is confirmed by Implementing Regulation 2025/2392 (network firewalls); T17 is conditional boilerplate. Kept.
- **U3** calls the 11 Dec 2027 entry-into-force date the "government draft"; its fact Q0021 comes from the ministerial draft (0541e22065b5d17c13a5). The government draft Drucksache 21/6134 (014472633421e885673a, Art. 4(4)) says the same, so the statement is true.
- **Question, scenario sentence "registered with the BSI under Germany's NIS2 rules".** Names the BSI, which is also the answer to "who will enforce the Act against us in Germany" (part E). It is a raw fact the reader knows and does not state the CRA designation, so left unchanged.
- **C5** concludes only for the X1; the X2 (placed March 2028) is plainly under the new PLD. Not a wrong point, only incomplete; no change.
- **Pack gap.** index.csv lists later CRA corrigenda (2025-07-02, 2025-10-03, 2025-10-17, 2026-02-23, 2026-03-25, 2026-08-06, 2026-10-09) that were all dropped as duplicates of the base text (their read URLs resolve to the base CELEX). Their content is not in the pack, so whether any touches Articles 14, 32, 64 or 71 cannot be checked here. NEEDS a hand check on EUR-Lex.

## Extraction misses

- 433fd82a13c9a2057258: the new delivery dates set by C(2026) 7861 are not in the pack text (the annex is not included), so the extended vertical deadline cannot be stated as a date; no model extracted it.
(The BSI e-mail fallback noted under T21 is not a miss: it is Q0992, with ENISA's contrary recommendation Q0735/Q1153 to wait for the SRP; not added, since the base case in part C is a working SRP.)

## Question

Unchanged.

## Validation

`checkgold.py cyber-resilience-act`: T 45, N 3, C 6, F 8, R 5, U 3; quote fails []; unknown gids []; dup ids 0; grader ok. Version sample-1 -> sample-2.
