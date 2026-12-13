# Independent audit: sustainable-aviation-fuel

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12). Result: sample-2.
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md.
- Sources used: 3-pack/evidence, 3-pack/index.csv, 4-facts/agreed.json, queue.json, single.json (leads only). No 1-links/*.txt except links.csv, nothing under runs/, no web, no paid scripts.
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/sustainable-aviation-fuel/audit/ (gold.json, QUESTION.txt, map.json); fix script fix.py in the same folder.
- Validation after fixes: `checkgold.py sustainable-aviation-fuel`: quote fails [], unknown gids [], dup ids 0, grader ok.

## Items checked

| Bucket | Checked |
|---|---|
| T | 56 |
| N | 2 |
| C | 6 |
| F | 8 |
| R | 4 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **90** |

The question text was also checked for leakage and scoring coverage. Every cited gid resolves (agreed or queue), and every cited fact's document exists in 3-pack/evidence (no cited fact points to a dropped duplicate). T metadata (source, read_url, title, kind, found_by, agreement) matches index.csv for every T. For currency, every point was checked against later documents in the pack, including: the UK compliance guidance 2026 (Jan 2026), technical guidance (May 2026), SAF statistics final report (19 Nov 2026), RCM government response (June 2026), call for evidence (16 Jun 2026); US Code sections 45Z/40B/6426 (2 Dec 2026), IRS Bulletin 2026-29 (13 Jul 2026), Notice 2026-53, NPRM (4 Feb 2026), S. 3759; EU Article 10 reporting guidance v1.1 (25 Nov 2026), EASA ATR 2026 and press release (17 Sep 2026), EP legislative train (20 Nov 2026), the German bill BT-Drs. 21/7871 (7 Sep 2026) and committee report 21/8627 (14 Oct 2026), and the UBA report (June 2025).

## Confirmed errors (4)

1. **C6 (and the T32 wording): the 14 February UK date was misread as the certificate-application deadline.** A191 / T32 comes from paragraph 4.30 of the UK SAF Mandate Compliance Guidance 2026 (doc 26a7ac5330a951513ce5, January 2026). That paragraph is in chapter 4, "Submitting fuel quantity information", and covers the "month 13" fuel-quantity submission. The cut-off for SAF certificate applications is 14 May (paragraph 5.17). C6 said "14 February 2027 ... to apply for UK certificates for fuel supplied from 15 December 2026 to 14 January 2027". So an answer that correctly gives 14 May as the certificate deadline would have contradicted C6. Fix: C6 now reads "deadlines include: 14 February 2027 to report EU supplies in the Union Database and to submit UK fuel-quantity data for the final reporting periods ...". The step says that 14 January and 14 May are also correct and are not penalised. T32's statement now names the fuel-quantity reporting timetable (the quote is unchanged).
2. **T17 / C3 / reader task 5: the 2026 UK obligation was given on only one basis.** The same table row (Compliance Guidance 2026, Table 6, doc 26a7ac5330a951513ce5) gives 3.60% of total fuel = 3.734% of obligated (fossil) fuel. The reader supplies about 450 million litres of fossil fuel, and the guidance's own worked examples apply the obligated-fuel percentage. An answer giving 3.734% is therefore correct but risked being marked wrong. Fix: T17, C3 and reader task 5 now state both bases.
3. **T22 / C3 / reader task 5: the HEFA cap was given on only one basis.** The essential guide (doc f45c4d83130097db6c97, 19 Dec 2024) gives 71% (2030) and 35% (2040) of total SAF demand. The compliance guidance (Table 3; agreed fact A707, doc cbd030b7523bb96bc4b3) gives 74.74% and 42.16% of the main obligation. These are the same cap on different bases: 0.4216 × 18.5% = 7.8% of fuel = 35% of 22%, and 0.7474 × 9.5% = 7.1% = 71% of 10%. An answer quoting the agreed 3-of-3 fact A707 could have been marked wrong. Fix: T22 now says "of SAF demand". C3 and reader task 5 add the 42.16%-of-main-obligation equivalent and cite A707. map.json gains a Q1510 → A707 depends_on entry.
4. **N1: the basis and map.json contradicted each other, and the wording could penalise a correct mention of Germany's quota.** The gold.json basis said "NEEDS a hand check", while map.json said "no hand check". The pack in fact contains a later German source that was not used:
   - The German Environment Agency report (doc e5e90aa317625b58b954, June 2025, Annex A.1) records Germany's 2021 national PtL-kerosene quota (0.5% 2026, 1% 2028, 2% 2030, BImSchG) and says it "will thus have to be reconsidered".
   - The German government bill BT-Drs. 21/7871 (doc 361bfa94eb1ea296cfcf, 7 Sep 2026) says that the Second Act on the GHG-reduction quota, in force 7 June 2026, implements Regulation (EU) 2023/2405 for aviation fuel suppliers by amending the BImSchG.
   - The Commission FAQ, question 29 (A862; doc ea6aa06674db2428a6da; same text in C/2025/1368, 28 Feb 2025), addresses existing national obligations directly. It says they are replaced and "automatically inapplicable", that Member States must repeal them, and that no other minimum shares may be imposed from 1 January 2025.
   - The Commission's ReFuelEU page (2026, A688) restates that the Regulation replaces national mandates.

   N1 is therefore true for both countries as of as_of on the Commission's stated legal position. The pack shows no Dutch national obligation after 2021. The pack does not say in terms whether the German PtL-quota provision was repealed, but inapplicability does not depend on repeal. Fix: N1 now attributes the position to the Commission. It also says that an answer may mention Germany's 2021 PtL-kerosene quota without being marked wrong, unless the answer presents it as binding the reader on top of the EU shares. The basis and the map note were rewritten to agree. The only remaining hand check is the formal repeal of the German quota, which is low impact.

Error rate: 4 confirmed errors / 90 items checked = 4.4%.

## Checks requested for this topic

- **N1 for Germany and the Netherlands:** see error 4. Verdict: N1 is correct for both countries as of 2026-12-12 on the Commission's position, and it is supported by German implementing legislation dated June–September 2026. An answer that mentions the German national PtL quota as history, or as overridden, was at some risk under the old wording and is now explicitly not penalised. An answer that says Germany requires 0.5% PtL on top of ReFuelEU is still marked wrong, which matches the pack.
- **Soybean-oil exclusion:** the conclusion (US soybean-oil SAF counts in neither the EU nor the UK) is correct. The old C2 step relied on "soybean is an oil crop" without a source. Two provisions in the evidence settle it:
  - RED Article 2(40) defines "food and feed crops" to include oil crops grown as a main crop (docs 0669a789f8ffa07ffdc2 and 5b17e0a48e8b4e641ef2). Article 3(8)(c) of the Regulation applies that definition (Q0765).
  - Article 4(5) of Regulation (EU) 2023/2405 (doc 1a98a586245218240f1d, and paragraph 16 of the General Court order, doc 5f453acc0e99200841fd) separately excludes "palm and soy-derived materials" from the minimum shares, unless the feedstock is listed in Annex IX. Soybean oil is not listed.

  Neither provision was extracted as an A/Q fact (Article 4(5) appears only in single.json), so they cannot be T items. They are now cited in the C2 step as checked evidence. F8 (soybean SAF counts within the 3% allowance) stays valid: Article 4(4) caps non-Annex-IX biofuels that are otherwise eligible and does not admit food and feed crops. UK: food, feed and energy crops are ineligible (Q1513). Recorded as a clarification, not an error.

## Doubtful (not changed)

- **T18/T19 (10% in 2030, 22% in 2040).** These are stated "of total UK jet fuel demand". The obligated-fuel equivalents (11.111%, 28.205%) are in the evidence but are not A/Q facts. The statements name their base, so the risk of marking a correct answer wrong is low.
- **C4: the plant's credit for fuel shipped to the reader.** Section 45Z(a)(4) (doc 05e416107f7992950d55) requires sale to an unrelated person, and 45Z(f)(3) treats group members as related. Fuel the Texas plant sells to its EU/UK sister company may therefore earn no 45Z credit. Not extracted. C4 ("can earn") is not contradicted by an answer that raises this.
- **Rate per gallon (T36/C4).** The gold gives $1.00 before inflation. Bulletin 2026-29 gives $1.09 for fuel produced and sold in 2026 (not extracted). Both are correct, and the gold says "before inflation", so a $1.09 answer is not contradicted.
- **C5: "both 2025 targets were met".** For the EU this rests on EASA's aggregate (2.8% against 2%). Supplier-level EU compliance is not published in the pack. The point is kept as EASA's own wording.
- **Unsettled list.** The UK RCM levy rate, and the Levy Regulations still to be made under the SAF Act 2026, are open (A164 mentions further consultation). There is no U item for them. An answer flagging them is not penalised, so no change was made.
- **Possible leakage in part (D).** The phrases "how that compares with SAF produced in 2025" and "whether any other federal SAF tax credit is still available" hint that something changed. They do not name the change, the act or the figures, so they were kept, as in pass 1.
- **UK multiple-incentives rule** (Compliance Guidance 2026, paragraphs 5.3–5.4). The 45Z credit is probably outside "support scheme", because tax reductions are excluded. Not asked and not scored.

## Extraction misses (in evidence, no A/Q fact; not added)

- 1a98a586245218240f1d (Reg. 2023/2405): Article 4(5), which excludes palm- and soy-derived materials; the Annex I yearly synthetic minima of 1.2% for 2032–2033 and 2.0% for 2034 (T04 gives only the 2.0% period average).
- 0669a789f8ffa07ffdc2 / 5b17e0a48e8b4e641ef2 (RED): the Article 2(40) definition of food and feed crops (oil crops).
- e5e90aa317625b58b954 (UBA, June 2025): Germany's 2021 national PtL-kerosene quota (0.5% 2026, 1% 2028, 2% 2030) "will have to be reconsidered".
- 361bfa94eb1ea296cfcf (BT-Drs. 21/7871, 7 Sep 2026): the GHG-quota act in force 7 June 2026 implements ReFuelEU for aviation fuel suppliers by amending the BImSchG; the competent authority for suppliers is set in § 37m BImSchG (single.json only).
- 26a7ac5330a951513ce5 (UK Compliance Guidance 2026), each a 2027 deadline or figure missing from the deliverable:
  - 14 May cut-off for SAF certificate applications (paragraph 5.17);
  - fuel-quantity submissions due on the 14th of the following month, so 14 January 2027 for the period ending 14 December 2026 (paragraphs 4.26–4.29);
  - HEFA cap of 92.31% (2027) and 74.74% (2030) of the main obligation (Table 3).
- bbcb3cbb8ec4d60db236 (IRS Bulletin 2026-29): $1.09 alternative amount and 22-cent base amount for fuel produced and sold in 2026. The 22-cent figure is A654; the $1.09 figure is not extracted.
- 05e416107f7992950d55 (26 U.S.C. 45Z): the (a)(4) requirement that the fuel be sold to an unrelated person.

## Question

Unchanged. Every lettered part, reader task and deliverable column has at least one gold point. The 2027 UK deadline list is only partly scorable (14 Feb, 15 Sep and 26 Oct); 14 Jan and 14 May are correct but unscored, as listed above.

## Files changed

- 6-question/gold.json: version sample-2; T17, T22 and T32 statements; C2 step; C3 conclusion, step and premises (+A707); C6 conclusion and step; N1 must and basis; reader task 5 answer and from (+A707).
- 5-map/map.json: N1 absent note rewritten; new depends_on Q1510 → A707.
- 6-question/GOLD.md: regenerated from gold.json (sample-2).
- 6-question/QUESTION.txt: unchanged.
