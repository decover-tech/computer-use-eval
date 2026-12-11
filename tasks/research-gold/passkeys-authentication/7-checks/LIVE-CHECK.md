# Live check: passkeys-authentication

- Date checked: 2026-12-11
- Checker: model web check (Claude), not a human
- Gold as_of: 2026-12-08 (gold version sample-2, unchanged)

## T15: all YubiKey 5 Series below firmware 5.7 are affected by EUCLEAK; should T15 also accept CTRAPS?

- Verdict: **CONFIRMED** (T15 as written). Decision: T15 stays EUCLEAK-specific; CTRAPS is not accepted in place of EUCLEAK.
- Sources:
  - Yubico Security Advisory YSA-2024-03 (Infineon ECDSA private key recovery, i.e. EUCLEAK), https://www.yubico.com/support/security-advisories/ysa-2024-03/ (published 2024-09-03). Quote: "A vulnerability was discovered in Infineon's cryptographic library, which is utilized in YubiKey 5 Series, and Security Key Series with firmware prior to 5.7.0". Affected: "YubiKey 5 Series versions prior to 5.7". Severity Moderate, CVSS 4.9; requires "physical possession of the YubiKey".
  - EUCLEAK, https://eprint.iacr.org/2024/1380 (the T15 source): "All YubiKey 5 Series (with firmware version below 5.7) are impacted by the attack".
  - CTRAPS, https://arxiv.org/abs/2412.02349 (v2, 8 Dec 2025; IEEE EuroS&P 2025, pp. 1034-1048). Abstract: exploited "six popular authenticators, including a FIPS-certified one from Yubico, Feitian, SoloKeys, and Google."
  - Yubico Security Advisory YSA-2024-02 (CVE-2024-35311, "FIDO Relying Party Enumeration"), https://www.yubico.com/support/security-advisories/ysa-2024-02/ (published 2024-05-21). Quote: "To address a low severity privacy issue, Yubico has released updated firmware"; "All YubiKey 5 Series versions up to and including 5.4.3. Fixed in versions 5.7.0 and newer"; CVSS 3.3. The advisory does not name CTRAPS.
- Reasoning: both attacks are published and both reach firmware 5.4.3. EUCLEAK is the one that matters for an AAL3 decision: it recovers the ECDSA private key from any YubiKey 5 Series below 5.7, and Yubico's own advisory confirms it. CTRAPS tested a YubiKey 5 FIPS (not the scenario's plain 5 Series). Its Yubico-specific fix (CVE-2024-35311) is rated a low-severity privacy issue. An answer that names only CTRAPS gets the yes/no right but misses the key-extraction risk that drives the "replace the keys" action, so losing T15 is a fair penalty. T49 (CTRAPS: YubiKeys cannot be updated, so older keys stay vulnerable) already credits CTRAPS where it is decisive.
- Optional for the lead (not done here: the item is not WRONG): credit CTRAPS / CVE-2024-35311 as an extra, non-substitute point for part B.
- Fix: none.
