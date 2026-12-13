# Gold audit: small-modular-reactors

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> fixed version sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/small-modular-reactors/audit/{gold.json,QUESTION.txt,map.json}
- Method: every item checked against the frozen pack (3-pack/evidence, index.csv; negative/ only for traps), 4-facts/agreed.json and queue.json. Every cited gid resolves to a document present in 3-pack/evidence/ (0 missing). T metadata (source, read_url, title, kind, found_by) matches index.csv for all 49 T. Later documents searched for included: OPG/DNNP Impact Statement (OEB, 10 Nov 2026) and OEB Procedural Order No. 10 (16 Nov 2026), OPG OEB pre-filed evidence (12 Dec 2025), Canada Growth Fund release (23 Oct 2025), ONR Chief Nuclear Inspector report appendices (Oct 2026), SMR Regulators' Forum newsletter (Nov 2026), Environment Agency Rolls-Royce SMR page (16 Jul 2026), ONR Annual Report 2025/26 (14 Jul 2026), GBE-N Gwyndod programme document (16 Nov 2026), Nuclearelectrica 9 Dec 2026 releases (EN and RO) and SNN EGM notes (FID; Oct 2026 status), DESNZ Hartlepool/X-energy release (3 Dec 2026), Blue Energy FR notice (2 Dec 2026), Long Mott CPAR-3 notice (12 Nov 2026), GAO-26-107385 (20 Aug 2026), CRS R42853 (5 Aug 2026), Centrus-X-energy contract (6 Aug 2026), NuScale Q3 2026 presentation, UK civil nuclear fuel statement (4 Feb 2026).

## Items checked

| Bucket | Checked |
|---|---|
| T | 49 |
| N | 3 |
| C | 6 |
| F | 8 |
| R | 4 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **84** |

Question: checked for leakage, the closing block (verbatim) and scoring coverage; unchanged.

## Topic-specific check: Rolls-Royce SMR GDA Step 3 date (regulator vs GBE-N)

The logged contradiction (map.json, Q0930 vs A583) is between the regulator and **GBE-N, the project owner/customer**, not the vendor: no Rolls-Royce SMR Ltd document in the pack gives a Step 3 end date. The builder's choice is correct:

- ONR CNI report appendices (Oct 2026, ce2c328fe427de820369): 29-month schedule agreed, then "agree to Rolls-Royce SMR Ltd's request to extend GDA Step 3 to the end of 2027" for the revised design (revised Design Reference Point declared Jan 2026).
- SMR Regulators' Forum newsletter (Nov 2026, 16eaaf02486df92cd3ed), UK section: "progressing through Step 3, with completion expected by the end of 2027".
- Environment Agency page (16 Jul 2026, b8642a7c498b6f7372da; A459/A460): still in Step 3, public consultation "launching in February 2027". A Step 3 that ended in summer 2026 could not hold a consultation in 2027.
- ONR GDA page (b4025204e65d6e411001; A445): "Assessment of reactor design ongoing". ONR annual report (Jul 2026): Step 3 "will continue throughout the next year".
- GBE-N programme document (16 Nov 2026, cef1c2a3990c84a45928; A583) shows "Generic Design Assessment Step 3 Summer 2024 - Summer 2026" only as a box in its DCO timeline graphic, and nowhere says a DAC was issued. It is a stale planning graphic, not a statement of status. Negative pages (VTT/Ea Denmark review, Jan/Feb 2026) carry the same old "Step 3 (2024-2026), DAC around 2026" plan.

Fairness: an answer that says Step 3 finished in summer 2026, or that a DAC is expected in 2026, is wrong as of 12 Dec 2026 and is rightly penalised by F3. The other date is not defensible as the current position. An answer that reports GBE-N's or the original 29-month timeline as the earlier plan and then gives the extension to end-2027 is not hit by F3, whose text targets a claim that Step 3 *finished*. The scored T21/U3 points ask only for "extended to the end of 2027". Change made: A459 and A460 added to F3 `refuted_by`, and the map.json note now names GBE-N correctly and lists the corroborating regulator sources.

