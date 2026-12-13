# Live check: us-tariffs-legal-status

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold version after this check: sample-3 (pre-check copies backed up in /private/tmp/claude-501/s/140619434523/scratchpad/us-tariffs-legal-status/live/)

## N1: no concluded US-India agreement lowering the wood-products or forced-labor duties
- Verdict: CONFIRMED
- Sources:
  - USTR press releases list (https://ustr.gov/about-us/policy-offices/press-office/press-releases), read 2026-12-13: releases from 20 Nov to 11 Dec 2026 cover Mexico, Brazil, China and the 25 Nov excess-capacity determinations. None announces an agreement with India.
  - Press report, 12 Dec 2026 (https://www.socialnews.xyz/2026/12/12/us-sees-good-chance-of-india-trade-deal-update/): a US official saw a "good chance" of an announcement on "substantial completion" of a deal at the 14-15 Dec summit, while Secretary Rubio said "we are not scheduled to announce a trade deal with India". This is a secondary source, used only to show that talks were still open on 12 Dec.
  - A USTR team was in New Delhi from 30 Nov to 2 Dec 2026 for talks (UNI, 2 Dec 2026, https://www.uniindia.com/business-economy/tariff-india-us/264448).
- Note: an announcement at the 14-15 Dec 2026 summit is possible. If one is made it would be CHANGED-AFTER and would not affect the gold.
- Fix: none.

## N2: no CAPE phase accepts finally liquidated entries of non-plaintiffs
- Verdict: CONFIRMED
- Source: CBP, IEEPA Duty Refunds (https://www.cbp.gov/trade/ieepa-duty-refunds), page "Last Modified: Nov 02, 2026", read 2026-12-13. It lists "Entries for which liquidation is final" among the types CBP is "evaluating for subsequent deployments", "in accordance with appropriate statutory authority or court order". The page shows no December change, and no CSMS or court filing found after 1 Dec 2026 opens CAPE to non-plaintiffs.
- Fix: none.

## CAPE window: 80 days
- Verdict: CONFIRMED
- Sources:
  - CBP IEEPA Duty Refunds page (above, last modified 2 Nov 2026): "ACE accepts CAPE Declarations containing entries liquidated within the preceding 80 days." Error message: "Entry summary liquidated/reliquidated more than 80 days ago".
  - CSMS #68340863, 13 Apr 2026 (https://content.govdelivery.com/accounts/USDHSCBP/bulletins/412cc7f): "Not accepted – entry summary over 80 days past the liquidation date".
- Fix: none.

## U1 / U2: Federal Circuit V.O.S. refund-order appeal and section 122 appeal still undecided on 12 Dec 2026
- Verdict: CONFIRMED. I found no decision. The dockets were not read directly (see note).
- Sources:
  - Liberty Justice Center case page, Burlap and Barrel v. Trump (https://libertyjusticecenter.org/cases/burlap-and-barrel-inc-v-trump/), read 2026-12-13. The latest entry is "CAFC Government's Reply Brief", 12 Nov 2026. No argument or decision is listed.
  - Federal Circuit opinions/orders listing: the latest item in No. 26-1895 (V.O.S. Selections v. Trump) is a nonprecedential order of 28 Jul 2026 (https://www.cafc.uscourts.gov/opinions-orders/26-1895.ORDER.7-28-2026_2729128.pdf). A site search found no merits opinion in either appeal.
  - Secondary reports from Oct to Nov 2026 describe both appeals as briefed with no argument date set.
- Note: I could not query the PACER dockets without logging in. The finding is that no decision was found in the court's public opinions list or in news up to 13 Dec 2026.
- Fix: none.

## C2: can a protest still recover IEEPA duties once the CAPE 80-day window is missed?
- Verdict: the gold overstates this. A protest probably cannot recover them, and at best its effect is uncertain. Treated as a fairness narrowing (see Fairness fixes).
- Sources:
  - CIT, AGS Company Automotive Solutions v. CBP, Consol. Ct. No. 25-00255, opinion of 15 Dec 2025 (https://www.cit.uscourts.gov/sites/cit/files/25-154.pdf): "Because Customs has no authority to make any decision regarding the legality or constitutionality of the Executive Orders at issue, this court has jurisdiction pursuant to 28 U.S.C. § 1581(i) rather than § 1581(a), and liquidation of the entries at issue is not final under § 1514. While the Executive Orders are extant, there is no Customs decision of a type that can be made and protested". The opinion also cites Rimco (Fed. Cir. 2024): "purely ministerial actions by Customs are not protestable".
  - CSMS #68340863, 13 Apr 2026: "Not accepted – entry summary with an Open or Suspended Protest". A protest filed "solely for IEEPA refund purposes" may be withdrawn only if the entry is "within 80 days of the liquidation date".
  - CBP IEEPA Duty Refunds page (last modified 2 Nov 2026): it mentions protest rights only for contesting a CAPE refund amount. It does not say a protest will recover IEEPA duties on entries outside the window.
  - Ward and Smith, 22 Sep 2026 (secondary, https://www.lawfirmalliance.org/news-insights-events/after-learning-resources-liquidation-protests-and-ieepa-tariff-refunds): "current authority does not establish that filing such a protest is either required ... or sufficient"; "CBP's CAPE rules also show that an IEEPA-only protest is not the mechanism CBP is using to issue the refund."
- Fix: C2 now has the narrowed wording. See Fairness fixes.

## Fairness fixes
- **C2 (protest fallback).** Removed "with a protest within 180 days of liquidation (by 28 April 2027) as the fallback". C2 now says that if the 80-day window is missed, the entries fall outside CAPE Phase 1. It is doubtful whether a protest by 28 April 2027 would recover the duties: the CIT treats collection of IEEPA duties as a non-protestable ministerial act (§ 1581(i)), and CAPE does not process protested entries. An answer may mention a protective protest by 28 April 2027, or may instead route the entries to the finally-liquidated path (court order, class action or the company's own CIT action). Neither is marked wrong, but the protest must not be presented as an assured refund route. C2's step was updated to match. The premises are unchanged, and Q2379 still supports the 180-day arithmetic. GOLD.md was updated the same way. map.json holds no C text and was not changed. The reader task already omitted the protest.
- Version bumped from sample-2 to sample-3.
- checkgold: Q-facts 17 {'T': 43, 'N': 2, 'C': 6, 'F': 7, 'R': 4, 'U': 4} | quote fails [] | unknown gids [] | dup ids 0 | grader ok
