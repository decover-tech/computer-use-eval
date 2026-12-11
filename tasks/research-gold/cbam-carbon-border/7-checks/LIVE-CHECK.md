# Live check: cbam-carbon-border

- Date checked: 2026-12-11
- Checker: model web check (Claude), not a human
- Gold as_of: 2026-12-08 (gold version sample-2, unchanged)
- Items: N1, N2, N3 (from HAND-CHECKS.md)

## N1: no adopted act extends CBAM to downstream goods

**Verdict: CONFIRMED** (with a stale-basis note; see below)

- Council of the EU press release, 1 December 2026, "Carbon border adjustment mechanism: Council and Parliament strike deal on stronger rules":
  https://www.consilium.europa.eu/en/press/press-releases/2026/12/01/carbon-border-adjustment-mechanism-council-and-parliament-strike-deal-on-stronger-rules/
  The page returns a browser check (HTTP 403) to automated fetches. The quotes below come from the search engine's extract of the official page:
  - "the co-legislators agreed to extend CBAM's scope to 417 such downstream goods whose import could otherwise be used to circumvent CBAM, as of 1 January 2028"
  - "The full legal text, including the list of products covered, will be published once it has been finalised at technical level and before final formal adoption."
- Secondary confirmation: EUROMETAL, 2 December 2026, https://eurometal.net/european-council-parliament-provisionally-agree-cbam-downstream-extension/ : "The proposal, which still needs to be adopted ..."; "The full agreement text is yet to be published."
- EUR-Lex (Publications Office SPARQL endpoint, queried 2026-12-11): no act amending Regulation (EU) 2023/956 after Regulation (EU) 2025/2083 (8 Oct 2025). The only acts dated after 27 Nov 2026 that cite it are a corrigendum, 32023R0956R(05).

Reason: on 8 December 2026 only a provisional political agreement existed; it was not adopted. So the extension was not law and the fabricated components were not in scope. N1's wording ("No adopted EU act ... still a legislative proposal ... not law") holds.

Note for the lead (no fix made, since the item is not WRONG):
- N1's basis says the Parliament legislative train of 20 Nov 2026 "reports no agreement". That was true on that date, but a provisional agreement followed on 1 Dec 2026, before as_of.
- U2 ("the Council wants roughly double and the Parliament about 400, and the final text is not agreed") is now stale on scope. The co-legislators politically agreed 417 goods from 1 Jan 2028. The legal text and the product list are still being finalised, so "final text not agreed" is literally defensible, and U2's credit (components may or may not be covered) still holds because the list is unpublished.
- F9 ("has been extended ... from 1 January 2028") is still false, since there is no formal adoption.
- Consider whether a correct answer that reports the 1 Dec deal should get explicit credit. That would mean adding a new fact, which is outside the scope of this check.

Fix: none.

## N2: UK not added to Annex III

**Verdict: CONFIRMED**

- EU Publications Office SPARQL (EUR-Lex metadata), queried 2026-12-11, for every act linked to CELEX 32023R0956 since 1 June 2026. The only acts "based on" the Regulation are:
  - 32026R1740, Implementing Reg. of 20 July 2026, correcting Implementing Regulation (EU) 2025/2621;
  - 32026R2498, Implementing Reg. of 5 November 2026: "laying down rules ... as regards the conversion of the carbon price paid in a third country into a corresponding reduction in the number of CBAM certificates";
  - 52026XC04231, the list of competent authorities.

  There is no delegated act amending Annex III. The only Annex III change is the Iceland/Norway deletion through Council Decision (EU) 2026/2240 (24 Sep 2026), which is already in gold as T43.
- Endpoint: https://publications.europa.eu/webapi/rdf/sparql . Consistent with the Commission news of 20 Nov 2026 (in the pack, A0268): "Annex III of EU CBAM Regulation will need to be amended through a delegated act".

Fix: none.

## N3: no WTO panel ruling in DS639

**Verdict: CONFIRMED**

- WTO, DS639 case page, "summary ... up to date at 11 December 2026": https://www.wto.org/english/tratop_e/dispu_e/cases_e/ds639_e.htm
- Quote: "Panel established, but not yet composed on 25 September 2026" and "At its meeting on 25 September 2026, the DSB established a panel."
- No panel composition and no report circulation are recorded.

Fix: none.

## Lead follow-up (U2, N1 basis)
U2 said "the final text is not agreed", which was false by 8 Dec (provisional agreement 1 Dec 2026). U2 now says only that no amending act is adopted or published, and its credit accepts an answer reporting the provisional agreement as long as it does not treat it as law. N1 basis records this check. Version bumped.
