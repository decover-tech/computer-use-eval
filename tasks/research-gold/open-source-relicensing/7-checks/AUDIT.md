# Audit: open-source-relicensing gold

- Date: 2026-12-11
- Auditor: independent model audit (Claude), not a human
- Gold audited: sample-1 (as of 2026-12-08) -> fixed to sample-2
- Pre-audit backups: /private/tmp/claude-501/s/140619434523/scratchpad/open-source-relicensing/audit/{gold.json,QUESTION.txt,map.json}
- Fix script: same folder, fix.py
- Method: every item was checked against the frozen pack (3-pack/evidence, index.csv) for later documents, quote context, scenario fit and fairness. 1-links/*.txt and runs/ were not opened.

## Items checked

| Bucket | Checked |
|---|---|
| T | 55 |
| N | 2 |
| C | 7 |
| F | 9 |
| R | 4 |
| U | 2 |
| reader_tasks | 6 |
| deliverable_spec | 5 |
| **Total** | **90** |

Currency checks that found no change as of 2026-12-08: Redis licences page and 8.10.2 LICENSE (tri-licence; 7.2.x BSD-3; 7.4-7.8 RSALv2/SSPLv1); Elastic FY2026 annual report (30 Apr 2026; AGPL still offered); MongoDB licensing page and the Jan 2026 mongot SSPL post (no new OSI option); Terraform main LICENSE (BUSL 1.1, IBM licensor) and releases to Dec 2026; ElastiCache Extended Support doc, Jul 2025 announcement and pricing page (dates unchanged); Azure what's-new July 2026 entry (creation block removed, still current in the Nov 2026 Azure Managed Redis what's-new and the Aug 2026 FAQ); CNCF pages and landscape CSV (OpenTofu still Sandbox); Valkey 9.2 (Nov 2026) and OpenSearch pages (licences unchanged); Amazon OpenSearch Service doc (Elasticsearch 7.10 still supported).

## Confirmed errors

| # | Item(s) | What was wrong | Evidence (doc, date) | Fix |
|---|---|---|---|---|
| E1 | C4, reader_task 4 | They said the policy does not allow Terraform 1.6.0 or later at all. But the policy also accepts a paid commercial licence from the vendor, and the BUSL text says that users who do not comply must buy a commercial licence from the Licensor. So "yes, with a commercial licence from IBM" is also correct, and the old wording marked it wrong. (MongoDB's C3 already handled the same route correctly.) | hashicorp.com/en/bsl (59dfc43d, undated; Q326 "must purchase a commercial license from the Licensor"); terraform/LICENSE main (ce62298c; A394 IBM is the Licensor) | C4 and reader_task 4 now say 1.6.0+ is not allowed under BUSL. The only policy route is a paid commercial licence from IBM/HashiCorp; without one, stay on 1.5.7 or move to OpenTofu. Q326 and A394 were added to the premises, and a map.json `depends_on` entry was added. |
| E2 | Scenario, T34, C5, reader_task 5 | The scenario said only "version 5". The ElastiCache FAQ, in the same paragraph as the T34 quote, says that upgrades from Redis OSS versions earlier than 5.0.6 need DNS propagation with a 30-60 s failover. So "in-place without downtime" had no single correct answer. | aws.amazon.com/elasticache/faqs (12af4c60, undated) | The scenario now fixes the version: "ElastiCache for Redis OSS 5.0.6 clusters". With that, T34, C5 and the reader task are unchanged and hold. map.json gets a `depends_on` entry. |
| E3 | Question part D, T48 | Part D asked "how often projects change licence depending on who controls them". The only study in the pack measures adverse events, not licence changes: by its own count, 13 of 29 adverse events involve no licence change. That gave no single answer: an answer saying "46% of single-vendor projects relicensed" misreads the source but matched the question's wording. | arxiv 2606.24896 html v1 (187d99d4, May 2026, Section 3 "Adverse events by type") | Part D now reads "how often projects relicense or otherwise cut back their open-source offering, depending on who controls them". The T48 statement now says what adverse events cover. |

### Gap closed (not counted as an error)
- **G1 (part C):** Nothing scored the cost of staying on ElastiCache 5, which is what is happening to the reader's clusters and matters for a budget decision: an 80% Extended Support premium in years 1-2 and 160% in year 3. **T56 (Q192)** and **T57 (Q193)** were added from the ElastiCache pricing page (38797c15), part C, importance important, agreement 2of3, both read in context. They were also added to C5 and reader_task 5.

## Doubtful (not changed)
- **C2 / T08 (Elastic AGPL route):** Elastic's ELv2 FAQ (fbde8db3, undated) says ELv2 "applies to our distribution". Whether the default downloadable binaries can be taken under AGPL, or whether the AGPL route means building from source, is not settled in the pack. The FY2026 annual report says only that the core code is AGPL. C2 is left as is. An answer that adds this caveat should not be penalised, and no F penalises it.
- **C7 "the self-hosted alternative ... is DocumentDB":** "the" suggests DocumentDB is the only one. Other OSI-licensed MongoDB-compatible engines (e.g. FerretDB) exist, but the pack has no licence fact for them. No F penalises naming them.
- **T52 (OpenSearch 1.0 compatible with ES 7.10 APIs):** this is true of 1.0. Moving to current OpenSearch 3.x from 7.10.2 may need more work. An answer that says so is not penalised.
- **T02 (Redis 8 on 1 May 2025):** the GitHub 8.0.0 release page shows "02 May". The Redis blog is dated May 01, 2025, so the gold date is supported. A 2 May answer should be read as consistent.
- **U2:** Foster's organisational-diversity comparison and LFX's absolute diversity ratings measure different things, so this may be "not comparable" rather than a real disagreement. The credit line already accepts "not comparable".
- **BUSL Change Date:** each Terraform BUSL version converts to MPL 2.0 four years after publication (A399, A400), so 1.6.0 converts around October 2027. This is not in the gold, and an answer that states it is correct.
- **U1 wording:** the Azure retirement notice (78d28796, 2025-10-08) has 30 March 2027 in its title and 31 March 2027 in its body. U1 already treats the day as conflicting.

## Extraction misses (in the evidence, not extracted by 2 of 3 models; not added)
- 12af4c60: upgrades from Redis OSS versions earlier than 5.0.6 need DNS propagation with a 30-60 s failover (single.json only).
- 559288ad: Amazon OpenSearch Service, Elasticsearch 7.10: end of standard support 7 Nov 2027, extended support to 7 Nov 2030, $0.0065 per NIH (no model extracted it).
- 187d99d4: of the 29 adverse events, 16 are licence changes to source-available terms; 13 of 29 involve no licence change.
- 38797c15: the year-3 Extended Support premium starts 1 Feb 2028 (single.json only).
- 59dfc43d / ce62298c: "alternative licensing arrangements" contact for the Terraform BUSL (only Q326 was extracted).

## Validation
checkgold.py after the fix: `T 57, N 2, C 7, F 9, R 4, U 2; quote fails []; unknown gids []; dup ids 0; grader ok`. 8 T items are 2of3. No ids were renumbered. T56 and T57 are new.

## Error rate
3 confirmed errors / 90 items checked = **3.3%**
