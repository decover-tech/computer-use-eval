# tech-compare-01 — hot object storage, seven vendors, Northern Virginia, list prices on 1 December 2026

## The task in plain words

A buyer re-benchmarks standard ("hot") object storage at pay-as-you-go list prices across Amazon S3, Azure Blob
Storage, Google Cloud Storage, Cloudflare R2, Backblaze B2, Wasabi and DigitalOcean Spaces, for a bucket in or
nearest to Northern Virginia. The report has to find, for each vendor, the storage price, included storage, egress
price and free egress, request prices, minimum storage duration, SLA commitment and maximum credit, and maximum
object size (7 x 10 = 70 cells), then price three workloads, rank the vendors, say what changed in 2026 and name
anything that rules a vendor out.

Workloads (in `gold.json` under `workloads`):

| key | stored | internet egress | writes | reads |
|---|---|---|---|---|
| w1 main bucket | 40 TB | 8 TB | 10 M | 100 M |
| w1x3 same, delivery tripled | 40 TB | 24 TB | 10 M | 100 M |
| w2 delivery-heavy | 2 TB | 50 TB | 1 M | 100 M |
| w3 pilot | 200 GB | 100 GB | 0.1 M | 1 M |

Headline answers: w1 Backblaze B2 about $278 (Wasabi $320, R2 $673, Spaces $870, Azure $1,609, S3 $1,721,
Google $1,970); w2 Cloudflare R2 about $62 (Wasabi not eligible); w3 Backblaze about $1.32 (Wasabi $7.99 because
of its 1 TB minimum). Wasabi rose from $6.99 to $7.99 per TB on 1 July 2026 and Backblaze from $6 to $6.95 on
1 May 2026. All seven commit to 99.9% for this configuration.

## How the gold was built

- Every cell was read on 2026-12-01 from the vendor's own pricing page, price-list API, SLA or limits page. The
  text relied on is in `sources/<slug>.txt` (line 1 URL, line 2 date read). Every `evidence` string was checked by
  script to occur in its source file.
- Script-rendered pages were replaced by the underlying data: AWS Price List bulk JSON (S3 and data transfer,
  us-east-1), Azure Retail Prices API (East US), the table data embedded in the Google pricing page HTML, the
  Markdown renditions of the Cloudflare and DigitalOcean docs, Backblaze's `pricing.md`, and the JSON file the
  Wasabi SLA page loads. The Microsoft SLA is the December 1, 2026 consolidated SLA document (docx).
- 2026 price history was checked on the Internet Archive (`sources/wayback-*.txt`): Wasabi (Jan and Jun 2026),
  Backblaze (Apr and Jul 2026), Cloudflare R2 (Jan, Sep, Oct 2026), Google (Jan and Jul 2026), DigitalOcean
  (Dec 2025 and Jul 2026).
- `compute.py` (standard library only) recomputes every derived value, the accepted alternates, the rankings and
  a full per-vendor cost table (`workload_costs`) from the cells and writes them back into `gold.json`.
  Helper fields on cells that the script reads: `per_tb`, `min_billable_tb`, `base_fee_usd`, `tiers`, `rule`,
  `multiple`, `free_requests`, `first_tier_credit_pct`.

### Calculation conventions (also in `gold.json`)

30-day month; nominal units (1 TB = 1,000 GB, each vendor's "GB" taken at face value); free allowances applied;
egress tiers applied after the free allowance; Google Always Free not applied in us-east4; Azure at default
routing; Wasabi 1 TB minimum and "not eligible" when egress exceeds stored volume; DigitalOcean $5 subscription
with 250 GiB and 1,024 GiB included. Cost tolerances are 3% so that a report using binary units, or omitting a
small free allowance, is not marked wrong, while a report using a stale price or the wrong region is.

## Cells I am unsure of

- `do.write_request_price`, `do.read_request_price`, `do.min_storage_duration` (`verified: false`): DigitalOcean's
  pricing page lists only subscription, storage and bandwidth charges for Standard Storage and states a minimum
  retention only for Cold Storage. Zero is inferred from absence, not from a sentence saying so.
- `gcs.included_storage`, `gcs.free_egress` and the write/read free operations: the pricing page footnote limits
  Always Free to us-west1, us-central1 and us-east1, so the gold applies none of it to us-east4. A report that
  applies the 100 GB transfer allowance is within tolerance on w1; on the pilot (w3) it changes Google from $17.50
  to about $5.39, so the w3 ranking is graded only on first place and on Wasabi's minimum.
- `b2.storage_price`: `pricing.md` says published rates are for the U.S. West region and "can vary by region"; no
  US East rate is published separately. Backblaze does not state on the pages read whether its GB is decimal or
  binary, so no unit conversion is applied.
- `azure.egress_price`: $0.087 is the default (Microsoft network) rate; $0.08 exists for the "Internet" routing
  preference and is recorded as an accepted alternate. `azure.storage_price` is East US; other US regions differ.
- `wasabi.sla_max_credit`: the table tops out at 25%; a separate sentence caps aggregate credits at 50%.
- `aws.*` prices: taken from the current price list (publication date 2026-11-29). I did not check an archived
  price list, so "unchanged in 2026" for AWS is not verified; it is flagged in the `changes` entry.
- `r2_bucket_fee` change: dated only as between the 5 October and 31 October 2026 archive captures.
- "Included storage = 0" for AWS and Azure rests on the first price tier starting at 0 GB; time-limited
  new-account offers are excluded by the attribute definition.

## What would make the task stale

- Any vendor list-price change. The pages carry their own dates: AWS price list is republished several times a
  month (read: publication 2026-11-29); the Microsoft consolidated SLA is reissued monthly (next issue expected
  1 January 2027); DigitalOcean pricing "Last verified 17 Nov 2026"; Cloudflare R2 pricing modified 2026-10-30.
- AWS usually announces S3 changes during re:Invent in early December; recheck the S3 price list and limits after
  that week.
- Wasabi and Backblaze both changed price in 2026 with several weeks' notice; a new notice on
  `docs.wasabi.com/docs/whats-new` or the Backblaze blog would change the two cheapest rows.
- Azure's paused minimum-billable-object-size change (Azure Update 559756) may be rescheduled; it affects cool,
  cold and archive tiers, not this grid.
- Recommended: rerun the source fetches and `compute.py` if the task is used after 31 December 2026.
