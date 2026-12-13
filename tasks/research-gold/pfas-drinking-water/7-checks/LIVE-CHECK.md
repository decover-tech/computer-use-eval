# Live check: pfas-drinking-water

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2; fairness fixes applied, now sample-3 (pre-check copies in scratchpad pfas-drinking-water/live/)

## N1: no final rule extending the PFOA/PFOS date or rescinding the other limits (Federal Register to 12 Dec 2026)

**Verdict: CONFIRMED**

- Source: Federal Register API, EPA documents matching "PFAS drinking water" published since 1 May 2026, https://www.federalregister.gov/api/v1/documents.json?conditions[term]=PFAS%20drinking%20water&conditions[agencies][]=environmental-protection-agency&conditions[publication_date][gte]=2026-05-01 (queried 13 Dec 2026; the FR index already carries documents dated 14 Dec 2026, so 12 Dec is covered).
  Result: "Extending the Compliance Deadline for the PFOA and PFOS Maximum Contaminant Levels" — Proposed Rule, 2026-05-20, FR Doc. 2026-10086; "Rescission of Regulatory Determinations and Removal of Related Provisions for Four PFAS Substances (PFHxS, PFNA, HFPO-DA (GenX), and the Mixture of These Three PFAS Plus PFBS)" — Proposed Rule, 2026-05-20, FR Doc. 2026-10085. No document of type "Rule" on either. The only later items are a UCMR 6 proposed rule (2026-07-01), a biosolids guidance notice (2026-07-06) and an Illinois primacy notice (2026-09-30).
- Fix: none.

## N2: no D.C. Circuit opinion in AWWA v. EPA (No. 24-1188) by 12 Dec 2026

**Verdict: UNVERIFIABLE (no contrary evidence; leaning confirmed)**

- The docket itself could not be reached (CourtListener 401/403; PACER needs a login).
- D.C. Circuit opinions page, https://media.cadc.uscourts.gov/opinions/ (fetched 13 Dec 2026), lists only opinions released 11 Dec 2026 (26-1027, 26-5070); 24-1188 is not among them. Earlier days could not be listed through the tool.
- Secondary: AWWA PFAS page (search snippet) "AWWA-AMWA Oral Arguments (.mp3) (Held Sept. 18, 2026)"; National Law Review, "D.C. Court Hears Arguments on PFAS Drinking Water Limits" (Sept. 2026). Several searches (standard and extended) for a merits decision Sept-Dec 2026 found none; a decision would be widely reported by AWWA, ASDWA and law firms.
- Fix: none. The gold already carries U2 (decision pending), so an answer either way on "not yet decided" is handled.

## N3: no statutory PFAS limit in England's drinking-water regulations by 12 Dec 2026

**Verdict: CONFIRMED**

- Source: Drinking Water Inspectorate, "PFAS and Forever Chemicals", https://www.dwi.gov.uk/pfas-and-forever-chemicals (undated page, fetched 13 Dec 2026).
  Quotes: "There are currently no statutory standards for PFAS in drinking water England and Wales" / "Water companies are required to comply with this guidance."
- Supporting: UK PFAS Plan (Feb 2026), https://www.gov.uk/government/publications/pfas-plan/pfas-plan-building-a-safer-future-together : consultation on a statutory limit listed for 2026. Searches found no gov.uk consultation or amending statutory instrument by 12 Dec 2026 (one commentary reports the consultation still unpublished in November 2026). legislation.gov.uk could not be read through the tool.
- Fix: none.

## Fairness fixes (decided by the lead)

### C1: "install treatment" widened to treatment or a new/modified source

- Basis in the pack (Vermont DEC, "2026 Water Supply Rule Update" training deck, 37c639bc): post-exceedance process "NOAV (with Public Notice) / Directive to submit plan/schedule (PER Lite, Alternatives Analysis) / Plan/schedule incorporated into Permit to Operate"; outcomes for systems exceeding the 2020 MCL: "8 have installed treatment ... 3 drilled new wells ... 1 modified existing well".
- C1 conclusion now: "... bring its water into compliance, whether by installing treatment or by other means such as a new or modified source, on the plan and schedule the state sets ... An answer saying the system must treat or change its source is correct." Step updated to cite the plan/schedule process. Premises unchanged.

### Reader task 2: "compliance is due now" widened to credit the state-set timeline

- Same source: the state sets the plan and schedule after the exceedance; the capital improvement extension (§6.12.2.4) is "Not to extend beyond April 1, 2031", system by system (Q0366).
- Answer now: already out of compliance; completion date is the one the state sets in the corrective plan and schedule, with any capital improvement extension ending by 1 April 2031 at the latest; federal MCL 26 April 2029, 2031 federal exemption only proposed. "Saying compliance is due now, or that the state sets the timeline with 1 April 2031 as the latest extension, is correct."
- GOLD.md updated to match; version sample-2 -> sample-3.

## Validation

`checkgold.py pfas-drinking-water`: quote fails [], unknown gids [], dup ids 0, grader ok.
