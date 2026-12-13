# Independent audit: right-to-repair gold

- Date: 2026-12-13
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as_of 2026-12-12) -> now sample-2
- Rules applied: method/GOLD_AUDIT.md, GOLD_BRIEF.md, GOLD_PASS2.md, GOLD_BRIEF_V2.md
- Pre-audit backups: scratchpad right-to-repair/audit/ (gold.json, QUESTION.txt, map.json; GOLD.md recovered copy)
- Not opened: 1-links/*.txt, runs/. No web, no paid scripts.

## Items checked (every item, not a sample)

| Bucket | Checked |
|---|---|
| T | 51 |
| N | 1 |
| C | 6 |
| F | 8 |
| R | 5 |
| U | 3 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **85** |

For each T: the cited fact's document exists in 3-pack/evidence (all 63 cited gids resolve to present documents; none points to a dropped duplicate), the quote is in that document, the surrounding text was read, and index.csv metadata (source, title, kind, found_by) matches. Later documents were searched for changes: the Directive 2024/1799 corrigendum (Sept 2026, language-version fix only), Delegated Regulation 2026/1770 (battery removability derogations for wearables, not smartphones), the 3 Nov 2026 Commission repair consultation (possible ESPR delegated act in 2027, not law), the 28 Oct 2026 section 1201 NPRM and 37 CFR 201.40 as of 10 Dec 2026 (consumer-device repair exemption still in force; the one exemption not renewed on the streamlined track is medical-device repair), the White House "Freedom to Fix" fact sheet of 29 June 2026 (a presidential memorandum on vehicles, not a statute), S. 5526 (farm bill, reported, not enacted), NY A06569 (wheelchair bill), Vermont H.81/H.160 (vetoed). None changes a gold point.

## Confirmed errors (2 errors, 4 items)

1. **C1 and reader task 2 (P5 EU spare-parts delivery tiers).** Both said 5-working-day delivery applies "until 31 August 2031", i.e. counted the 5-year tier from the end of placement on the market. Regulation 2023/1670 Annex II (consolidated text 42812002e3f95a795a1f, version from 20 June 2025) sets the parts period "From 20 June 2025 or from one month after the date of placement on the market, whichever is later ... until at least 7 years after the date of end of placement on the market"; point 3, as replaced by Regulation 2025/2006 (4f374256430c560e4f44, 18 Dec 2025), applies 5 working days "during the first 5 years of the period referred to in points 1(a) and (c)". Recital 3 of 2025/2006 made the correction because that period can exceed seven years. For the P5 the period starts about 1 November 2025, so the 5-day tier ends about November 2030, not 31 August 2031. **Fix:** the C1 conclusion and the reader-task answer now state the tiers without a switch date ("first 5 years of the parts period ... remaining years"). The C1 step explains the start of the period and that the 31 August 2031 date is wrong. The 31 August 2033 end date is unchanged and correct.

2. **C6 and R4 (DMCA and repair shops).** C6 said the company "cannot use DMCA section 1201 to stop shops that bypass the pairing", and R4 penalised any conclusion that section 1201 lets it stop shops. The Librarian's exemption (37 CFR 201.40(b)(15)) covers only the act of circumvention. Section 1201 separately bans trafficking in circumvention services (Q0921, from the 2017 Register report bf902f87615523d79b0d). The 28 Oct 2026 NPRM (1793000d0a5570d7784c) records that the Register has declined to say whether repair services that circumvent on a customer's behalf break the anti-trafficking provisions, and that the exemptions do not reach them. An answer that points out the residual trafficking risk to shops is therefore correct, but R4 would have marked it as the error. **Fix:** C6 now says the company cannot treat circumvention for diagnosis, maintenance or repair as unlawful while the exemption runs, and that the exemption does not settle the trafficking question (Q0921 added to the premises). R4 now targets only the claim that circumvention for smartphone repair is itself unlawful, and says explicitly that noting the trafficking gap is not this error (Q0921 added to its facts).

GOLD.md was updated to match (C1, C6, R4, reader task 2, version). QUESTION.txt and map.json are unchanged.

## Topic-specific checks (Oregon pairing ban)

- Oregon SB 1596 section 1(2)(b) (de93e8d5f0925aecfef7) bans parts pairing for equipment first manufactured, and first sold or used in Oregon, after 1 January 2025. That reaches **both** phones, including the P5. It has no biometric exception, only a battery thermal-event carve-out (Q1092). Enforcement covers only violations from 1 July 2027 (A560).
- No gold item implies that only Colorado and Washington restrict pairing, or that the P5 faces no pairing limit:
  - C4 is limited to those two states and says explicitly that it "says nothing about other states".
  - F8, R3 and reader task 1 are scoped to CO/WA.
  - C2 treats pairing as a prohibited technique in the EU for both phones.
- The state table is fair. The gold has 8 rows (NY, MN, CA, OR, CO, WA, TX, CT), and Oregon is one of them. No other state law in the pack covers phones: Maine covers vehicles; Maryland, New York and Colorado's other laws or bills cover wheelchairs or farm equipment; the Vermont bills were vetoed; Kansas covers neither phone. An answer that adds a Kansas row marked "neither" contradicts nothing.
- T statements that name a jurisdiction where the quote says only "the Act" were accepted, as instructed.

## Doubtful (not changed)

- **C3 / table, Oregon start for the P7.** Oregon's definition of "consumer electronic equipment" covers a product only when it "Is sold, used or supplied in this state one year or more after the product was first manufactured and one year or more after the product was first sold or used in this state" (section 1(1)(b)(D)). Read literally, the P7 is covered only from about March 2028, and so is the Oregon pairing ban as applied to it. The gold gives Oregon's effective date (1 Jan 2025) as the start of duties, which is defensible for the table. A grader could still mark down a correct answer that gives model-specific dates. Only single.json has this fact. Needs a human decision on whether to add a note to C3's step.
- **C4 / F8 / reader task 1, fingerprint module.** In the scenario, an unpaired fingerprint module disables the **camera**. The CO and WA biometric exceptions allow "parts pairing for standalone biometric components", but disabling the camera also looks like "reduce the functionality or performance" (CO (7)(a)(II), WA (1)(b)(ii)). The gold treats the fingerprint pairing as allowed outright. That reading is arguable, not certain.
- **QUESTION part (C)** names Colorado and Washington. This is mild leakage: it tells the reader which states have pairing bans. It is also narrower than the law, because Oregon has a ban too. The wording was kept by design (the Oregon ban was not extracted), and the gold is fair to an answer that adds Oregon.
- **Connecticut covers smartphones.** This is inferred. "Electronic set" is a non-exhaustive list (computer system, video camera and others). The video-game-console definition carves out a "hand-held mobile telephone", which implies phones are in view. Kept.
- **N1** still needs the existing hand check (Congress.gov status of the Fair Repair Act as of 12 Dec 2026).

## Extraction missed (in evidence, no A/Q fact)

- 42812002e3f95a795a1f, 2023/1670 Annex II point 1(a): the parts period starts "From 20 June 2025 or from one month after the date of placement on the market, whichever is later".
- de93e8d5f0925aecfef7 / a7bd62a2cf1ffe7a4cad, Oregon section 1(2)(b): the parts-pairing ban for equipment first manufactured and first sold or used after 1 January 2025 (single-only).
- de93e8d5f0925aecfef7, Oregon section 1(1)(b)(D): the one-year lag in the definition of covered equipment (single-only).
- 1793000d0a5570d7784c: the Register declines to say whether repair services that circumvent for customers break the anti-trafficking provisions, and the exemptions do not extend to anti-trafficking.

## Error rate

4 items wrong out of 85 checked = **4.7%** (2 distinct errors).

Validation after fixes: `checkgold.py right-to-repair` returns quote fails [], unknown gids [], dup ids 0, grader ok.
