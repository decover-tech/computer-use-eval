# Audit: passkeys-authentication gold

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as of 2026-12-08) -> now sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/passkeys-authentication/audit/ (gold.json, QUESTION.txt, map.json, GOLD.md.pre)
- Method: every item checked against the frozen pack only (3-pack/evidence, index.csv, 4-facts agreed/queue); no 1-links texts or runs opened; no web, no paid scripts.

## Items checked

| Bucket | Checked |
|---|---|
| T | 54 |
| N | 1 |
| C | 6 |
| F | 9 |
| R | 5 |
| U | 2 |
| reader_tasks | 7 |
| deliverable_spec | 5 |
| Question parts (A-E) | 5 |
| **Total** | **94** |

Currency checks made against later documents in the pack: Microsoft retirement overview (last updated 2026-12-07), retirement experience page, retirement FAQ (2026-12-04), Entra what's-new (2026-12-03); WebAuthn L3 REC (FIDO, 31 Aug 2026), W3C L3 CR snapshot (26 May 2026), L4 FPWD (15 Sep 2026); CXF 1.0 PS errata (9 Mar 2026), Proximity Exchange Protocol WD (17 Jul 2026, a different spec); FIDO 7-billion post and Passkey Index 2026 (15 Oct 2026) vs every later secondary page; NCSC news 23 Apr 2026 vs 15 Jan 2025 blog and 7 May 2025 news; Cyber Essentials v3.3 (Apr 2026); final SP 800-63B-4 (DOI text and pages.nist.gov AAL/syncable pages). No later document changes the dates, statuses or figures in the gold.

## Confirmed errors (5)

1. **T16 (A0036)**: the statement said Yubico switched cryptolib in "YubiKey firmware 5.7 update 8". The "8" is footnote 8 in the NinjaLab EUCLEAK report (timeline entry "May 6th, 2024: – YubiKey firmware 5.7 update 8, ..." followed by footnote "8https://yubi.co/yubikey-5-7-authenticator-7-blog"). There is no "update 8". Evidence: 06f48c7a4d6a59d7ccbe (NinjaLab, 22.10.24). Fix: the statement now reads "With the YubiKey firmware 5.7 update (6 May 2024), Yubico switched from the Infineon cryptographic library to its own." The quote is unchanged.
2. **T40 (A0521)**: passkey sign-in 2.8x faster. Part E asks only how many passkeys are in use and how much they are used where offered. Speed is not asked, so this scores something the question does not ask (rule 5). Fix: removed.
3. **T41 (A0522)**: 8 of 8 participants report fewer successful phishing attacks. Same reason as T40: not asked in E. Fix: removed.
4. **C1**: the conclusion said the site "must not refuse synced passkeys" for lacking attestation or for the backup flag. Final SP 800-63B-4 Appendix B says only SHOULD NOT ("Agencies SHOULD NOT condition acceptance based on this flag for public-facing applications"; "The unavailability of attestations SHOULD NOT block ..."), and verifiers MAY use the Backup State flag to set restrictions. Evidence: c5539f30292309274638 / 4e1a8340ccd4a3f18283 (SP 800-63B-4, July 2025). Fix: C1 now says "should not (NIST: SHOULD NOT) refuse ... or condition acceptance on the backup-state flag". T07 and T08 already used "should not".
5. **Question part (A)**: asked "what it must not make a condition of accepting one". The only correct answers are SHOULD NOT items, so the wording assumed a prohibition that the source does not contain, and a precise answer would have to correct the question. Fix: changed to "what it should not make a condition of accepting one". This is the only change to QUESTION.txt.

Error rate: 5 / 94 = 5.3%.

## Doubtful (not changed)

- **T15 / C2 / reader task 2 (second published attack)**: CTRAPS (arXiv 2412.02349v2, EURECOM, 8 Dec 2025; evidence 3714776e713a4eaaf6a6) tested a YubiKey 5 FIPS on firmware **5.4.3**, the scenario's exact version, and Q0552 says all six authenticators tested were vulnerable (CVE-2024-35311 fixed only in newer firmware, Q0554/Q0555). The gold names only EUCLEAK as the attack that affects the keys. An answer that names CTRAPS (and not EUCLEAK) answers "whether any published attack affects" correctly but would miss the critical T15. Possible fix: add Q0552 as a 2of3 T for part B, or make T15 accept either attack. The scenario says "YubiKey 5 Series", not FIPS, and some CTRAPS attacks may not reach every model, so I did not change it.
- **T02 (A0897)**: the quote comes from the 2nd public draft page ("provided for public feedback"). The statement itself is true of the final text, where Appendix B "is normative" (c5539f...). A source swap to the final would be cleaner. The statement is not wrong.
- **T10 (A0633)**: "Verifiers SHALL offer at least one phishing-resistant authentication option at AAL2" is correct and current, but part A does not ask about it directly; it relates only loosely to "still meet the contract".
- **R2**: it penalises refusing synced passkeys on the backup flag or attestation. NIST says SHOULD NOT, not SHALL NOT, and verifiers MAY use the BS flag. R2 is fair as a recommendation error, but an answer that correctly says "NIST permits but discourages it" must not be caught by it.
- **FIPS 140 status of standard YubiKey 5 Series**: AAL3 requires FIPS 140 Level 1 validation (T14). The pack does not say whether the admins' non-FIPS YubiKey 5 keys are validated. The gold does not score it either way, so I left it alone.

## Extraction misses / notes

- 2b499aa361e94bd9cd9a (retirement experience page): for NPS-protected VPNs, "Azure VPN Gateway point-to-site RADIUS with NPS ... doesn't support methods that require code entry in the VPN client, including TOTP", and "NPS doesn't support Authenticator number matching". These are useful for the VPN action, but no model extracted them (no agreed or queue fact).
- d1b199ac59a80aa7fa5e (FAQ): "Passkey (FIDO2) registration and authentication are generally available for internal guest users" (A1027, agreed). This sharpens C3 for the 40 contractors but is not used in the gold. It was not added because of the rule against growing T.
- f02658d630cf152b2202: CYOT telephony providers are in "private preview" (Soprano, Telesign) until general availability. T52 states the 30 October 2026 date without the preview status. No model extracted the preview status.

## Validation

`checkgold.py passkeys-authentication`: T 52, N 1, C 6, F 9, R 5, U 2; quote fails [], unknown gids [], dup ids 0, grader ok. T ids are not renumbered: T40 and T41 are simply absent.
