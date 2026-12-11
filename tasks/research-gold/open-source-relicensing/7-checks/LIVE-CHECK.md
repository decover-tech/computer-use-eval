# Live check: open-source-relicensing

- Date checked: 2026-12-11
- Checker: model web check (Claude), not a human
- Gold as_of: 2026-12-08 (gold version sample-2, unchanged)

## N1: BUSL-1.1 and Elastic License 2.0 are not OSI-approved

- Verdict: **CONFIRMED**
- Sources:
  - OSI approved licence list, https://opensource.org/licenses (fetched 2026-12-11; page undated, newsletter asset path 2026/12). 126 licences listed; no licence name contains "Business Source", "Elastic" or "Server Side".
  - OSI licence API, https://opensource.org/api/licenses (fetched 2026-12-11; latest approval_date in the data is 20260629). 126 entries; none matches BUSL, Business Source, Elastic or SSPL.
  - SPDX licence list data, https://raw.githubusercontent.com/spdx/license-list-data/main/json/licenses.json (list release 2026-11-25): `BUSL-1.1 isOsiApproved: false`, `Elastic-2.0 isOsiApproved: false` (also `SSPL-1.0 isOsiApproved: false`).
- Fix: none.

## N2: no OSI-approved option for MongoDB Community Server releases after 16 Oct 2018

- Verdict: **CONFIRMED**
- Source: MongoDB licensing page, https://www.mongodb.com/legal/licensing/community-edition (fetched 2026-12-11; no update date, footer "© 2026 MongoDB, Inc.").
  - Quote: "MongoDB, Inc.'s Server Side Public License (for all versions released after October 16, 2018, including patch fixes for prior versions)."
  - Quote: "Free Software Foundation's GNU AGPL v3.0 (for all versions released prior to October 16, 2018)."
  - Quote: "Commercial licenses are also available from MongoDB, Inc."
  - Apache 2.0 is listed only for "mongodb.org supported drivers", not the server. SSPL-1.0 is not OSI-approved (OSI list, OSI API and SPDX as under N1).
- Fix: none.
