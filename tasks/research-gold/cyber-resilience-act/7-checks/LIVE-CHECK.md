# Live check: cyber-resilience-act

- Date checked: 2026-12-11
- Checker: model web check (Claude), not a human
- Gold as_of: 2026-12-08 (gold version sample-2, unchanged)
- Items:
  - N2 and N3 (from HAND-CHECKS.md);
  - the audit item on whether the 7 corrigenda (Jul 2025 to Oct 2026) touch Articles 14, 32, 64 or 71.

## N2: no harmonised standard cited in the OJ for the CRA

**Verdict: CONFIRMED**

- EU Publications Office SPARQL (EUR-Lex metadata), queried 2026-12-11, for all acts based on, correcting or citing CELEX 32024R2847 since September 2026. The results:
  - Commission guidance 52026XC06013 (17 Nov 2026);
  - proposals and staff documents;
  - corrigenda.

  There is no Commission implementing decision citing references of harmonised standards drafted in support of Regulation (EU) 2024/2847.
- Commission Implementing Decision C(2026) 7861 final of 10.11.2026, amending standardisation request C(2025)618: https://ec.europa.eu/transparency/documents-register/api/files/C(2026)7861_0/de00000001090398
  Quote (recital 2): "CEN, Cenelec and ETSI have accepted the standardisation request set out in Implementing Decision C(2025)618 and the standardisation work is ongoing."
- Commission CRA implementation page (last updated 27 July 2026): https://digital-strategy.ec.europa.eu/en/factpages/cyber-resilience-act-implementation
  It lists only "First standardisation deliverables" (Q3 2026) and "More standardisation deliverables" (30 October 2027). It gives no OJ citation.

Fix: none.

## N3: EUCC presumption-of-conformity delegated act not adopted

**Verdict: CONFIRMED**

- Commission CRA implementation page (last updated 27 July 2026): https://digital-strategy.ec.europa.eu/en/factpages/cyber-resilience-act-implementation
  It still lists, for Q4 2026: "Delegated Act specifying the presumption of conformity for the European Cybersecurity Certification scheme on Common Critera (EUCC) with the CRA".
- EUR-Lex metadata (SPARQL, queried 2026-12-11): the only delegated acts supplementing 2024/2847 are:
  - Delegated Regulation (EU) 2025/1535 of 29 July 2025 (exclusion of products under Reg. 168/2013);
  - Delegated Regulation (EU) 2026/881 of 11 December 2025 (delaying dissemination of notifications).

  There is no EUCC delegated act.
- A search of Council DELACT cover notes for late 2026 found no CRA/EUCC act transmitted.
- Residual caveat: a Commission adoption not yet sent or indexed cannot be fully excluded. No source found suggests one.

Fix: none.

## Audit item: do the CRA corrigenda touch Articles 14, 32, 64 or 71?

**Verdict: CONFIRMED** (gold unaffected; one corrigendum touches Art. 64 and is consistent with gold)

All seven texts were retrieved from Cellar (https://publications.europa.eu/resource/celex/32024R2847R%28NN%29):

| Corrigendum | OJ date | Languages | Provisions touched |
|---|---|---|---|
| R(02) | 2.7.2025 | all incl. EN | **Art. 64(10)** |
| R(03) | 3.10.2025 | FR, HU | Annex I Part I (2)(c) (FR typo) |
| R(04) | 17.10.2025 | all incl. EN | Art. 67 (renumbering of the Annex I point in Directive 2020/1828: 69 to 72) |
| R(05) | 23.2.2026 | SK only | **Art. 14(6)**, Art. 16(2), 16(6) (Slovak grammar) |
| R(06) | 25.3.2026 | FR only | Annex III point 6 (FR wording) |
| R(07) | 6.8.2026 | DE only | Art. 7(2)(b), 13(15), 17(1), 55(4), Annex VIII Part III 3.2 (German wording) |
| R(08) | 9.10.2026 | SL only | Art. 3(17), **Art. 14(7)(c)**, Art. 21 and 22 titles (Slovenian wording) |

None touches Article 32 or Article 71.

R(02), ELI http://data.europa.eu/eli/reg/2024/2847/corrigendum/2025-07-02/oj, Article 64(10), introductory wording:
- for: "By way of derogation from paragraphs 3 to 9, the administrative fines referred to in those paragraphs shall not apply to the following:"
- read: "By way of derogation from paragraphs 2 to 9, the administrative fines referred to in those paragraphs shall not apply to the following:"

This widens the open-source-steward (and micro/small 24-hour) derogation to include the paragraph 2 fines. It supports gold T38, C6 and F7, which say stewards cannot be fined under the CRA at all. It also matches the Commission wording in T41.

R(05) and R(08) change only the Slovak and Slovenian wording of Art. 14 (CSIRT gender agreement; "makes available" in place of "places on the market"). The English text and gold T01 are unaffected. R(07) is German-only and does not touch Art. 14, 32, 64 or 71.

Fix: none.