## Confirmed errors (fixed)

1. **F8**: the trap read "...so Xe-100 fuel no longer depends on Russian supply or on plants still being built". The first clause penalises a true statement: X-energy's HALEU enrichment is contracted from Centrus's US plant at Piketon (A451, A454; Centrus release 6 Aug 2026), so an answer saying the Xe-100's supply does not rely on Russia is correct. Fix: F8 now targets only the false claim, that commercial-scale HALEU production already runs outside Russia (Piketon's demonstration output or Urenco Capenhurst treated as running commercial supply). Refuted_by unchanged (Q0642, A392, Q1116). The CRS overview (5 Aug 2026) also says HALEU is "not currently available commercially".
2. **T25** ($6.1B first unit) and 3. **T26** ($1.6B common systems), importance important -> minor. These split OPG's $7.7B release-quality estimate as it stood in May 2025 (ee3545afddb9b5c7ad93). OPG's later OEB evidence (filed 12 Dec 2025, e6a97b8edd99e986eb83; Q1046/Q1047) breaks the same $7.7B down differently: Unit 1 $5.1B (of which about $1.1B is common scope), contingency $1.4B, capitalised interest $1.2B. An answer that cites the later, owner-filed breakdown is correct but would miss two "important" points. The scored decision value is the $7.7B total (T24, critical) and the $20.9B four-unit estimate (T27, restated 23 Oct 2025). Fix: both downgraded to minor. C3's text now says either breakdown is acceptable (premise Q1047 added).
4. **C2**: the conclusion said the Rolls-Royce SMR is "heading for a full design acceptance (DAC), now not before the end of 2027" and that it is the only design doing so. The regulator says Step 3 was extended *to* the end of 2027, and the newsletter says completion is expected *by* then. "Not before" is not in the pack. "Only" also overreaches: DESNZ (3 Dec 2026, A263) says the Xe-100 was directed into the GDA. Fix: "only the Rolls-Royce SMR is in Step 3, the step that can end in a DAC, and Step 3 has been extended to the end of 2027 (the Xe-100 has only been directed into the GDA)". Premise A263 added.

Error rate: 4 / 84 = 4.8% (counting T25 and T26 separately).

## Verified as current and correct (highlights)

- US: Clinch River Unit 1 (one BWRX-300) has a construction permit, with the notice of issuance published 5 Oct 2026. This supersedes the "expected Sept 2026" in the newsletter and the GAO "submitted". Blue Energy (BWRX-300, Victoria County TX): Part 1 filed 15 Sep 2026 and docketed (letter of 13 Nov 2026; FR 2 Dec 2026). Long Mott (Xe-100) holds CPAR-3, issued 9 Nov 2026. NuScale: design certification effective 21 Feb 2023 and US460 SDA issued 29 May 2025. Rolls-Royce SMR is only in NRC pre-application (GAO table, Feb 2026). No other CP/COL application for the four designs appears in the pack: Energy Northwest is only pre-application, and Duke's early site permit (a plant parameter envelope that includes the BWRX-300) is not a construction permit.
- Canada: the Darlington construction licence (Apr 2025) is the only CNSC licence for one of the four designs. RHP-1 was removed 30 Mar 2026 and the operating licence application was filed 25 Mar 2026. The Xe-100 has only a vendor design review.
- GB: BWRX-300 completed Step 2 in Dec 2025 with no Step 3 requested. The Xe-100 has been directed into the GDA. NuScale appears on no GDA or early-engagement list.
- Darlington: the 10 Nov 2026 Impact Statement says "an updated high confidence schedule determination for Unit 1 has not yet been concluded", which supports F6 and U1. No later cost estimate exists, so $7.7B and $20.9B remain the latest.
- Doicești: the FID of 12 Feb 2026 was conditional. On 9 Dec 2026 another US partner was named to replace NuScale, whose firm commitments had not been obtained by the deadlines. No Class 3 cost figure is published, so C3's "no estimate for Doicești" holds. Wylfa and Long Mott also have no owner cost estimate. The £2.6B Spending Review allocation is a budget, not an estimate (R4).
- CFPP: terminated 8 Nov 2023 for insufficient subscription. The last Class 3 estimate was $9.3B (Jan 2023).
- Fuel: the GAO table lists the BWRX-300 and Rolls-Royce SMR as LEU. Centrus (Aug 2026) has a definitive HALEU contract with X-energy from Piketon. TRISO-X holds SNM-7007 (13 Feb 2026). Urenco Capenhurst is targeted for 2031.

