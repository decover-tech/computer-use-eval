# Live check: medicare-drug-negotiation

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version: sample-2 (unchanged; no item was WRONG)

## N1: no final GUARD Model rule as of 12 Dec 2026
- Verdict: CONFIRMED
- Sources:
  - Federal Register API, search "GUARD Model", newest first (checked 2026-12-13): https://www.federalregister.gov/api/v1/documents.json?conditions[term]=%22GUARD%20Model%22&order=newest&per_page=10 . The only GUARD document is "Guarding U.S. Medicare Against Rising Drug Costs (GUARD) Model", type "Proposed Rule", publication date 2025-12-23, doc 2025-23705. The newest related item is the GLOBE Model final "Rule" of 2026-10-02 (doc 2026-20281).
  - OIRA, RIN 0938-AV74: https://www.reginfo.gov/public/do/eoDetails?rrid=1134711 : "Stage: Proposed Rule", received 10/02/2025, concluded 12/18/2025, "Consistent with Change" (the proposed rule's review; no final-rule publication).
  - CMS GUARD page (https://www.cms.gov/priorities/innovation/innovation-models/guard) returned HTTP 403 to the fetcher; not used.
- Fix: none.

## U1: D.C. Cir. No. 25-5425 (Teva), en banc petition
- Verdict: CONFIRMED (the gold already credits "pending" or "denied 8 Dec 2026"; the primary order now confirms the denial)
- Source: D.C. Circuit order, No. 25-5425, "Filed On: December 8, 2026", copy on the Georgetown litigation tracker: https://litigationtracker.law.georgetown.edu/wp-content/uploads/2025/12/Teva_2026.12.08_ORDER-ON-PETITION-FOR-REHEARING-EN-BANC.pdf (docket page https://litigationtracker.law.georgetown.edu/litigation/teva-pharmaceuticals-usa-inc-et-al-v-kennedy-et-al/ lists "ORDER ON PETITION FOR REHEARING EN BANC (Dec 8, 2026)").
- What the order says: before Srinivasan, C.J., and Henderson, Millett, Pillard, Wilkins, Katsas, Rao, Walker, Childs, Pan and Garcia, JJ.; per curiam: "Upon consideration of appellees' petition for rehearing en banc, the response thereto, the 28(j) letter, and the absence of a request by any member of the court for a vote, it is ORDERED that the petition be denied." No judge requested a vote; no dissent or statement is attached.
- Fix: none. The fairness decision stands (credit either "pending" or "denied"); note that an answer saying "denied on 8 December 2026" is now confirmed by the primary order, and "pending" is out of date but still credited by the audit's decision.

## U2 (and U1 remainder): NICA rehearing, AbbVie (Botox) appeal, 30 Nov-12 Dec 2026
- Verdict: CONFIRMED (no decision found in the window)
- Sources (Georgetown tracker docket pages, checked 2026-12-13):
  - NICA v. Kennedy (5th Cir.): https://litigationtracker.law.georgetown.edu/litigation/national-infusion-center-association-et-al-v-kennedy-et-al/ . Latest entries: "PLAINTIFFS' REPLY RE: PETITION FOR REHEARING EN BANC (Nov 13, 2026)", "DEFENDANTS' RESPONSE TO PETITION FOR REHEARING EN BANC (Nov 1, 2026)", "ORDER (Oct 15, 2026)" (withholding mandate). No order on the petition is listed.
  - AbbVie v. HHS (D.D.C. 1:26-cv-00431, Botox): https://litigationtracker.law.georgetown.edu/litigation/abbvie-inc-v-department-of-health-and-human-services-et-al/ . Latest entry: "DECLARATION OF DALIA A. MAHMOUD (Nov 17, 2026)"; the merits entries are "OPINION (Oct 29, 2026)" and "ORDER ON MOTION FOR SUMMARY JUDGMENT (Oct 29, 2026)". No notice of appeal or appellate decision is listed; web search found none.
- Limits: PACER/CourtListener dockets need login, so absence rests on the tracker and web search.
- Fix: none.

## Fairness fixes
- None decided by the lead for this topic beyond what the live checks require.
- Medicare U1: the existing audit credit (either "pending" or "denied on 8 Dec 2026") is kept; the D.C. Circuit order of 8 Dec 2026 is recorded above.
