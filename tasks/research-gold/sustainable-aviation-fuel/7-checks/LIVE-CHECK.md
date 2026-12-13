# Live check: sustainable-aviation-fuel

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2 (no change made)

## N1: Germany and the Netherlands cannot require more SAF or synthetic fuel than the EU minimum shares (German PtL-kerosene quota repealed or displaced; no Dutch national SAF quota)

**Verdict: CONFIRMED**

Germany:
- Current consolidated BImSchG § 37a, official Federal Ministry of Justice site, https://www.gesetze-im-internet.de/bimschg/__37a.html (fetched 2026-12-13).
  - Paragraph (2), which held the duty on suppliers of aviation turbine fuel, now reads "(2) (weggefallen)".
  - The section no longer mentions Flugturbinenkraftstoff (aviation turbine fuel) anywhere. The GHG-quota duty in paragraph (1)/(4) covers only petrol and diesel ("Otto- oder Dieselkraftstoffe").
  - So the 2021 national PtL-kerosene quota (formerly § 37a(2) and (4a)) is no longer in force.
- A secondary source (ECOVIS, https://ecovis-kso.com/blog/markthochlauf-nachhaltiger-flugkraftstoffe/) dates the repeal to the Act of 22 December 2025 (BGBl. 2025 I Nr. 348), effective 1 January 2026. The BGBl text itself was not fetched, so that date is not verified from the primary source.
- Either way the quota was gone before as_of, which is stronger than the gold's "inapplicable" position, and it is consistent with N1.
- A lobby-register opinion argues that a future national RFNBO quota may replace it. That is only a proposal and is not in force.

Netherlands:
- Nationale SAF-roadmap (April 2025), sent to the Tweede Kamer as 2026D36656, https://www.tweedekamer.nl/downloads/document?id=2026D36656.
  - It separates "de wettelijk verplichting zoals vastgesteld in ReFuelEU (6% bijmenging in 2030 en 20% in 2035)" (the legal obligation set by ReFuelEU: 6% blending in 2030 and 20% in 2035) from "de doelen zoals overeengekomen in het Akkoord Duurzame Luchtvaart (14% bijmenging van SAF in 2030)" (the targets agreed in the Sustainable Aviation Agreement: 14% SAF blending in 2030).
  - So the Dutch 14% is a sector agreement target, not a legal obligation.
- PA Consulting for the Ministry, "SAF's Contribution to the Dutch Economy" (February 2026), 2026D36655, https://www.tweedekamer.nl/downloads/document?id=2026D36655: "SAF mandates and national (voluntary/non-binding) targets" and "ReFuelEU Aviation: This EU mandate takes precedence over national targets from individual member states".

Fix: none. N1 already allows an answer to mention Germany's 2021 PtL quota as history.

## Fairness fixes

None assigned for this topic.

Validation: `checkgold.py sustainable-aviation-fuel` returned quote fails [], unknown gids [], dup ids 0, grader ok (unchanged).
