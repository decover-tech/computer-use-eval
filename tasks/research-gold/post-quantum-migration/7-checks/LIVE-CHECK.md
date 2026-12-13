# Live check: post-quantum-migration

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version checked: sample-2 (no change made)

## N2: no RFC for post-quantum authentication in TLS 1.3 (ML-DSA draft on appeal hold)

**Verdict: CONFIRMED**

- Source 1: IETF Datatracker, draft-ietf-tls-mldsa, https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/ (fetched 13 Dec 2026): latest revision -06 (2026-09-11); IESG state "RFC Ed Queue"; RFC Editor status "blocked: Stream Hold"; no RFC number.
- Source 2: history, https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/history/ : 2026-11-24 "RPC status changed to blocked: Stream Hold from Awaiting First editor"; 2026-11-24 comment "The IAB has received an appeal on this document." No later entry.
- Source 3: TLS WG documents, https://datatracker.ietf.org/wg/tls/documents/ : 2026 RFCs are key-exchange or other topics (e.g. RFC 9954 "Hybrid Key Exchange in TLS 1.3", RFC 10024 "PQ/T Hybrid Key Agreement Mechanisms for TLS 1.3"); "Use of Composite ML-DSA in TLS 1.3" (draft-ietf-tls-composite-mldsa-00) is in WG Last Call; the other PQ-authentication drafts are individual I-Ds.
- Fix: none.

## N3: no RFC for post-quantum signatures in SSH

**Verdict: CONFIRMED**

- Source: IETF Datatracker, sshm WG documents, https://datatracker.ietf.org/wg/sshm/documents/ (fetched 13 Dec 2026). WG RFCs: RFC 9941 (sntrup761x25519-sha512 key exchange), RFC 9987 (SSH Agent Protocol), RFC 10042 (hybrid key exchange with ML-KEM). Signature drafts are all I-Ds: "draft-ietf-sshm-composite-sigs-01 Post-Quantum Composite Signatures in SSH 2026-11-17 I-D, WG Document"; draft-sfluhrer-ssh-mldsa-08 (2026-08-28); draft-sun-ssh-composite-sigs-03; draft-rpe-ssh-x509-mldsa-01.
- Note: draft-becker-cnsa2-ssh-profile-08 ("CNSA 2.0 Profile for SSH", 2026-12-03) has been sent to the RFC Editor (Informational) but is "blocked by Stream Hold"; it is not an RFC. If published later it would be a profile, not the signature specification itself.
- Fix: none.

## U1: FAR post-quantum proposed rule published by 12 Dec 2026?

**Verdict: CONFIRMED (still unpublished on as_of; U1 stands)**

- Source 1: Federal Register API, all proposed rules containing "cryptographic" published since 22 Jun 2026, https://www.federalregister.gov/api/v1/documents.json?conditions[term]=cryptographic&conditions[type][]=PRORULE&conditions[publication_date][gte]=2026-06-22 (queried 13 Dec 2026; index runs to 14 Dec 2026): 10 results from SEC, CFTC, Federal Reserve, Treasury/FinCEN, FCC and DHS; none from the FAR Council (DoD/GSA/NASA).
- Source 2: Federal Register API, all documents containing "post-quantum" since 22 Jun 2026: only the two presidential documents of 25 Jun 2026 ("Securing the Nation Against Advanced Cryptographic Attacks", FR Doc. 2026-12909; "Ushering in the Next Frontier of Quantum Innovation", 2026-12910) plus unrelated items; no FAR rule.
- Secondary: IonQ blog, "The Post-Quantum Deadline for Federal Contractors Is Closer Than It Looks" (23 Nov 2026), describes the rule as not yet published and expected around 19 Dec 2026.
- Watch: the 180-day deadline is 19 Dec 2026, so the rule may appear after as_of (would be CHANGED-AFTER, not a gold error).
- Fix: none.
