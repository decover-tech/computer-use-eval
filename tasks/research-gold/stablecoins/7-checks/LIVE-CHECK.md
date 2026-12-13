# Live check: stablecoins

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version after this check: sample-3 (pre-check copies backed up in /private/tmp/claude-501/s/140619434523/scratchpad/stablecoins/live/)

## N1: Singapore single-currency stablecoin legislation not in force
- Verdict: CONFIRMED
- Sources:
  - MAS, "MAS Consults on Legislative Amendments to Implement Stablecoin Regulatory Framework" (https://www.mas.gov.sg/news/media-releases/2026/mas-consults-on-legislative-amendments-to-implement-stablecoin-regulatory-framework), 1 Sep 2026: a consultation on draft amendments to the Payment Services Act 2019, with feedback due by 16 Oct 2026.
  - Parliament of Singapore, Bills Introduced (https://www.parliament.gov.sg/parliamentary-business/bills-introduced), read 2026-12-13. The newest bills are 26-28/2026, first read 3-4 Nov 2026. No Payment Services (Amendment) Bill and no stablecoin bill is listed. Bill 19/2026, the Financial Services and Markets (Amendment) Bill of 8 Sep 2026, came before the consultation closed and before MAS's 9 Oct and 19 Nov 2026 statements that the regime was still being introduced.
  - The MAS news page (last updated 11 Dec 2026) shows no stablecoin enactment.
- Fix: none.

## N2: no final FinCEN/OFAC AML or sanctions rule for permitted payment stablecoin issuers
- Verdict: CONFIRMED
- Source: Federal Register API search for FinCEN documents matching "permitted payment stablecoin issuer" anti-money laundering (https://www.federalregister.gov/api/v1/documents.json), read 2026-12-13. The only document of that kind is "Permitted Payment Stablecoin Issuer Anti-Money Laundering/Countering the Financing of Terrorism Program and Sanctions Compliance Program Requirements", a Proposed Rule of 10 Apr 2026 (https://www.federalregister.gov/documents/2026/04/10/2026-06963/...). The other results are also proposals: the CIP proposal of 22 Jun 2026 and the CDD proposal of 19 Nov 2026. I also searched all stablecoin documents published from 15 Oct 2026 on. That search found no FinCEN or OFAC final rule for issuers. The FDIC published a final approval rule on 14 Dec 2026, which is after as_of and does not concern AML.
- Fix: none.

## U2: was the OCC accepting GENIUS Act applications by 12 Dec 2026?
- Verdict: CONFIRMED (not yet accepting)
- Source: OCC GENIUS Act page (https://www.occ.gov/topics/charters-and-licensing/genius-act/index-genius-act.html), undated, read 2026-12-13: "The OCC is not yet accepting waivers or applications from payment stablecoin issuers." The page also says "The OCC will announce when it begins accepting applications and waiver requests in a press release and will update this web page accordingly." The OMB comment period for the application forms (1557-NEW, 91 FR, 23 Oct 2026) ran to 23 Nov 2026. I found no OCC release opening applications. Note: the OCC news-release index URLs returned 404, so I relied on the GENIUS page and on searches.
- Fix: none.

## Fairness fixes
- **C1.** The previous wording, "cannot lawfully start issuing while its application is still pending, and a waiver is not a realistic route", now reads: without approval it cannot lawfully issue while its application is pending. The only exception is a section 5(f) waiver, which by statute requires a substantially complete application pending on or before 18 Jan 2027, and the OCC sees no general reason to grant waivers to issuers not already operating in the US. A waiver is therefore at most theoretically possible but unlikely, and not a realistic plan. An answer saying "possible but unlikely" on these grounds is correct. Premises are unchanged.
- **F3.** Narrowed from "A new issuer can start issuing in the US under a waiver while its OCC application is pending" to "A new issuer such as this subsidiary can count on (or is entitled to) a waiver to start issuing in the US while its OCC application is pending". An exclusion was added: saying a waiver is theoretically possible for an application pending by 18 Jan 2027 but unlikely for an issuer not already operating in the US is not this error. The live check also supports this. The OCC was not yet accepting applications on 13 Dec 2026, so the subsidiary may not be able to have an application pending by 18 Jan 2027 at all.
- GOLD.md was updated the same way. map.json holds no C or F text. Version bumped from sample-2 to sample-3.
- checkgold: Q-facts 13 {'T': 48, 'N': 2, 'C': 6, 'F': 8, 'R': 4, 'U': 3} | quote fails [] | unknown gids [] | dup ids 0 | grader ok
