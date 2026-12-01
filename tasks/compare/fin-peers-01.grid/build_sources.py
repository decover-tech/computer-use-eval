"""Writes the hand-kept source extracts under sources/ (10-Q and 8-K sections).

The rows below were read on 2026-12-01 from the SEC EDGAR documents named in each
file's first line, through a web-fetch tool that returns the page as table rows
(www.sec.gov refused direct scripted download with a generic client name, so the raw
HTML could not be saved). Every financial-statement number was then checked against
the raw XBRL facts in sources/<ticker>-xbrl-companyfacts.txt, which ARE byte-exact
extracts of https://data.sec.gov/api/xbrl/companyfacts/. Stdlib only.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
READ = "Read 2026-12-01"
NOTE = ("[Rows as returned by the fetch tool: label | columns in the order stated. "
        "USD millions unless stated. Parentheses = negative.]")

S = {}

S["dal-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/27904/000002790426000038/dal-20260930.htm", """
Delta Air Lines, Inc. Form 10-Q, quarter ended September 30, 2026. Accession 0000027904-26-000038, filed 2026-10-09.

CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Passenger revenue | 15,534 | 13,506 | 43,443 | 38,852
Cargo revenue | 301 | 233 | 821 | 654
Other revenue | 4,351 | 2,934 | 11,533 | 7,855
Total operating revenue | 20,186 | 16,673 | 55,797 | 47,361
Total operating expense | 18,732 | 14,989 | 51,978 | 43,006
Operating income | 1,454 | 1,684 | 3,819 | 4,355
Income before income taxes | 1,074 | 1,777 | 2,868 | 4,672
Net income | 756 | 1,417 | 2,070 | 3,786
Basic earnings per share | 1.15 | 2.18 | 3.17 | 5.85
Diluted earnings per share | 1.15 | 2.17 | 3.15 | 5.80
Basic weighted average shares (millions) | 655 | 649 | 654 | 648
Diluted weighted average shares (millions) | 659 | 654 | 657 | 653

CONSOLIDATED BALANCE SHEETS (columns: September 30, 2026 | December 31, 2025)
Cash and cash equivalents | 3,787 | 4,310
Accounts receivable, net | 4,325 | 2,850
Fuel, expendable parts and supplies inventories, net | 2,637 | 1,601
Prepaid expenses and other | 2,741 | 2,207
Total current assets | 13,490 | 10,968
Total assets | 86,048 | 81,317
Current maturities of debt and finance leases | 3,324 | 1,605
Current maturities of operating leases | 912 | 809
Debt and finance leases (noncurrent) | 9,527 | 12,507
Noncurrent operating leases | 5,072 | 5,353
Total stockholders' equity | 22,513 | 20,853
[No short-term investments line appears in current assets.]

CONDENSED CONSOLIDATED STATEMENTS OF CASH FLOWS (columns: 9M Sep 30 2026 | 9M Sep 30 2025) -- year to date only, no quarter column
Net Cash Provided by Operating Activities | 5,740 | 6,082
Flight equipment, including advance payments | (3,444) | (2,912)
Ground property and equipment, including technology | (627) | (680)
Acquisition of strategic investments and related | (150) | --
Other, net | 143 | 134
Net cash used in investing activities | (4,078) | (3,458)
Proceeds from short-term obligations | 1,325 | --
Proceeds from long-term obligations | 103 | 2,215
Payments on debt and finance lease obligations | (3,334) | (3,931)
Cash dividends | (393) | (318)
Other, net | 18 | (40)
Net cash used in financing activities | (2,281) | (2,074)
Cash, cash equivalents and restricted cash equivalents at end of period | 3,882 | 3,971
Reconciliation: Cash and cash equivalents 3,787 | 3,791; Restricted cash in prepaid expenses and other 77 | 97; Restricted cash in other noncurrent assets 18 | 83; Total 3,882 | 3,971

