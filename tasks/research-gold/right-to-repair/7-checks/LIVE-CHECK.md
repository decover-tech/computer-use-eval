# Live check: right-to-repair

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version: sample-2 -> sample-3 (changes below). Pre-check copies are in /private/tmp/claude-501/s/140619434523/scratchpad/right-to-repair/live/

## N1: no federal statute requires smartphone makers to provide parts, tools or documentation; the Fair Repair Act is only a bill introduced in February 2026

**Verdict: CONFIRMED**

- Congress.gov API, H.R. 7404 "Fair Repair Act", https://api.congress.gov/v3/bill/119/hr/7404 (fetched 2026-12-13; record updated 2026-04-29): "introducedDate": "2026-02-05"; "latestAction": {"actionDate": "2026-02-05", "text": "Referred to the House Committee on Energy and Commerce."}. The action list has only three entries, all dated 2026-02-05 (introduced; referred). Sponsor Rep. Morelle, 2 cosponsors.
- Congress.gov API list of 119th-Congress public laws, https://api.congress.gov/v3/law/119 (164 laws, latest action 2026-12-10): no law has "repair" in its title.
- Fix: none.

## Oregon state-table item: when Oregon's law covers the P7 (first made January 2027, first sold 15 March 2027)

**Verdict: WRONG as worded (C3 gave 1 January 2025 as Oregon's start for both phones); fixed by widening C3**

- Official text: Oregon Laws 2024, chapter 69 (SB 1596), https://www.oregonlegislature.gov/bills_laws/lawsstatutes/2024orLaw0069.pdf (Legislature's own PDF; the live site timed out, so it was read from the Wayback copy of 22 Oct 2026, http://web.archive.org/web/20261022004006id_/https://www.oregonlegislature.gov/bills_laws/lawsstatutes/2024orLaw0069.pdf). It was approved on 27 March 2024 and took effect on 1 January 2025.
  - Section 1(1)(b): "'Consumer electronic equipment' means a product that: ... (D) Is sold, used or supplied in this state one year or more after the product was first manufactured and one year or more after the product was first sold or used in this state".
  - Section 6(2): "section 1 of this 2024 Act applies to consumer electronic equipment that is sold in this state or is in use in this state on or after the effective date of this 2024 Act."
  - Section 1(2)(b), the pairing ban: "For consumer electronic equipment that is manufactured for the first time, and first sold or used in this state, after January 1, 2025, an original equipment manufacturer may not use parts pairing to: ...".
- What it means for the phones: the Act's duties began on 1 January 2025, but a given product falls within them only one year after it was first manufactured and first sold or used in Oregon.
  - The P5 (first made August 2025, first sold 1 October 2025) is covered from about 1 October 2026, because phones in use in Oregon then meet the definition. That is before as_of.
  - The P7 is covered from about 15 March 2028.
  - Both phones are still covered by Oregon's law, so the state list and the table rows (P5 yes, P7 yes) stand. The gold's 1 January 2025 is right as the Act's effective date, but it is not the P7's start.
- Fix (gold.json and GOLD.md):
  - C3 conclusion: Oregon's 1 January 2025 is now given as the Act's start, followed by the phone-specific starts (P5 about 1 October 2026, P7 about 15 March 2028). Either form is credited, and an answer is not required to say that Oregon's P7 duties run from 1 January 2025.
  - C3 step: cites section 1(1)(b)(D) with its wording.
  - T25 (the Act took effect 1 January 2025) is unchanged because it is true.
  - No T was added: the one-year definition appears only in single.json and has no gid.

## Fairness fixes

1. **Oregon start (C3).** See the section above.
2. **Fingerprint module (C4, F8, reader task 1).**
   - Both state laws were checked against the official texts:
     - Colorado HB 24-1121, Ch. 258, http://leg.colorado.gov/laws/session-laws/HB24-1121/258/download. It bars using parts pairing to "(II) REDUCE THE FUNCTIONALITY OR PERFORMANCE OF DIGITAL ELECTRONIC EQUIPMENT", and separately says nothing prohibits "PARTS PAIRING FOR STANDALONE BIOMETRIC COMPONENTS USED FOR AUTHENTICATION PURPOSES ... NOT BUNDLED IN COMMONLY REPLACED PARTS".
     - Washington ESHB 1483, https://lawfilesext.leg.wa.gov/Biennium/2025-26/Htm/Bills/Session%20Laws/House/1483-S.SL.htm. It says "(ii) Reduce the functionality or performance of a digital electronic product" and "(2) Nothing in this chapter prohibits parts pairing for stand-alone biometric components for authentication purposes".
   - In the scenario, an unpaired fingerprint module disables the camera. Whether the exception covers that lock-out, or whether the lock-out is barred as reducing functionality, is arguable.
   - Changes:
     - C4 now says the fingerprint pairing itself falls under the exception, that whether the exception protects the camera lock-out is not settled, and that either answer is correct. The step was extended, and Q0555 (WA bars pairing that reduces functionality) was added to the premises.
     - F8 is narrowed to the actual error: saying that CO and WA have no biometric exception and ban the fingerprint pairing like the other parts. An explicit "not this error" clause covers the reducing-functionality reading.
     - Reader task 1's answer now allows an answer to add that the camera lock-out may still be restricted, and Q0555 was added to its "from" list.
3. **GOLD.md truncated and rebuilt by the auditor.**
   - Before any edit, GOLD.md was regenerated from gold.json with the topic's own md() layout (scratchpad gold14/live3/genmd.py). The result was byte-identical to the auditor's rebuild, so every gold.json item (T01-T51, N1, C1-C6, F1-F8, R1-R5, U1-U3, 6 reader tasks, deliverable spec) appeared correctly.
   - After the fixes, GOLD.md was regenerated from gold.json in the same way.

Validation: `checkgold.py right-to-repair` returned quote fails [], unknown gids [], dup ids 0, grader ok.
