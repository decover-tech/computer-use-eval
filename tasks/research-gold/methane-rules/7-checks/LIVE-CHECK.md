# Live check: methane-rules

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version: sample-2 -> sample-3 (U1 narrowed; see below)

## U1: EU Methane Regulation amendment, Council adoption and OJ publication
- Verdict: WRONG in part. Council adoption happened on 10 Dec 2026, before as_of, so the gold's framing "whether and when the Council formally approves" is out of date. Official Journal publication: CONFIRMED not found by 12 Dec 2026.
- Sources:
  - Council of the EU, voting-result note 17089/26, "Brussels, 11 December 2026": https://data.consilium.europa.eu/doc/document/ST-17089-2026-INIT/en/pdf . Quote: "Voting result ... REGULATION OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL amending Regulation (EU) 2024/1787 on the reduction of methane emissions in the energy sector as regards the postponement of certain obligations ... Adoption of the legislative act ... 4220th meeting of the Council of the European Union (Transport, Telecommunication and Energy), 10 December 2026, Brussels". (The vote table in the annex is an image and was not readable.)
  - Council list of 'A' items 16851/26, 9 December 2026: https://data.consilium.europa.eu/doc/document/ST-16851-2026-INIT/en/pdf : item 1, "Amendments of Regulation (EU) 2024/1787 ... Adoption of the legislative act ... approved by Coreper, Part 1, on 09.12.2026", for the TTE Council of 10 December 2026.
  - Secondary: Eunews, 10 Dec 2026 (https://www.eunews.it/en/2026/12/10/natural-gas-the-eu-council-gives-the-green-light-to-updated-rules-for-fuel-importers/): "Today (10 December), the Council of the European Union gave its final go-ahead"; "the regulation will now be published in the Official Journal of the EU and will enter into force by the end of the year." Brussels Times, 10 Dec 2026, says the same.
  - EUR-Lex, Regulation (EU) 2024/1787 document information (https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:32024R1787, checked 2026-12-13): lists only "Corrected by 32024R1787R(01)" and "Amendment proposed by 52026PC0569"; no "Amended by" act. EUR-Lex search for "amending Regulation (EU) 2024/1787" in legal acts: "No results found."
- Fix (sample-3; backups in /private/tmp/claude-501/s/140619434523/scratchpad/methane-rules/live/):
  - U1 must now reads: "Whether and when the agreed amendment is published in the Official Journal (it enters into force the day after publication) is not confirmed: the Council's 'A' item note ... put approval to a forthcoming Council meeting (the Council's voting-result note 17089/26 of 11 December 2026, not in the pack, records adoption of the act at its 10 December 2026 meeting); until publication the Regulation's original dates remain in force." Credit unchanged (already credits pending or confirmed adoption; no side marked wrong on Council approval).
  - C1 conclusion: "take effect only once the Council approves the text and it is published" -> "take effect only once the text, after Council approval, is published in the Official Journal" (no longer implies approval is outstanding).
  - quality reader_task answer: "it still needs Council approval and publication" -> "it takes effect only on publication in the Official Journal after Council approval".
  - GOLD.md (header, C1, U1, reader task) and map.json (A0613->A1123 note) updated to match. T07 ("must be formally endorsed by the Council before it is published") is a true process statement and was kept.
  - checkgold: T 55, N 2, C 8, F 9, R 5, U 4; quote fails none; unknown gids none; dup ids 0; grader ok.

## U4: Canada-Alberta methane equivalency agreement not finalised by 12 Dec 2026
- Verdict: CONFIRMED
- Sources:
  - CEPA Registry, equivalency agreements page, "Date modified 2026-12-11": https://www.canada.ca/en/environment-climate-change/services/canadian-environmental-protection-act-registry/agreements/equivalency.html . Alberta methane entries are only the 2020 agreement (expired 26 Oct 2025) and the 2025 agreement (signed 3 Oct 2025, in force 23 Oct 2025, expires 23 Oct 2030). No 2026 Alberta methane agreement or draft is listed (the only new item is a proposed Nova Scotia electricity agreement of 12 Dec 2026).
  - Agreement in principle page (date 2026-03-25): https://www.canada.ca/en/services/environment/weather/climatechange/climate-plan/reducing-methane-emissions/agreement-principle.html : "Publish a draft equivalency agreement in 2026 for a 60-day public comment period, with the objective of concluding a final agreement by the end of 2026"; "Alberta's existing equivalency agreement will remain in place until the new agreement is finalised."
  - Web search found no Canada Gazette Part I notice of a 2026 draft and no finalisation announcement.
- Fix: none.

## Fairness fixes
- None decided by the lead for this topic beyond what the live checks require.