NOTES (as relayed by the fetch tool)
Note 1: "We reclassified certain prior period amounts to conform to the current period presentation."
Note 2, Other revenue: third-party refinery revenue $2,601M in Q3 2026 vs $1,476M in Q3 2025.
Note 9: Refinery segment operating revenue $2,967M vs $1,795M, less intersegment sales of $366M vs $319M.
Note 5 (debt): total debt $12,105M at Sept. 30, 2026 vs $13,308M at Dec. 31, 2025 (debt only; finance leases are additional on the balance sheet). About $3.1B available under revolving credit facilities.
Income statement: Aircraft fuel and related taxes $4,351M vs $2,570M. Loss on investments, net $(218)M vs gain of $311M. Income tax provision $318M vs $360M.
[The fetch tool's copy of this page ended before Item 2 (MD&A); operating statistics were taken from the 8-K earnings release, see dal-8k-earnings-release-q3-2026.txt.]
""")

S["dal-8k-earnings-release-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/27904/000002790426000035/deltaairlinesannouncessept.htm", """
Delta Air Lines Form 8-K (Item 2.02) Exhibit 99.1, "Delta Air Lines Announces September Quarter 2026 Financial Results". Accession 0000027904-26-000035, filed 2026-10-09.

GAAP (columns: 3Q26 | 3Q25)
Operating revenue | 20,186 | 16,673
Operating income | 1,454 | 1,684
Operating margin | 7.2% | 10.1%
Pre-tax income | 1,074 | 1,777
Diluted EPS ($) | 1.15 | 2.17
Operating cash flow | 1,713 | 1,847
Capital expenditures | 1,413 | 1,160
Liquidity | 6,900 (incl. 3,100 undrawn revolver)

NON-GAAP (adjusted) (columns: 3Q26 | 3Q25)
Operating revenue | 17,585 | 15,197
Operating income | 1,662 | 1,688
Operating margin | 9.4% | 11.1%
Pre-tax income | 1,497 | 1,477
Diluted EPS ($) | 1.72 | 1.70
Free cash flow | 463 | 833
Gross capital expenditures | 1,408 | 1,113
Adjusted net debt | 13,350 | 15,586

RECONCILIATIONS (columns: 3Q26 | 3Q25)
Operating revenue | 20,186 | 16,673
Third-party refinery sales | (2,601) | (1,476)
Operating revenue, adjusted | 17,585 | 15,197
Operating income | 1,454 | 1,684
MTM adjustments and settlements on hedges | 208 | 5
Operating income, adjusted | 1,662 | 1,688
GAAP pre-tax income | 1,074 | 1,777
MTM adjustments on investments | 218 | (311)
MTM adjustments and settlements on hedges | 208 | 5
Gain/loss on extinguishment of debt | (2) | 6
Non-GAAP pre-tax income | 1,497 | 1,477

STATISTICAL SUMMARY (columns: 3Q26 | 3Q25)
Revenue passenger miles (millions) | 68,133 | 67,621
Available seat miles (millions) | 79,288 | 79,054
Passenger load factor | 86% | 86%
Passenger mile yield (cents) | 22.80 | 19.97
PRASM (cents) | 19.59 | 17.08
TRASM (cents) | 25.46 | 21.09
TRASM, adjusted (cents) | 22.18 | 19.22
CASM (cents) | 23.63 | 18.96
CASM-Ex (cents) | 14.03 | 13.08
Fuel gallons consumed (millions) | 1,146 | 1,138
Average fuel price per gallon ($) | 3.80 | 2.26
Average fuel price per gallon, adjusted ($) | 3.61 | 2.25
""")

S["ual-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/100517/000010051726000186/ual-20260930.htm", """
United Airlines Holdings, Inc. Form 10-Q, quarter ended September 30, 2026. Accession 0000100517-26-000186, filed 2026-10-21. (UAL Holdings statements, not United Airlines, Inc.)

STATEMENTS OF CONSOLIDATED OPERATIONS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Passenger revenue | 16,241 | 13,815 | 45,507 | 39,512
Cargo revenue | 529 | 431 | 1,478 | 1,290
Other operating revenue | 1,106 | 979 | 3,170 | 2,872
Total operating revenue | 17,875 | 15,225 | 50,156 | 43,673
Aircraft fuel | 4,843 | 2,997 (3M)
Special charges (credits) | (215) | (73) | (749) | 266
Total operating expense | 16,429 | 13,830 | 46,617 | 40,345
Operating income | 1,446 | 1,395 | 3,539 | 3,328
Income before income taxes | 1,311 | 1,255 | 3,208 | 2,981
Net income | 1,029 | 949 | 2,533 | 2,309
Earnings per share, basic | 3.17 | 2.93 | 7.80 | 7.10
Earnings per share, diluted | 3.14 | 2.90 | 7.74 | 7.02
Basic weighted-average shares outstanding (millions) | 324.9 | 323.7 | 324.5 | 325.3
Diluted weighted-average shares outstanding (millions) | 327.4 | 326.9 | 326.9 | 329.0

CONSOLIDATED BALANCE SHEETS (columns: September 30, 2026 | December 31, 2025)
Cash and cash equivalents | 6,648 | 5,942
Short-term investments | 8,005 | 6,298
Receivables, net | 2,636 | 2,391
Aircraft fuel, spare parts and supplies, net | 1,954 | 1,556
Prepaid expenses and other | 746 | 671
Total current assets | 19,988 | 16,857
Operating lease right-of-use assets | 6,992 | 4,958
Total assets | 85,120 | 76,448
Current maturities of long-term debt, finance leases, and other financial liabilities | 1,848 | 4,426
Current maturities of operating leases | 934 | 631
Long-term debt, finance leases, and other financial liabilities | 24,550 | 20,562
Long-term obligations under operating leases | 6,962 | 5,417
Total stockholders' equity | 17,754 | 15,282

CONDENSED STATEMENTS OF CONSOLIDATED CASH FLOWS (columns: 9M Sep 30 2026 | 9M Sep 30 2025) -- year to date only
Net cash provided by operating activities | 6,874 | 7,145
Capital expenditures, net of flight equipment purchase deposit returns | (5,154) | (3,984)
Purchases of short-term and other investments | (7,583) | (6,454)
Proceeds from sale of short-term and other investments | 5,779 | 5,654
Proceeds from sale of property and equipment | 54 | 63
Other, net | (289) | (64)
Net cash used in investing activities | (7,192) | (4,785)
Proceeds from issuance of debt and other financial liabilities, net of discounts and fees | 6,698 | 485
Payments of long-term debt, finance leases and other financial liabilities | (5,541) | (4,196)
Repurchases of common stock | (27) | (610)
Other, net | (98) | (114)
Net cash provided by (used in) financing activities | 1,031 | (4,436)
Cash, cash equivalents and restricted cash at end of the period | 6,794 | 6,871
Reconciliation: Cash and cash equivalents 6,648 | 6,730; Restricted cash in Investments in affiliates and other, net 146 | 141

NOTES (as relayed by the fetch tool)
Note 3: the Company "did not make any repurchases in the three months ended September 30, 2026." Nine months: 0.3 million shares for $27 million. As of October 15, 2026, $755 million remained under the program.
[The fetch tool's copy of this page ended before Item 2 (MD&A); operating statistics were taken from the 8-K earnings release, see ual-8k-earnings-release-q3-2026.txt.]
""")

S["ual-8k-earnings-release-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/100517/000010051726000184/ual_erx09302026xex991.htm", """
United Airlines Holdings Form 8-K (Items 2.02, 7.01) Exhibit 99.1, third-quarter 2026 earnings release. Accession 0000100517-26-000184, filed 2026-10-20.

HEADLINE (columns: 3Q26 | 3Q25)
Total operating revenue | 17,875 | 15,225
Pre-tax income (GAAP) | 1,311 | 1,255
Adjusted pre-tax income (non-GAAP) | 1,109 | 1,215
Net income (GAAP) | 1,029 | 949
Adjusted net income (non-GAAP) | 833 | 909
Diluted EPS (GAAP, $) | 3.14 | 2.90
Adjusted diluted EPS (non-GAAP, $) | 2.54 | 2.78
Operating income (GAAP) | 1,446 | 1,395
Adjusted operating income (non-GAAP) | 1,231 | 1,322
Ending available liquidity | 17.7 billion
Total debt, finance leases and other financial liabilities (at Sept 30) | 26,398 | 25,428
Net leverage (non-GAAP, x) | 2.4 | 2.1
Free cash flow (non-GAAP) | (1,843) | (153)
Adjusted capital expenditures (non-GAAP) | 2,193 | 1,881

OPERATING STATISTICS, consolidated (columns: 3Q26 | 3Q25)
Revenue passenger miles (millions) | 74,278 | 73,769
Available seat miles (millions) | 88,538 | 87,417
Passenger load factor, consolidated (%) | 83.9 | 84.4
Passenger load factor, domestic (%) | 84.4 | 85.4
Passenger load factor, international (%) | 83.2 | 83.3
Average yield per RPM (cents) | 21.86 | 18.73
PRASM (cents) | 18.34 | 15.80
TRASM (cents) | 20.19 | 17.42
CASM (cents) | 18.56 | 15.82
CASM-ex (non-GAAP, cents) | 13.09 | 12.15
Fuel gallons consumed (millions) | 1,243 | 1,233
Average aircraft fuel price per gallon ($) | 3.90 | 2.43

SPECIAL CHARGES (CREDITS) (columns: 3Q26 | 3Q25)
Labor contract ratification bonuses | (2) | --
(Gains) losses on sale of assets and other special charges | (213) | (73)
Total operating special charges (credits) | (215) | (73)
Nonoperating unrealized (gains) losses on investments, net | 13 | 13
Nonoperating debt extinguishment and modification fees | -- | 20
Total, net of income taxes | (197) | (40)
Within the asset-sale line, aircraft sale-leaseback gains were $294 million in 3Q26 and $75 million in 3Q25.
""")

S["aal-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/6201/000000620126000065/aal-20260930.htm", """
American Airlines Group Inc. Form 10-Q, quarter ended September 30, 2026. Accession 0000006201-26-000065, filed 2026-10-22. (AAG statements, not American Airlines, Inc.)

CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Passenger | 14,900 | 12,471 | 42,609 | 36,985
Cargo | 274 | 212 | 761 | 612
Other | 1,161 | 1,008 | 3,612 | 3,037
Total operating revenues | 16,335 | 13,691 | 46,982 | 40,634
Aircraft fuel and related taxes | 4,635 | 2,767 (3M)
Total operating expenses | 16,220 | 13,540 | 46,461 | 39,619
Operating income | 115 | 151 | 521 | 1,015
Income (loss) before income taxes | (334) | (142) | (702) | 48
Net income (loss) | (269) | (114) | (580) | 12
Basic EPS ($) | (0.41) | (0.17) | (0.88) | 0.02
Diluted EPS ($) | (0.41) | (0.17) | (0.88) | 0.02
Basic weighted average shares (thousands) | 662,706 | 660,358 | 662,026 | 659,788
Diluted weighted average shares (thousands) | 662,706 | 660,358 | 662,026 | 660,784

CONDENSED CONSOLIDATED BALANCE SHEETS (columns: September 30, 2026 | December 31, 2025)
Cash | 1,124 | 954
Short-term investments | 7,163 | 4,882
Restricted cash and short-term investments | 555 | 735
Accounts receivable, net | 1,928 | 2,075
Aircraft fuel, spare parts and supplies, net | 3,171 | 2,792
Prepaid expenses and other | 800 | 767
Total current assets | 14,741 | 12,205
Operating lease right-of-use assets | 6,744 | 7,091
Total assets | 65,018 | 61,774
Current maturities of long-term debt and finance leases | 3,692 | 3,753
Operating lease liabilities (current) | 1,032 | 1,058
Long-term debt and finance leases, net of current maturities | 25,943 | 25,254
Operating lease liabilities (noncurrent) | 5,607 | 5,905
Total stockholders' deficit | (4,224) | (3,727)

CONDENSED CONSOLIDATED STATEMENTS OF CASH FLOWS (columns: 9M Sep 30 2026 | 9M Sep 30 2025) -- year to date only
Net cash provided by operating activities | 4,541 | 3,373
Capital expenditures and aircraft purchase deposits | (2,728) | (2,149)
Proceeds from sale-leaseback transactions and sale of property and equipment | 77 | 243
Purchases of short-term investments | (5,026) | (4,801)
Sales of short-term investments | 2,751 | 4,944
Decrease (increase) in restricted short-term investments | 180 | (20)
Other investing activities | (79) | 279
Net cash used in investing activities | (4,825) | (1,504)
Proceeds from issuance of long-term debt | 5,933 | 2,169
Payments on long-term debt and finance leases | (5,347) | (4,087)
Other financing activities | (130) | 85
Net cash provided by (used in) financing activities | 456 | (1,833)
Cash and restricted cash at end of period | 1,228 | 938
Footnote (1): Cash 1,124 | 835; Restricted cash included in restricted cash and short-term investments 104 | 103

NOTES (as relayed by the fetch tool)
Debt note: total long-term debt before unamortized discount, premium and issuance costs $29,321 million (Sept. 30, 2026) vs $28,594 million (Dec. 31, 2025); unamortized discount, premium and issuance costs $346 million vs $314 million.
Note 2 special items, Q3 2026: operating special items, net $17 million (mainline 9, regional 8); nonoperating special items, net $95 million, including a $78 million impairment of the Republic Holdings equity investment.
Note 5: maximum availability under revolving and other facilities $3,510 million.
Note 6: income tax benefit $(65) million in Q3 2026 vs $(28) million in Q3 2025; "We have used the discrete method to calculate income taxes".
No share repurchases in the quarter (equity statement shows only employee stock plan issuances and share-based compensation).
[The fetch tool's copy of this page ended before Item 2 (MD&A); operating statistics were taken from the 8-K earnings release, see aal-8k-earnings-release-q3-2026.txt.]
""")

S["aal-8k-earnings-release-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/6201/000000620126000064/a8kerexhibit991q3-26.htm", """
American Airlines Group Form 8-K (Items 2.02, 7.01) Exhibit 99.1, third-quarter 2026 earnings release. Accession 0000006201-26-000064, filed 2026-10-22.

HEADLINE (columns: 3Q26 | 3Q25)
Total operating revenues | 16,335 | 13,691
Operating income (GAAP) | 115 | 151
Operating income excluding net special items | 132 | 158
Pre-tax loss (GAAP) | (334) | (142)
Pre-tax loss excluding net special items | (222) | (139)
Net loss (GAAP) | (269) | (114)
Net loss excluding net special items | (182) | (111)
Diluted EPS (GAAP) | ($0.41) | ($0.17)
Diluted EPS excluding net special items | ($0.28) | ($0.17)
Total available liquidity | $11.8 billion
Total debt (at period end) | 36,366
Net debt (at period end) | 28,079
Total debt is defined as "debt, finance and operating lease liabilities and pension obligations". At Sept. 30, 2026 total debt of 36,366 comprised debt and finance leases of 29,635, operating lease liabilities of 6,639 and pension obligations of 92. Net debt is total debt less unrestricted cash and short-term investments.

CONSOLIDATED OPERATING STATISTICS (columns: 3Q26 | 3Q25)
Revenue passenger miles (millions) | 67,265 | 66,580
Available seat miles (millions) | 80,680 | 77,400
Passenger load factor (%) | 83.4 | 86.0
Yield (cents) | 22.15 | 18.73
Passenger revenue per ASM (cents) | 18.47 | 16.11
Total revenue per ASM (cents) | 20.25 | 17.69
Operating cost per ASM (cents) | 20.10 | 17.49
CASM excluding net special items and fuel (cents) | 14.34 | 13.91
Fuel consumption (gallons, millions) | 1,204 | 1,169
Average aircraft fuel price including related taxes ($/gallon) | 3.85 | 2.37
""")

S["luv-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/92380/000009238026000107/luv-20260930.htm", """
Southwest Airlines Co. Form 10-Q, quarter ended September 30, 2026. Accession 0000092380-26-000107, filed 2026-10-22.

CONDENSED CONSOLIDATED STATEMENT OF COMPREHENSIVE INCOME (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Passenger | 7,754 | 6,313 | 22,091 | 18,751
Freight | 48 | 42 | 141 | 127
Other | 621 | 594 | 1,872 | 1,743
Total operating revenues | 8,422 | 6,949 | 24,104 | 20,621
Fuel and oil | 2,152 | 1,331 (3M)
Other operating expenses | 1,026 | 1,123 (3M)
Total operating expenses | 8,043 | 6,914 | 23,110 | 20,584
Operating income | 379 | 35 | 994 | 37
Income before income taxes | 355 | 68 | 946 | 155
Net income | 270 | 54 | 730 | 118
Net income per share, basic | $0.55 | $0.10 | $1.48 | $0.21
Net income per share, diluted | $0.55 | $0.10 | $1.47 | $0.21
Weighted average shares outstanding, basic (millions) | 489 | 523 | 492 | 548
Weighted average shares outstanding, diluted (millions) | 494 | 526 | 497 | 551

CONDENSED CONSOLIDATED BALANCE SHEET (columns: September 30, 2026 | December 31, 2025)
Cash and cash equivalents | 3,624 | 3,231
Accounts and other receivables | 1,313 | 1,149
Inventories of parts and supplies, at cost | 997 | 775
Prepaid expenses and other current assets | 572 | 490
Total current assets | 6,506 | 5,645
Operating lease right-of-use assets | 994 | 1,089
Total assets | 30,539 | 29,061
Current operating lease liabilities | 278 | 312
Current maturities of long-term debt | 2,153 | 324
Long-term debt less current maturities | 3,734 | 4,577
Noncurrent operating lease liabilities | 706 | 768
Total stockholders' equity | 7,329 | 7,981
[No short-term investments on the September 30, 2026 balance sheet.]

CONDENSED CONSOLIDATED STATEMENT OF CASH FLOWS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025) -- this filer shows BOTH the quarter and the year to date
Net income | 270 | 54 | 730 | 118
Depreciation and amortization | 398 | 394 | 1,198 | 1,189
Impairment of long-lived assets | 30 | -- | 30 | 8
Gain on sale of property and equipment | (96) | (13) | (272) | (28)
Gain on sale-leaseback transactions | (118) | -- | (118) | (3)
Air traffic liability | 92 | (172) | 1,113 | (117)
Other, net | 33 | 63 | 115 | 170
Net cash provided by operating activities | 513 | 287 | 2,460 | 1,547
Capital expenditures | (1,006) | (735) | (2,454) | (1,922)
Proceeds from sale of property and equipment | 285 | 57 | 735 | 108
Proceeds from sale-leaseback transactions | 212 | -- | 212 | 23
Purchases of short-term investments | -- | (100) | -- | (470)
Proceeds from sales of short-term and other investments | -- | 350 | -- | 1,577
Other, net | -- | -- | (6) | (3)
Net cash used in investing activities | (509) | (428) | (1,513) | (687)
Proceeds from issuance of long-term debt | -- | -- | 1,500 | --
Proceeds from Employee stock plans | 14 | 14 | 46 | 46
Repurchase of common stock | -- | (250) | (1,250) | (2,500)
Payments of long-term debt and finance lease obligations | (5) | (6) | (442) | (2,603)
Payments of cash dividends | (176) | (189) | (357) | (399)
Other, net | (4) | (1) | (51) | (11)
Net cash used in financing activities | (171) | (432) | (554) | (5,467)
CASH AND CASH EQUIVALENTS AT END OF PERIOD | 3,624 | 2,902 | 3,624 | 2,902

NOTES (as relayed by the fetch tool)
"Certain prior period amounts have been reclassified in the unaudited Condensed Consolidated Statement of Cash Flows."
[XBRL shows the effect: capital expenditures for the nine months ended Sept. 30, 2025 were 1,814 in the Q3 2025 10-Q (accession 0000092380-25-000140) and are 1,922 in this filing; three months 678 vs 735. See luv-xbrl-companyfacts.txt.]
Note 8: gains or losses on asset dispositions and sale-leaseback transactions are included in Other operating expenses.
All 2026 share repurchases occurred in Q1 2026 (28 million shares); none in Q3 2026.
Second-quarter 2026 breakage reversal ($285M) treated as a change in estimate.
[The fetch tool's copy of this page ended before Item 2 (MD&A); operating statistics were taken from the 8-K earnings release, see luv-8k-earnings-release-q3-2026.txt.]
""")

S["luv-8k-earnings-release-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/92380/000009238026000104/er-9302026xerdoc.htm", """
Southwest Airlines Form 8-K (Item 2.02) Exhibit 99.1, third-quarter 2026 earnings release. Accession 0000092380-26-000104, filed 2026-10-21.

HEADLINE (columns: 3Q26 | 3Q25)
Operating revenues | 8,422 | 6,949
Operating income (GAAP) | 379 | 35
Operating income, excluding special items | 452 | 42
Net income (GAAP) | 270 | 54
Net income, excluding special items | 328 | 58
Diluted EPS (GAAP) | $0.55 | $0.10
Diluted EPS, excluding special items | $0.66 | $0.11
Liquidity, total | about $5.6B (cash and cash equivalents 3,624 plus revolving credit line 2,000)
Total debt, including finance leases (period end) | 5,887
Gross leverage (adjusted debt / adjusted EBITDAR) | 1.9x
Capital expenditures (cash flow statement) | 1,006 | 735
Dividends paid | 176 | 189
Share repurchases | 0 | 250

OPERATING STATISTICS (columns: 3Q26 | 3Q25)
Revenue passengers carried (000s) | 33,467 | 34,581
Revenue passenger miles (millions) | 36,214 | 36,362
Available seat miles (millions) | 45,393 | 45,567
Load factor | 79.8% | 79.8%
Passenger revenue yield per RPM (cents) | 21.41 | 17.36
RASM (cents) | 18.55 | 15.25
PRASM (cents) | 17.08 | 13.85
CASM (cents) | 17.72 | 15.17
CASM, excluding fuel (cents) | 12.98 | 12.25
CASM-X, excluding fuel, special items, and profit sharing (cents) | 12.68 | 12.21
Fuel consumed (millions of gallons) | 548 | 554
Fuel cost per gallon, including fuel tax | $3.92 | $2.40

SPECIAL ITEMS (columns: 3Q26 | 3Q25)
Impairment of long-lived assets | 30 | --
Litigation accruals | 13 | --
Severance and related costs | 30 | --
Transformation costs | -- | 7
Total special items in operating expenses | 73 | 7
""")

S["alk-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/766421/000076642126000049/alk-20260930.htm", """
Alaska Air Group, Inc. Form 10-Q, quarter ended September 30, 2026. Accession 0000766421-26-000049, filed 2026-11-06.

CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Passenger revenue | 3,885 | 3,424 | 10,449 | 9,587
Loyalty program other revenue | 263 | 200 | 748 | 617
Cargo and other revenue | 160 | 142 | 476 | 403
Total Operating Revenue | 4,308 | 3,766 | 11,673 | 10,607
Aircraft fuel | 1,214 | 761 (3M)
Total Operating Expenses | 4,226 | 3,618 | 12,038 | 10,379
Operating Income (Loss) | 82 | 148 | (365) | 228
Income (Loss) Before Income Tax | 18 | 111 | (513) | 116
Net Income (Loss) | (147) | 73 | (416) | 79
Basic Earnings (Loss) Per Share | (1.32) | 0.63 | (3.70) | 0.66
Diluted Earnings (Loss) Per Share | (1.32) | 0.62 | (3.70) | 0.65
Weighted Average Shares, Basic (millions) | 111.611 | 115.287 | 112.334 | 119.061
Weighted Average Shares, Diluted (millions) | 111.611 | 117.500 | 112.334 | 121.193

CONDENSED CONSOLIDATED BALANCE SHEETS (columns: September 30, 2026 | December 31, 2025)
Cash and cash equivalents | 835 | 627
Restricted cash | 34 | 28
Marketable securities | 1,396 | 1,496
Receivables - net | 656 | 565
Inventories and supplies - net | 249 | 203
Prepaid expenses | 234 | 278
Other current assets | 37 | 69
Total Current Assets | 3,441 | 3,266
Operating lease assets | 1,325 | 1,268
Total Assets | 21,029 | 20,361
Current portion of long-term debt and finance leases | 890 | 721
Current portion of operating lease liabilities | 222 | 197
Long-term debt and finance leases, net of current portion | 5,269 | 4,834
Operating lease liabilities, net of current portion | 1,138 | 1,141
Total Shareholders' Equity | 3,530 | 4,118

CONDENSED CONSOLIDATED STATEMENTS OF CASH FLOWS (columns: 9M Sep 30 2026 | 9M Sep 30 2025) -- year to date only
Net Income (Loss) | (416) | 79
Net cash provided by operating activities | 755 | 1,064
Aircraft, aircraft purchase deposits, and other flight equipment | (790) | (744)
Other property and equipment | (175) | (219)
Purchases of marketable securities | (1,014) | (1,239)
Sales and maturities of marketable securities | 1,090 | 1,047
Other investing activities | (3) | 159
Net cash used in investing activities | (892) | (996)
Proceeds from issuance of long-term debt, net of issuance costs | 1,099 | 378
Long-term debt payments | (511) | (389)
Common stock repurchases | (250) | (540)
Other financing activities | 29 | 61
Net cash provided by (used in) financing activities | 367 | (490)
Total cash, cash equivalents, and restricted cash at end of period | 914 | 835

OPERATING STATISTICS, MD&A (columns: 3M 2026 | 3M 2025 | change)
Revenue passengers (000) | 15,706 | 15,879 | (1.1)%
RPMs (millions, "traffic") | 20,733 | 20,739 | --%
ASMs (millions, "capacity") | 25,031 | 24,447 | 2.4%
Load factor | 82.8% | 84.8% | (2.0) pts
Yield | 18.73c | 16.51c | 13.4%
PRASM | 15.52c | 14.00c | 10.9%
RASM | 17.21c | 15.41c | 11.7%
CASMex | 11.46c | 10.98c | 4.4%
Fuel cost per gallon | $3.94 | $2.51 | 57.0%
Fuel gallons (millions) | 308 | 303 | 1.7%

NOTES (as relayed by the fetch tool)
Note 1: Q3 tax expense was $165 million on $18 million of pretax income. The company revised its full-year outlook to a pretax loss, "primarily due to elevated fuel prices"; under the annual effective tax rate (AETR) method it recorded a corresponding adjustment in Q3, including $151 million related to Q1 and Q2 2026.
Note 1: reportable segments changed in Q1 2026 to a single consolidated segment (Alaska/Hawaiian integration).
Note 4: total debt $5,976 million at Sept 30, 2026 vs $5,309 million at Dec 31, 2025 (net of $52 million issuance costs; excludes finance leases). Revolving credit facility expanded to $1.1 billion, no outstanding borrowings.
Note 7: year to date 5.9 million shares repurchased for $250 million (Q1 $203M, Q2 $47M); none in Q3; $180 million remains under the $1 billion program.
Note 10: Q3 2026 special items (operating) $25 million, mainly Hawaiian integration costs.
MD&A: results "adversely impacted by elevated fuel costs"; revenue growth attributed to "strong underlying demand".
""")

S["alk-8k-earnings-release-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/766421/000076642126000046/ex99110202026earningsrelea.htm", """
Alaska Air Group Form 8-K (Items 2.02, 7.01) Exhibit 99.1, third-quarter 2026 earnings release. Accession 0000766421-26-000046, filed 2026-10-20.

(columns: 3Q26 | 3Q25)
Total operating revenue | 4,308 | 3,766
Operating income (loss) | 82 | 148
Pretax income (loss), GAAP | 18 | 111
Pretax income, adjusted | 49 | 173
Income tax expense, GAAP | 165 | 38
Net income (loss), GAAP | (147) | 73
Net income (loss), adjusted | (35) | 123
Net income, adjusted excl. certain tax impacts | 40 | not presented
Diluted EPS, GAAP | ($1.32) | $0.62
EPS, adjusted | ($0.31) | $1.05
EPS, adjusted excl. certain tax impacts | $0.36 | not presented
Tax: a $75M catch-up adjustment was recorded in Q3 in adjusted results, reducing adjusted EPS by $0.67.
Load factor | 82.8% | 84.8%
Economic fuel cost per gallon | $3.94 | $2.51
Operating cash flow (three months) | 149
Capital expenditures, nine months | 965 | 963
Available liquidity (Sep 30, 2026) | $3.3B
Adjusted net debt | 5,288 | 4,770 (Dec 31, 2025)
Adjusted net debt to EBITDAR (TTM) | 5.5x | 2.9x (Dec 31, 2025)
Special items, operating | 25 | 64
""")

S["jblu-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/1158463/000115846326000097/jblu-20260930.htm", """
JetBlue Airways Corporation Form 10-Q, quarter ended September 30, 2026. Accession 0001158463-26-000097, filed 2026-10-26.

CONSOLIDATED STATEMENTS OF OPERATIONS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Passenger | 2,600 | 2,135 | 7,135 | 6,284
Other | 212 | 187 | 614 | 534
Total operating revenues | 2,812 | 2,322 | 7,749 | 6,818
Total operating expenses | 2,956 | 2,422 | 8,258 | 7,086
Operating loss | (144) | (100) | (509) | (268)
Loss before income taxes | (270) | (196) | (877) | (561)
Net loss | (257) | (143) | (823) | (425)
Basic loss per common share | (0.68) | (0.39) | (2.20) | (1.18)
Diluted loss per common share | (0.68) | (0.39) | (2.20) | (1.18)
Weighted average basic shares (millions) | 377.3 | 363.7 | 374.7 | 359.7
Weighted average diluted shares (millions) | 377.3 | 363.7 | 374.7 | 359.7

CONSOLIDATED BALANCE SHEETS (columns: September 30, 2026 | December 31, 2025)
Cash and cash equivalents | 1,258 | 1,946
Investment securities | 251 | 213
Receivables, less allowance | 403 | 372
Spare parts, aircraft fuel and supplies, less allowance | 356 | 193
Restricted cash and cash equivalents | 9 | 100
Prepaid expenses and other | 516 | 414
Total current assets | 2,793 | 3,238
Total assets | 15,966 | 16,570
Current operating lease liabilities | 101 | 79
Current maturities of long-term debt and finance lease obligations | 482 | 769
Long-term debt and finance lease obligations | 7,911 | 7,729
Long-term operating lease liabilities | 852 | 839
Total stockholders' equity | 1,337 | 2,120

CONDENSED CONSOLIDATED STATEMENTS OF CASH FLOWS (columns: 9M Sep 30 2026 | 9M Sep 30 2025) -- year to date only
Net loss | (823) | (425)
Net cash used in operating activities | (273) | (143)
Capital expenditures | (575) | (742)
Pre-delivery deposits for flight equipment | (49) | (35)
Purchase of held-to-maturity investments | (29) | --
Proceeds from the sale and maturities of held-to-maturity investments | 202 | 74
Purchase of available-for-sale securities | (94) | (420)
Proceeds from the sale of available-for-sale securities | 86 | 1,895
Proceeds from flight equipment transactions | 103 | 190
Other, net | 8 | (1)
Net cash (used in) provided by investing activities | (348) | 961
Proceeds from issuance of long-term debt, net of issuance costs | 495 | --
Proceeds from issuance of common stock | 19 | 30
Repayment of long-term debt and finance lease obligations | (658) | (339)
Acquisition of treasury stock | (8) | (8)
Net cash used in financing activities | (152) | (317)
Cash, cash equivalents, restricted cash and restricted cash equivalents at end of period | 1,522 | 2,649
Footnote (1): Cash and cash equivalents 1,258 | 2,410; Restricted cash and cash equivalents 264 | 239

OPERATING STATISTICS, MD&A (columns: 3M 2026 | 3M 2025)
Revenue passenger miles (millions) | 14,439 | 14,372
Available seat miles (millions) | 17,268 | 16,884
Load factor | 83.6% | 85.1%
Yield per passenger mile (cents) | 18.01 | 14.86
Passenger revenue per ASM (cents) | 15.06 | 12.65
Operating revenue per ASM (cents) | 16.28 | 13.75
Operating expense per ASM (cents) | 17.12 | 14.34
Operating expense per ASM, excluding fuel (cents) | 11.78 (up 7.0% year over year)

NOTES / MD&A (as relayed by the fetch tool)
Debt note: total debt and finance lease obligations $8,450 million gross at Sept. 30, 2026 (vs $8,560 million at Dec. 31, 2025); net of $57 million issuance costs, carrying value $8,393 million.
Liquidity: "$2.2 billion in liquidity", which includes "$1.6 billion in unrestricted cash, cash equivalents, and investment securities" and the "$600 million undrawn Citibank line of credit".
Investment securities: current $251M + long-term $117M = $368M (available-for-sale: commercial paper $70M, debt securities $6M; held-to-maturity corporate bonds $292M).
Passenger revenue rose 21.8%, "mainly driven by a 21.2% higher yield and a 2.2% increase in revenue passengers".
Aircraft fuel rose $329 million (61.0%); average price per gallon up 57.4%.
Special items Q3 2026: $33 million, "the remeasurement of a litigation reserve based upon an updated estimate of probable loss".
Non-GAAP: adjusted operating loss $(111) million; adjusted net loss $(226) million; adjusted loss per share $(0.60).
No share repurchases in Q3 (treasury shares 163 million at both June 30 and Sept. 30, 2026).
""")

S["ulcc-10q-q3-2026"] = ("https://www.sec.gov/Archives/edgar/data/1670076/000167007626000103/fron-20260930.htm", """
Frontier Group Holdings, Inc. Form 10-Q, quarter ended September 30, 2026. Accession 0001670076-26-000103, filed 2026-10-28.

CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (columns: 3M Sep 30 2026 | 3M Sep 30 2025 | 9M 2026 | 9M 2025)
Operating revenues: Passenger | 1,327 | 854 | 3,514 | 2,636
Operating revenues: Other | 28 | 32 | 112 | 91
Total operating revenues | 1,355 | 886 | 3,626 | 2,727
Total operating expenses | 1,463 | 963 | 4,114 | 2,925
Operating income (loss) | (108) | (77) | (488) | (198)
Income (loss) before income taxes | (104) | (76) | (479) | (186)
Net income (loss) | (104) | (77) | (466) | (190)
Earnings (loss) per share, basic | (0.45) | (0.34) | (2.03) | (0.84)
Earnings (loss) per share, diluted | (0.45) | (0.34) | (2.03) | (0.84)
Weighted-average common shares outstanding, basic | 230,242,641 | 228,174,036 | 229,882,164 | 227,515,630
Weighted-average common shares outstanding, diluted | 230,242,641 | 228,174,036 | 229,882,164 | 227,515,630

CONDENSED CONSOLIDATED BALANCE SHEETS (columns: September 30, 2026 | December 31, 2025)
Cash and cash equivalents | 976 | 671
Accounts receivable, net | 166 | 85
Supplies, net | 105 | 90
Other current assets | 104 | 112
Total current assets | 1,351 | 958
Operating lease right-of-use assets | 4,529 | 4,806
Total assets | 7,032 | 7,220
Current maturities of long-term debt, net | 160 | 301
Current maturities of operating leases | 724 | 779
Long-term debt, net | 322 | 313
Long-term operating leases | 3,844 | 4,070
Total stockholders' equity | 37 | 491
[No finance lease row on the balance sheet.]

CONDENSED CONSOLIDATED STATEMENTS OF CASH FLOWS (columns: 9M Sep 30 2026 | 9M Sep 30 2025) -- year to date only
Net loss | (466) | (190)
Gains recognized on sale-leaseback transactions | (126) | (157)
Early Return Agreements charges | 180 | --
Other liabilities | 615 | (7)
Cash provided by (used in) operating activities | 150 | (434)
Capital expenditures | (35) | (53)
Pre-delivery deposits for flight equipment, net of refunds | 156 | (105)
Other | (1) | --
Cash provided by (used in) investing activities | 120 | (158)
Proceeds from issuance of debt, net of issuance costs | 77 | 354
Principal repayments on debt | (211) | (188)
Proceeds from sale-leaseback transactions | 172 | 248
Cash provided by financing activities | 35 | 418
Cash, cash equivalents and restricted cash, end of period | 976 | 566

OPERATING STATISTICS, MD&A (columns: 3M 2026 | 3M 2025 | change)
Revenue passenger miles (millions) | 9,000 | 7,815 | 15%
Available seat miles (millions) | 11,419 | 9,689 | 18%
Load factor | 78.8% | 80.7% | (1.9) pts
Total revenue per passenger ($) | 138.22 | 106.44 | 30%
RASM (cents) | 11.87 | 9.14 | 30%
CASM (cents) | 12.81 | 9.95 | 29%
CASM excluding fuel (cents) | 9.09 | 7.53 | 21%
Adjusted CASM excluding fuel (cents) | 7.84 | 7.53 | 4%
Fuel gallons consumed (thousands) | 107,214 | 92,188 | 16%
Fuel cost per gallon ($) | 3.96 | 2.54 | 56%

NOTES / MD&A (as relayed by the fetch tool)
Note 5: total debt gross $486 million; less debt acquisition costs and other discounts, net $(4) million; current maturities (net) $160 million; long-term debt, net $322 million.
Liquidity: total available liquidity of $1,178 million, consisting of $958 million of unrestricted cash and cash equivalents plus availability under the revolver ($220 million commitments, undrawn at Sept. 30, 2026).
Restricted cash $18 million at Sept. 30, 2026 ($17 million at Dec. 31, 2025), presented as a component of cash and cash equivalents on the balance sheet.
Revenue increase "primarily due to the 30% increase in revenue per available seat mile"; capacity up 18%, "primarily driven by an 18% increase in average daily aircraft utilization".
Fuel expense rose 82% to $425 million (56% higher cost per gallon, 16% more gallons).
Adjusted CASM excludes "$136 million in expenses related to the Early Return Agreements" and a $6 million collective bargaining ratification expense.
Non-GAAP: GAAP pre-tax loss $(104) million; adjusted pre-tax income $39 million; adjusted net income $40 million.
Sale-leaseback gains are included "as a component of other operating expenses"; $32 million in the quarter.
No share repurchases (only shares withheld for employee taxes).
""")

os.makedirs(os.path.join(HERE, "sources"), exist_ok=True)
for slug, (url, body) in S.items():
    with open(os.path.join(HERE, "sources", slug + ".txt"), "w") as f:
        f.write(url + "\n" + READ + "\n" + NOTE + "\n" + body.strip() + "\n")
print("wrote", len(S), "source files")
