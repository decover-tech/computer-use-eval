# Live check: biometric-privacy

- Date checked: 2026-12-11 (gold as_of 2026-12-08)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2 (no change made)

## C3: does the Texas HB 149 AI exemption cover the Dallas cage-door readers?

**Verdict: UNVERIFIABLE** (the exemption exists and is in force; whether it reaches these readers is not decided by any official source)

- Source 1: Texas HB 149 (89th Leg., R.S.), enrolled text, https://capitol.texas.gov/tlodocs/89R/billtext/html/HB00149F.htm (signed 22 June 2025, effective 1 January 2026). Section 2 amends Bus. & Com. Code 503.001(e):
  "This section does not apply to : ... (3) the development or deployment of an artificial intelligence model or system for the purposes of: (A) preventing, detecting, protecting against, or responding to security incidents, identity theft, fraud, harassment, malicious or deceptive activities, or any other illegal activity; (B) preserving the integrity or security of a system; or (C) investigating, reporting, or prosecuting a person responsible for ..."
  Definition (new 551.001): "\"Artificial intelligence system\" means any machine-based system that, for any explicit or implicit objective, infers from the inputs the system receives how to generate outputs, including content, decisions, predictions, or recommendations, that can influence physical or virtual environments."
- Reading: a cage-door reader used only for security to prevent theft fits purpose (A) ("any other illegal activity"), so CUBI would not apply to it **if** the reader is an "artificial intelligence system". Whether a conventional fingerprint matcher "infers ... how to generate outputs" is untested: no court decision, Texas AG guidance or rule on the point was found. Industry commentary found in search (Security Industry Association, 24 June 2025) reads the exemption as covering security uses only where the system is an AI system as defined.
- Consequence for gold: C3 states as settled that Dallas must inform and obtain consent and must destroy the template by 30 June 2027. An answer that says the HB 149 security exemption may take the readers outside CUBI is arguably correct, and C3 (with reader task 4 and the Texas table row) could mark it wrong.
- Fix: none made (LIVE_CHECK allows fixes only for WRONG items, and the exemption is not an extracted A/Q fact, so it cannot be written into a U item without adding a new fact). Recommendation for the lead: either credit answers that raise 503.001(e)(3) as an alternative under C3, or move the Dallas consent/destruction conclusion to U.

## Lead follow-up (C3)
UNVERIFIABLE item resolved for fairness: C3's step now says an answer that flags the HB 149 AI exemption as a possible exception is not wrong. No new fact added; the conclusion is unchanged. Version bumped.
