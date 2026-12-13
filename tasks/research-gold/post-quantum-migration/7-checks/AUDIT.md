# Independent audit: post-quantum-migration

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> now **sample-2**
- Method: method/GOLD_AUDIT.md, with method/GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md. Frozen pack only (3-pack/evidence, index.csv, negative/ for traps only, 4-facts). No 1-links/*.txt (except links.csv), no runs/, no web, no paid scripts.
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/post-quantum-migration/audit/{gold.json,QUESTION.txt,map.json}
- Validation after fixes: `checkgold.py post-quantum-migration` -> T 48, N 3, C 6, F 7, R 3, U 4; quote fails []; unknown gids []; dup ids 0; grader ok.

## Items checked

| Bucket | Checked | Confirmed errors |
|---|---|---|
| T | 48 | 0 |
| N | 3 | 1 (N2) |
| C | 6 | 3 (C1, C4, C6) |
| F | 7 | 0 |
| R | 3 | 0 |
| U | 3 | 1 (U2) |
| reader_tasks | 8 | 1 (task 1) |
| deliverable_spec | 5 | 0 |
| Question (scenario + parts A-E + deliverable) | 1 | 0 |
| **Total** | **84** | **6** |

Every cited gid (T gid, C premises, F refuted_by, R/U facts, reader_task from, map ids) resolves to a document that exists in 3-pack/evidence/ (none points to a dropped duplicate). For each item I searched the evidence for later documents (Nov-Dec 2026: NIST 3 Dec statement, Chrome/CCADB 4 Dec, Microsoft 4 Dec, GTS 4 Dec, NCSC 1/2/4 Dec, NSA Dec 2026 advisory, ONCD 2 Dec joint statement, Federal Register 8 Dec, IETF datatracker records up to 11 Dec, measurement papers of 6 Nov 2026).

## Confirmed errors and fixes

1. **C1 (part A, critical)**: stated as settled that "RSA, ECDSA and ECDH remain permitted under NIST standards until 2035 but are deprecated after 2030". The NIST statement of **3 Dec 2026** (doc 184a7b46678cd104afd1, line 240-241) says the projections must be re-evaluated and that NIST "is assessing the adequacy of current quantum-vulnerable encryption standards and will soon release a revised and more aggressive deprecation timeline". The IR 8547 dates (doc b689f8173ebe01f7f9fa, Oct 2026) are still the only published dates as of 12 Dec 2026 (no later NIST document in the pack), so T06 stays, but C1 must not present them as a stable horizon. Fix: C1 now gives the IR 8547 dates as the current published position and says a more aggressive timeline has been announced; Q0289 added to premises.
2. **U2 (part A)**: framed the open question as "whether NIST will bring forward" the dates and reported only that projections "must be re-evaluated". The same statement says NIST *will* release a revised, more aggressive timeline; what is open is the new dates, not whether they change. Fix: U2 rewritten (what the revised timeline will say; until then IR 8547's 2030/2035 apply); credit now for flagging the announced, unpublished earlier timeline. map.json U2 note updated. The "will soon release" sentence is not an A/Q fact (single.json S807/S810 only), so it is cited as source text, not as a T.
3. **N2 (part D)**: "No RFC yet standardises post-quantum authentication **(signatures or certificates)** in TLS 1.3" would penalise a correct answer that cites the standardised PQ certificate formats: RFC 9881 (ML-DSA in X.509, Proposed Standard, Oct 2025; Q0078, A1172, doc 062d1d6c6e6b1fc4da13) and RFC 10073 (composite ML-DSA in X.509, Proposed Standard, Nov 2026; Q0418, doc 287897b411dbdbe2bb50). The basis also missed that draft-ietf-tls-mldsa is now **blocked: Stream Hold** pending an IAB appeal (datatracker history 24 Nov 2026, doc b1e2b7b5d5a0b55d33e5 / c4fabc2dd5309568b3bb; Q1919). Fix: absence scoped to TLS 1.3 authentication, certificate-format RFCs named as compatible, appeal hold added to must and basis; map.json note updated. Still "NEEDS a hand check" for an RFC number between 24 Nov and 12 Dec (unlikely under the hold).
4. **C4 (part E, critical)**: stated as fixed that Chrome "starts rejecting" P-256 CA chains on 15 March 2027. The Chrome Root Program post (doc 7285e920f24ffed24329, 4 Dec 2026) says Chrome "plans to" block, that subscriber keys are unaffected "at this time", and "That could mean moving this date earlier, or restricting additional algorithms or key sizes, including for subscriber certificates. We may need to do so with less notice". Fix: C4 says "plans to", notes the date may move earlier so the change should be made now, and "at this time" for the server key. **U4 added** (part E; facts A0612, Q1056): whether Chrome keeps the date or brings it forward / extends to subscriber keys. The "may move earlier" sentence is extracted only in single.json (S3285), so it is not a T.
5. **Reader task 1**: same defect as C4 ("Chrome rejects" as certain). Fix: "plans to reject ... (Chrome says the date may move earlier)".
6. **C6 (part E)**: "Post-quantum key exchange is already mainstream (about half of measured websites...)". A later measurement (doc 58a1815374440b6a8c7d, 6 Nov 2026; A0481) finds PQC support on only 9.1% of sampled HTTPS origin servers (10,000 IPs), versus 49.3% of 32,011 popular domains (A0880, Jun 2026). Both are valid measurement bases; C6 as written could mark an answer citing the lower figure as missing the conclusion. Fix: C6 now says widely deployed on popular domains and large providers, much lower counted by origin server; A0481 added to premises; map.json "contradicts (not a real conflict)" entry added.

Ids are unchanged; U4 is new. No T, F or R item changed. QUESTION.txt unchanged. GOLD.md regenerated from gold.json.

## Topic-specific checks requested

- **NIST deprecation dates vs the 3 Dec 2026 statement**: T06 (IR 8547: deprecated after 2030, disallowed after 2035) is supported verbatim and is still the published position on 12 Dec 2026; no revised timeline is in the pack (only secondary pages in negative/ reporting the announcement). T06 is fair to an answer that gives these dates and adds that NIST announced an earlier timeline; F1 (only 112-bit deprecated) stays false under both the current and any more aggressive timeline; R3 does not penalise using earlier dates. The unfairness was in C1/U2 (fixed above).
- **Chrome's possibly earlier P-256 date**: not handled in sample-1; now handled in C4, reader task 1 and U4. Nothing in F/R penalises an answer that advises acting before 15 March 2027 or warns that the date may move.

## Doubtful items (not changed)

- **Microsoft P-256 root removal**: Windows 23 Feb 2027, Edge 15 Mar 2027 (Q1016, Q1017; doc 7902de6665291d59be9e / 705caf5badf4047a1fca, 4 Dec 2026). It removes trust in P-256 *roots*; the scenario fixes only the intermediate and leaf keys, not the root, so the Windows date cannot be scored. An answer that mentions it conditionally is not penalised by any F/R. If the scenario is revised, stating the root's key type would make this determinate.
- **Google Trust Services P-256 intermediate revocation** "in the near future" (doc b4e3a8be76a92f4956f7, 4 Dec 2026; single.json S5185 only). Relevant if the scenario's CA is GTS (Google-managed certificates on Google Cloud load balancers can be GTS-issued); the scenario names no CA, so not scorable.
- **Part A, signature parameter sets**: the question asks for parameter sets for signatures, but the gold scores parameter sets only for ML-KEM (T03). IR 8547 lists ML-DSA-44/65/87 without a default recommendation, and no A/Q fact recommends one. Partly unscored; not changed.
- **T27** (draft-ietf-tls-mldsa "IESG: RFC Ed Queue", from the TLS WG document list) is still true but no longer the most current status (blocked by stream hold, Q1919); now covered in N2, so T27 kept.
- **C2** says "our web application and SFTP service must support these by then", where "these" includes TLS 1.3 support by 2 Jan 2030; TLS 1.3 does not apply to SFTP. Reads as loose wording, not a wrong deadline; not changed.
- **Question part (A)** "whether recently published cryptanalysis gives us any reason to choose differently" and **(B)** "whether any rule binding on federal contractors is already in force" hint that such cryptanalysis / a pending rule exist. Mild leakage, but a reader in this role would know of both from the news; kept as pass 1 did.
- **T04** (FIPS 204/205) is sourced from a measurement paper (arXiv 2607.29005) rather than NIST; the statement is correct and the quote verified, so kept.

## Extraction misses (not added as facts)

- 184a7b46678cd104afd1 (NIST, 3 Dec 2026): "NIST is assessing the adequacy of current quantum-vulnerable encryption standards and will soon release a revised and more aggressive deprecation timeline that emphasizes PQC deployment" (single.json S806/S807/S810/S811 only).
- 7285e920f24ffed24329 (Chrome Root Program, 4 Dec 2026): Chrome may move the 15 March 2027 date earlier or restrict subscriber certificates (single.json S3285 only); site operators should replace affected certificates before 15 March 2027 (S3283 only).
- b4e3a8be76a92f4956f7 (GTS, 4 Dec 2026): planned revocation of GTS ECDSA P-256 intermediates (single.json S5185-S5187 only).

## Error rate

6 confirmed errors / 84 items checked = **7.1%** (one further item, U4, added as part of fixing C4).
