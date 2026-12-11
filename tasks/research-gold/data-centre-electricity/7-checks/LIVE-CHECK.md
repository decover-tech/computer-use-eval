# Live check: data-centre-electricity

- Date checked: 2026-12-11 (gold as_of 2026-12-08)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2 (no change made)

## N2: No federal rule yet requires US data centres to report energy use to EIA; Form EIA-872 is only proposed

**Verdict: CONFIRMED**

- Source: EIA, "Agency Information Collection Proposed New Survey", Federal Register document 2026-24077, public-inspection copy https://public-inspection.federalregister.gov/2026-24077.pdf (scheduled for publication 2026-11-27; https://www.federalregister.gov/d/2026-24077).
  Quotes: "ACTION: Notice and request for comments." / "EIA invites public comment on the proposed collection of information, Data Center Energy Consumption Survey (DCECS), as required under the Paperwork Reduction Act of 1995." / "(1) OMB No.: New; ... (3) Type of Request: New;" / "EIA will be conducting DCECS in 2027".
- Reasoning: this is the first (60-day) PRA notice; comments run to 26 January 2027, so no OMB approval (which needs a later 30-day notice) could exist on 8 December 2026. Search found no final notice or OMB control number.
- Fix: none.

## F7 (audit item): did PJM seek rehearing of FERC's 9 Oct 2026 rejection of IRAS?

**Verdict: CONFIRMED (F7 stands: no PJM rehearing; PJM complied)**

- Source 1: PJM, "Thirty-Day Compliance Filing to the Commission's October 9, 2026 Order on PJM's Large Load Definition and Large Load Registry", Docket ER26-3515-002, dated 9 November 2026, https://www.pjm.com/pjmfiles/directory/etariff/FercDockets/9976/20261109-er26-3515-002.pdf
  Quote: "PJM has also updated the information that must be provided for inclusion in the Large Load Registry to remove previously identified items that are part of the IRAS package (specifically, the amount of BYONC brought by a particular Large Load and the allocated RBP UCAP MW quantity)."
- Source 2: PJM MC Legal Report (Members Committee, 28 Oct 2026), https://www.pjm.com/-/media/DotCom/committees-groups/committees/mc/2026/20261028/20261028-item-05c---pjm-regulatory-report.pdf
  Quote: "On October 9, 2026, in Docket No. ER26-3515, the Commission issued an Order Accepting Tariff Revisions in Part and Rejecting Tariff Revisions in Part. The Commission directed PJM to submit a compliance filing by November 8, 2026 ..."
- Secondary (to locate docket activity): AI Data Center Insights, "The Changelog — Edition 17", 12 Nov 2026, https://aidatacenterinsights.substack.com/p/the-changelog-edition-17 : the only rehearing request reported in ER26-3515 was filed on 9 Nov 2026 by the Ohio Consumers' Counsel and concerns access to Large Load Registry information ("allows PJM to exclude state consumer advocate offices"), not IRAS. No PJM rehearing request or IRAS refiling was found.
- Note: not checked in FERC eLibrary directly (not reachable through the tools); the 30-day rehearing window closed on about 8-9 Nov 2026, and PJM's own filing on that date is a compliance filing that strips IRAS items.
- Fix: none.

## Audit item: is the Irish judicial review of CRU/2025236 still pending?

**Verdict: CONFIRMED pending on as_of (judgment reserved 18 Nov 2026; no judgment found up to 11 Dec 2026)**

- Source 1: Irish Examiner, "Regulator denies breaching climate legislation with data centre framework", 18 Nov 2026, https://www.irishexaminer.com/news/courtandcrime/arid-41939541.html
  Quote: "Judge Micheál O'Connell reserved his decision in the case."
- Source 2: Irish Times, "Environmental groups granted leave to challenge data centre policy", 28 Apr 2026, https://www.irishtimes.com/ireland/2026/04/28/environmental-groups-granted-leave-to-challenge-data-centre-policy/ (leave granted 27 Apr 2026 to Friends of the Irish Environment, Friends of the Earth Ireland and ClientEarth); Irish Times, "High Court begins hearing challenge to data centre energy policy", 17 Nov 2026.
- Note: the court is not a primary source here (Courts Service judgments not located); the claimants' own page (https://www.friendsoftheirishenvironment.org/library/legal-challenge-to-cru-on-data-centres) is only updated to 30 Apr 2026. The relief sought includes an order quashing the CRU decision, so the Cork-row terms (C3, T22-T26) are open to challenge. This is a candidate U point for the lead; the gold currently has no U for it.
- Fix: none (no gold item is wrong; adding a U is the lead's decision).

## Lead follow-up (Irish judicial review)
Added U5 from Q1911 (2 of 3 models; quote read in context in the EirGrid DCCOPP v3 paper, 20 May 2026): the CRU large-energy-user connection policy is under judicial review, and judgment was reserved in Nov 2026 per this live check. An answer applying the current policy is not marked wrong. Version bumped.
