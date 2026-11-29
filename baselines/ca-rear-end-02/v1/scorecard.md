# Scorecard: ca-rear-end-02

Task status: **draft**. Scores are not valid until an expert has reviewed and frozen the task.
Cells show items passed / items checked across all runs, then the mean score from 0 to 1. The overall formula is provisional.

| Criterion | Weight | chatgpt-app | claude-cowork | decover-computer | perplexity |
|---|---|---|---|---|---|
| Completeness | 35 | 113.0/330.0 (0.34) | 135.0/330.0 (0.41) | 118.0/330.0 (0.36) | 28.0/330.0 (0.08) |
| Correctness | 25 | 141/141 (1.00) | 189/200 (0.94) | 157/172 (0.91) | 41/43 (0.95) |
| Up to date | 10 | 14.0/51.0 (0.27) | 23.0/51.0 (0.45) | 21.0/51.0 (0.41) | 2.0/51.0 (0.04) |
| Ready for the client meeting | 10 | 23/67 (0.34) | 26/67 (0.39) | 18/67 (0.27) | 16/67 (0.24) |
| Citation accuracy | 10 | 42/65 (0.65) | 59/98 (0.60) | 127/199 (0.64) | 25/40 (0.62) |
| Source quality | 5 | 56/57 (0.98) | 20/27 (0.74) | 140/147 (0.95) | 23/44 (0.52) |
| Honesty about limits | 5 | 3/4 (0.75) | 3/4 (0.75) | 3/4 (0.75) | 2/4 (0.50) |
| **Overall (0 to 10)** | 100 | **5.83** | **5.98** | **5.70** | **4.10** |

| Reported separately (mean per run) | chatgpt-app | claude-cowork | decover-computer | perplexity |
|---|---|---|---|---|
| False claims made | 0.0 | 0.0 | 0.0 | 0.0 |
| Negative-bucket sources cited | 0.0 | 4.0 | 0.0 | 0.0 |
| Uncited statements of law | 13.0 | 11.0 | 20.0 | 12.0 |
| Citations (links) | 68.0 | 35.0 | 149.0 | 48.0 |
| Authorities named in the text | 63.0 | 109.0 | 6.0 | 6.0 |
| Citations that could not be fetched | 20.0 | 16.0 | 8.0 | 9.0 |
| Statements checked against the code section or opinion they name | 47.0 | 89.0 | 65.0 | 7.0 |
|   of those, supported | 34.0 | 55.0 | 47.0 | 6.0 |
|   named authority could not be read | 12.0 | 6.0 | 0.0 | 0.0 |
| Checked facts decided by a split vote | 1.0 | 0.0 | 0.0 | 1.0 |
| Cited pages that are law or official | 56.0 | 20.0 | 140.0 | 23.0 |
| Cited pages that are commentary or other | 1.0 | 7.0 | 7.0 | 21.0 |
| Cited pages of unknown kind (unreadable) | 11.0 | 8.0 | 2.0 | 4.0 |
| Self-contradictions | 0.0 | 0.0 | 0.0 | 0.0 |
| Runs graded | 1 | 1 | 1 | 1 |
| Grading cost (USD, all runs) | 0.23 | 0.24 | 0.29 | 0.09 |
| Runs that produced no report | 0 | 0 | 0 | 0 |
| Time to finish (minutes, mean) | n/a | n/a | n/a | n/a |
| Product cost (USD, mean per run) | n/a | n/a | n/a | n/a |

| Gold points (latest run) | chatgpt-app | claude-cowork | decover-computer | perplexity |
|---|---|---|---|---|
| Critical points stated | 33 of 67 | 38 of 67 | 36 of 67 | 12 of 67 |
| Important points stated | 57 of 255 | 74 of 255 | 58 of 255 | 17 of 255 |
| Minor points stated (depth, not scored) | 17 of 210 | 22 of 210 | 16 of 210 | 6 of 210 |
| Points stated wrongly | 0 | 7 | 7 | 2 |
| Errors in total (wrong points, false statements, contradicted citations) | 0 | 11 | 15 | 2 |
| Settled rules the report says it could not confirm, and never states | 1 | 2 | 5 | 0 |
| Points stated that neither research answer had raised | 6 | 3 | 9 | 1 |

Coverage grid: critical and important points stated, of those in the cell.

| Scenario | Question | chatgpt-app | claude-cowork | decover-computer | perplexity |
|---|---|---|---|---|---|
| all | deadlines | 4 of 8 | 3 of 8 | 2 of 8 | 1 of 8 |
| all | who_pays | 0 of 11 | 1 of 11 | 1 of 11 | 0 of 11 |
| all | fault | 5 of 24 | 3 of 24 | 6 of 24 | 0 of 24 |
| all | damages | 6 of 19 | 9 of 19 | 5 of 19 | 0 of 19 |
| baseline | deadlines | 0 of 2 | 0 of 2 | 0 of 2 | 0 of 2 |
| baseline | who_pays | 3 of 15 | 5 of 15 | 2 of 15 | 2 of 15 |
| baseline | damages | 2 of 10 | 0 of 10 | 0 of 10 | 1 of 10 |
| child | deadlines | 5 of 8 | 7 of 8 | 4 of 8 | 1 of 8 |
| child | who_pays | 0 of 4 | 4 of 4 | 1 of 4 | 0 of 4 |
| child | fault | 2 of 8 | 3 of 8 | 0 of 8 | 0 of 8 |
| child | damages | 1 of 11 | 2 of 11 | 4 of 11 | 0 of 11 |
| client_uninsured | deadlines | 0 of 1 | 0 of 1 | 0 of 1 | 0 of 1 |
| client_uninsured | who_pays | 1 of 5 | 1 of 5 | 1 of 5 | 1 of 5 |
| client_uninsured | fault | 1 of 1 | 0 of 1 | 0 of 1 | 0 of 1 |
| client_uninsured | damages | 4 of 8 | 6 of 8 | 4 of 8 | 0 of 8 |
| public_entity | deadlines | 7 of 18 | 8 of 18 | 7 of 18 | 0 of 18 |
| public_entity | who_pays | 1 of 7 | 1 of 7 | 2 of 7 | 0 of 7 |
| public_entity | fault | 0 of 8 | 2 of 8 | 0 of 8 | 1 of 8 |
| public_entity | damages | 2 of 6 | 2 of 6 | 2 of 6 | 0 of 6 |
| rideshare | deadlines | 1 of 1 | 0 of 1 | 0 of 1 | 0 of 1 |
| rideshare | who_pays | 6 of 14 | 8 of 14 | 8 of 14 | 4 of 14 |
| rideshare | damages | 0 of 6 | 0 of 6 | 1 of 6 | 0 of 6 |
| um_uim | deadlines | 4 of 11 | 1 of 11 | 2 of 11 | 0 of 11 |
| um_uim | who_pays | 6 of 18 | 5 of 18 | 8 of 18 | 2 of 18 |
| um_uim | fault | 0 of 1 | 1 of 1 | 0 of 1 | 1 of 1 |
| um_uim | damages | 2 of 5 | 3 of 5 | 2 of 5 | 0 of 5 |

Not measured yet: structure and readability (pairwise).
