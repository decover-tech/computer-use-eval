# Live check: anti-amyloid-alzheimers

- Date checked: 2026-12-11 (gold as_of 2026-12-08)
- Checker: model web check (Claude), not a human
- Gold version: sample-2 checked, edited to sample-3. Pre-check copies are in /private/tmp/claude-501/s/140619434523/scratchpad/anti-amyloid-alzheimers/live/

## N1: No final NICE guidance on lecanemab or donanemab

**Verdict: CONFIRMED**

- Source: NICE project page, lecanemab [ID4043], https://www.nice.org.uk/guidance/indevelopment/gid-ta11220 (fetched 2026-12-11; latest timeline entry 29 July 2026).
  Quote: "In development Reference number: GID-TA11220 Expected publication date: TBC ... Status: In progress ... 29 July 2026 NICE has paused the evaluation of Lecanemab ... because the company and NHSE have commenced commercial discussions."
- Source: NICE project page, donanemab [ID6222], https://www.nice.org.uk/guidance/indevelopment/gid-ta11221 (fetched 2026-12-11; latest timeline entry 30 July 2026).
  Quote: "In development Reference number: GID-TA11221 Expected publication date: TBC ... 30 July 2026 NICE has paused the evaluation of Donanemab ... because the company and NHSE have commenced commercial discussions."
- No entry after July 2026 on either page.
- Fix: none.

## N2: No subcutaneous form and no less-frequent maintenance schedule authorised in the UK

**Verdict: WRONG (in part)** - right for the subcutaneous form, wrong for the maintenance schedule.

- Source 1: UK SmPC on emc, "Leqembi 100 mg/mL concentrate for solution for infusion", https://www.medicines.org.uk/emc/product/15908/smpc (marketing authorisation PLGB 33967/0027; "Date of revision of the text 01/07/2026"; page "Updated 17-Jul-2026"). It is the only Leqembi product on emc (IV only).
  Quote (4.2): "After 18 months, the regimen of 10 mg/kg once every two weeks may be continued, or a transition to the maintenance dosing regimen of 10 mg/kg once every 4 weeks may be considered."
- Source 2: Eisai press release, 14 November 2025, https://www.eisai.com/news/2025/news202579.html : lecanemab "has been approved for once every four weeks intravenous (IV) maintenance dosing" by the MHRA; it mentions subcutaneous dosing only for the US (LEQEMBI IQLIK).
- Fix (sample-3):
  - N2 narrowed to: "No subcutaneous form of lecanemab is yet authorised for use in the UK; it exists only in other jurisdictions or is still under regulatory review." Basis updated.
  - F5 removed ("The subcutaneous lecanemab autoinjector or 4-weekly maintenance dosing is already available to NHS or UK prescribers"): its 4-weekly half is true in the UK, and its refuting facts (A1068, A0937) concern only the EU.
  - C5 narrowed: "none is authorised for use in the UK, so the service should plan on fortnightly (lecanemab) ... infusions" became "the subcutaneous form is not authorised for use in the UK, so the service should plan on intravenous infusions for both drugs (lecanemab starting every 2 weeks, donanemab every 4 weeks)".
  - U3 narrowed: "whether and when the UK will authorise less-frequent or subcutaneous dosing" became "... subcutaneous dosing".
  - Reader task "cut infusions ... can be used now": "Not yet: ... none is authorised in the UK" became "Not for the subcutaneous form or for replacing CSF/PET: ... the subcutaneous form is not authorised in the UK".
  - map.json N2 note updated.
  - No new fact added: the UK 4-weekly authorisation is not an extracted A/Q fact, so it is not added as a T item.

## F6 / T13: which lecanemab MRI schedule applies in the UK?

**Verdict: WRONG (F6)** - the UK schedule is the earlier one, so F6 penalised a correct UK answer.

- Source: same UK SmPC, https://www.medicines.org.uk/emc/product/15908/smpc (text revised 01/07/2026, before as_of).
  Quote (4.2): "Obtain a recent brain MRI prior to initiating treatment with lecanemab. Obtain an MRI prior to the 5 th , 7 th and 14 th infusions."
  The UK SmPC has no MRI before the 3rd infusion; the EU/US update (A0933, A0201, DHPC A0424) has not been carried into the UK text.
- Fix (sample-3):
  - F6 removed ("Lecanemab MRI monitoring is needed only at baseline and before the 5th, 7th and 14th infusions").
  - T13 (EU product information: MRI before the 3rd, 5th, 7th and 14th infusions) kept, since it is a true statement about the EU, but downgraded important -> minor, because the question asks about the UK licence.
  - Reader task "how many MRI scans": lecanemab answer changed from "MRIs before the 3rd, 5th, 7th and 14th infusions" to "MRIs before the 5th, 7th and 14th infusions (the updated EU and US labels add one before the 3rd; either schedule is accepted)"; A0932 added to its "from"; "IV every 2 weeks" became "IV every 2 weeks to start".
  - map.json A0933 -> A0932 note updated.

## Validation

`~/.cueval/venv/bin/python method/checkgold.py anti-amyloid-alzheimers` (run from tasks/research-gold):
`anti-amyloid-alzheimers: Q-facts 12 {'T': 62, 'N': 2, 'C': 5, 'F': 4, 'R': 5, 'U': 4} words 402 | quote fails [] | unknown gids [] | dup ids 0 | grader ok`
