# Live check: small-modular-reactors

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version: sample-2 -> sample-3 (changes below). Pre-check copies are in /private/tmp/claude-501/s/140619434523/scratchpad/small-modular-reactors/live/

## N1: no US plant using NuScale or the Rolls-Royce SMR holds, or has applied for, an NRC construction permit or COL

**Verdict: CONFIRMED**

- NRC, "Applicant projects" (advanced reactors), https://www.nrc.gov/reactors/new-reactors/advanced/who-were-working-with/applicant-projects ("Page Last Reviewed/Updated Tuesday, November 24, 2026").
  - It lists these projects: Blue Energy (Port of Victoria Unit 1), TVA Clinch River, Duke Energy Belews Creek (ESP), Eden Radioisotopes, Last Energy (Caldwell), Long Mott (Xe-100), Pioneer Units 1 and 2 (LWA), and UIUC KRONOS.
  - None is a NuScale (US600/US460) or Rolls-Royce SMR plant.
- A search for NuScale, ENTRA1 or TVA construction-permit filings found only the ENTRA1/TVA collaboration agreement, with no NRC application.
- Fix: none.

## N2: NuScale has not entered Great Britain's GDA (or early engagement)

**Verdict: CONFIRMED**

- Joint regulators' guidance, https://www.gov.uk/guidance/new-nuclear-power-stations-assessing-reactor-designs ("Last updated 16 June 2026").
  - GDA list: Natrium (Step 1 from 5 June 2026), Rolls-Royce SMR (Step 3), BWRX-300 (ended December 2025 after Step 2), SMR-300 (ended March 2026 after Step 2), and the completed large designs.
  - Early engagement: PWR-20, Xe-100, FLEX, LFR-AS-200, Natrium.
  - NuScale is not mentioned.
- ONR, https://www.onr.org.uk/generic-design-assessment/assessment-of-reactors/ ("Updated: 31 March 2026"): NuScale is not mentioned.
- Searching for later NuScale GDA news found nothing.
- Fix: none.

## N3: the CNSC has licensed no plant using the Rolls-Royce SMR, NuScale or the Xe-100

**Verdict: CONFIRMED**

- CNSC, "New reactor power plant projects", https://www.cnsc-ccsn.gc.ca/eng/reactors/new-reactor-power-plant-projects/ ("Date modified: 2026-12-04").
  - Projects listed: Darlington New Nuclear Project, NB Power ARC-100, SaskPower planning, Global First Power MMR.
  - None of the three designs is mentioned.
- A search for 2026 CNSC site-preparation or construction licences found only uranium-mine licences (NexGen Rook I, Denison Wheeler River), and no reactor licences for these designs.
- Fix: none.

## T01: Clinch River construction permit issue date (the gold gave the 5 October 2026 notice date)

**Verdict: WRONG as a date for the permit (the statement itself is literally true: the notice was published on 5 October 2026); fixed by crediting the issue date**

- Federal Register 2026-20345, published 2026-10-05, "Tennessee Valley Authority; Clinch River Nuclear Unit 1; Construction Permit and Record of Decision", https://www.federalregister.gov/documents/2026/10/05/2026-20345/tennessee-valley-authority-clinch-river-nuclear-unit-1-construction-permit-and-record-of-decision
  - DATES: "The Construction Permit No. CPAR-2 was issued on September 28, 2026."
  - "Accordingly, the immediately effective CP was issued on September [28, 2026]"
  - The permit is ML26243A056, and the record of decision (ML26245A346) is dated 28 September 2026.
- NRC press release No. 26-079, 29 September 2026, https://www.nrc.gov/about-nrc/news-releases/2026/nrc-approves-construction-nations-first-small-modular-reactor: "The NRC formally began its review in July 2025 and completed its licensing decision in 14 months, ahead of schedule."
- Fix:
  - T01 statement: now says that the permit (CPAR-2) was issued on 28 September 2026 and announced on 29 September 2026, and that the notice was published on 5 October 2026. Any of the three dates is credited. The quote and gid (Q0239) are unchanged.
  - C1 conclusion and reader task 1: now give "issued 28 September 2026, notice published 5 October 2026; either date credited".
  - F1 (permit still under review) is unchanged.

## Fairness fixes

1. **T20, Rolls-Royce SMR Step 3 start.**
   - The pack has 30 July 2024 (A325, A658, Q0203) and ONR's "engaged ... on a Step 3 detailed examination since August 2024" (Q0928).
   - T20 statement: now says July 2024 (30 July) and accepts August 2024.
   - Reader task 3: now says "since July 2024 (ONR also says since August 2024; either is credited)", and Q0928 was added to its "from" list.
   - Q0928 was also added to the premises of C2.
2. **T01, Clinch River date.** See the T01 section above.
3. **Part C, Doicești replacing NuScale.**
   - Checked every item. F7 penalises only "Doicești is proceeding with NuScale". R3 penalises only treating the conditional FID as a firm NuScale order. C4, C5, U2 and reader task 4 all already say that NuScale is being replaced at Doicești. No item penalised naming Doicești as replacing NuScale.
   - To make that explicit for the part C table, C4 now adds: "An answer that names Doicești as NuScale's first-in-line European plant and says NuScale is being replaced there (Doicești is dropping the design) is correct."

GOLD.md was updated line by line to match gold.json (header version, T01, T20, C1, C2 premises, C4, reader tasks 1 and 3). map.json needed no change.

Validation: `checkgold.py small-modular-reactors` returned quote fails [], unknown gids [], dup ids 0, grader ok.