## Doubtful (not changed)

- **T01** gives the *publication date of the notice* (5 Oct 2026), not the permit's issuance date, which is not in the pack. An answer that gives the actual issuance date (likely a few days earlier) is right. A judge should accept it as meeting T01, but the statement's wording invites a strict mismatch.
- **T20** ("Step 3 commenced July 2024") is well supported (A325/A658: 30 July 2024). However, ONR's CNI report says "Since August 2024, we have engaged... on a Step 3 detailed examination" (Q0928). An answer giving August 2024 is defensible and should not be marked wrong.
- **F3**: the "(or within the original 29-month schedule)" parenthetical is redundant. Twenty-nine months from Aug 2024 is about Jan 2027, so a claim that Step 3 *finished* within it is still false as of 12 Dec 2026. Harmless, but it should be read as "finished", not "was scheduled".
- **Part C for NuScale**: after 9 Dec 2026 no plant is "first in line" with NuScale. Doicești has dropped it, and ENTRA1/TVA has only PPA talks. C5 and N1 handle this, but an answer that names Doicești with the 9 Dec replacement noted should get credit.
- **Question (E)** says "commercial HALEU supply outside Russia". That mildly signals that Russia is a supplier, but a utility strategy lead would know this. Not leakage of a research finding.
- **C2** also says a British BWRX-300 "would need further detailed assessment". The Step 2 statement says ONR "will not look to reassess those aspects considered adequate" but expects broader and more detailed assessment later. Supported in substance.

## Extraction misses (no model extracted; not added)

- e6a97b8edd99e986eb83 (OPG OEB evidence, 12 Dec 2025): Unit 1 RQE breakdown of $5.1B unit cost, $1.4B contingency, and "approximately $1.1B of the Unit 1 cost relates to Common Scope Facilities"; OPG Board approved the RQE on 6 Mar 2025.
- 9383b5032f81c5cdde5d (DNNP Impact Statement, 10 Nov 2026): "an updated high confidence schedule determination for Unit 1 has not yet been concluded"; DNNP LP revenue requirements for 2027-2031 cut by about $2.3B.
- 16eaaf02486df92cd3ed (SMR RF newsletter, Nov 2026): Rolls-Royce SMR "progressing through Step 3, with completion expected by the end of 2027".
- 2e21c07d1098419c1cb9 (SNN FID note): a Class 3 project cost estimate (AACE, +30%/-20%) was produced for the FID, but no figure is published.
- 960f8cc4d071cc72eae9 (ONR Annual Report 2025/26): Rolls-Royce Step 3 "will continue throughout the next year".

## Files changed

- 6-question/gold.json: version sample-2; T25/T26 importance; C2, C3 text and premises; F3 refuted_by; F8 text.
- 6-question/GOLD.md: same rows and title regenerated.
- 5-map/map.json: Q0930-vs-A583 "contradicts" note rewritten (GBE-N, corroborating regulator sources).
- QUESTION.txt: unchanged.

Validation: `checkgold.py small-modular-reactors` -> quote fails [], unknown gids [], dup ids 0, grader ok.
