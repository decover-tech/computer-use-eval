# Live check: ai-hiring-rules

- Date checked: 2026-12-11 (gold as_of 2026-12-08)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2 (no change made)

## N1: Colorado SB 26-189 imposes no impact-assessment / annual-review / bias-audit duty

**Verdict: CONFIRMED**

- Source 1: Colorado Department of Law, ADMT / Chatbot Safety rulemaking page, https://coag.gov/ai/ (page fetched 2026-12-11; describes adoption on 19 November 2026).
  Quote: "On November 19, 2026, the Department adopted the ADMT & Chatbot Safety Act Rules (docx). As the final step in the rulemaking process, the Department has requested a formal opinion on the adopted rules from the Attorney General ... the rules will become final twenty days after publication".
- Source 2: the adopted rules linked from that page, "November_18_Final_Double_Redline.docx", https://coag.gov/app/uploads/2026/11/November_18_Final_Double_Redline.docx (4 CCR 904-6, adopted 19 November 2026).
  The rules have 15 parts: Rule 1 General Applicability, 2 Definitions, 3 Consumer Communications, 4 ADMT Multiparty Arrangements, 5 Covered ADMT Developer Obligations, 6 Material Influence, 7 ADMT Adverse Outcome Disclosures, 8 ADMT Consumer Rights, 9-13 chatbot rules, 14 Annual Report (chatbot operators only: "An Operator shall create an Annual Report as required by section 6-1-1710(6), C.R.S."), 15 Incorporations by Reference. A full-text search of the adopted text (deletions removed) finds no "impact assessment", "risk assessment", "risk management", "audit" or "annual review" duty for deployers.
- Note: the page also confirms the rules were not yet final on as_of (awaiting the AG opinion and publication), which agrees with U1.
- Fix: none.

## N2: No federal statute preempts state/city AI-in-hiring rules

**Verdict: CONFIRMED**

- Source: Congress.gov API, list of public laws of the 119th Congress, https://api.congress.gov/v3/law/119 (fetched 2026-12-11; 157 laws, latest dated 2026-12-09).
  None of the 157 titles concerns artificial intelligence. Laws enacted 1-8 December 2026: PL 119-150, 119-152, 119-153 (Safe Cloud Storage Act), 119-154 (2 Dec) and PL 119-155, H.R. 2347 "Bipartisan American Affordability and Jobs Act of 2026" (3 Dec: "Became Public Law No: 119-155."). The enrolled text of H.R. 2347 (https://www.congress.gov/119/bills/hr2347/BILLS-119hr2347enr.htm) mentions AI only for permitting tools and data-centre load sites and contains no "preempt" language; the Safe Cloud Storage Act text has no AI reference.
- Supporting secondary: Consilium Law, 4 June 2026, https://consilium.law/sparkpoint/state-ai-compliance-file/ : "Federal preemption of state AI laws never arrived." Reporting found in search describes the FY2027 NDAA as still in conference in early December 2026 and the Great American AI Act draft as not enacted.
- Fix: none.
