# BasketIQ database

The authoritative SQLAlchemy Core definitions are in `database/schema.py`. Revision 1 creates the tables and revision 2 ensures unique line position, raw receipt and account state indexes plus coupon and identifier indexes. Revisions 3–14 extend the existing schema. Opening the store checks the revision and queries every declared column. A later unknown revision fails closed.

| Tables | Relationships and semantics |
| --- | --- |
| retailers, accounts, members, stores | Accounts reference a retailer and optional HA person record. Stores use available retailer labels or numbers. |
| receipts, raw_receipts, items, adjustments | Receipt ID hashes account and external ID. Lines use receipt and ordinal. Raw JSON is sanitized. Adjustments hold kind, label and amount. Refund items have a flag. Deposits can use adjustment kind deposit when a verified parser exists. |
| products, identifiers, mappings, canonical_products, categories, equivalent_groups | Retailer products link verified identifiers to product rows. Mappings reference canonical products with provenance. Category and equivalence assignments are optional. |
| coupons, coupon_history | Current offers reference accounts. Status transitions, activation attempts and verification outcomes are timestamped. |
| loyalty, loyalty_transactions | Account profile snapshot, campaign data and individual wallet movements. |
| sync_state, sync_runs, audit | Account cursor, success timestamp, error class, runs and connection records. |

Amounts are signed integer hundredths in the source currency. Missing amounts remain SQL NULL. Quantity is exact source text. Units, package, GTIN, original names, net and gross values are nullable. Source purchase timestamps retain offsets where provided. Totals use receipt totals only. Reimport replaces line sets within a transaction and reuses IDs for recognizable lines after source reordering. The database is dedicated to one BasketIQ household and one writer process.

| Revision | Additions |
| --- | --- |
| 3 | Category parents and archive state, scoped assignments, mapping history, rules and a purchase-date index. |
| 4 | Currency-specific recurring budget limits and month overrides. |
| 5 | Suggestion status and linked item IDs, owned To-do entries, and versioned AI classification cache keys. |
| 6 | Notification claims and per-group automatic To-do policies. |
| 7 | Derived basket discount allocations keyed by line ID. A bounded backfill runs during upgrade. |
| 8 | User-confirmed package size, unit and multipack count keyed by retailer product. |
| 9 | Administrator-confirmed links between coupon records and canonical products, purchasing groups or categories. |
| 10 | User-entered stock snapshots and interval overrides per purchasing group and normalized unit. |
| 11 | Atomic split operation and undo records, external To-do write/confirmation records, package successor confirmations and an AI classification queue. Existing assignments and source receipts are preserved. |
| 12 | Sanitized account synchronization reports with per-feature last success and cooldown deadlines. |
| 13 | receipt_sources links a logical receipt to its source, external ID, observed amount, conflict and parser revision. source_jobs holds separate current, history, portal, wallet and repair states. catalog_snapshots holds observed metadata keyed by retailer, code and content hash. |
| 14 | `offer_details` links sanitized promotion metadata and cost evidence to coupons. `reward_actions` records account, kind, external reference, eligibility decision, state, requested and confirmed timestamps, retry policy and a small result payload. |

Revision 14 uses check-first creation. The one invalidated job is the revision 13 Biedronka mobile history scan, which read the recent endpoint. An upgrade or older snapshot restore clears that obsolete checkpoint. Existing current and web jobs, receipts, coupon history, exclusions, account settings and assignments survive. No network request or mass backfill occurs. Stop polling before making a backup. Back up the database and HA config together. Retries after DDL interruption and rollback use the procedure below.

Biedronka uses `current` and `history` jobs for recent and archived transactions. Sources `mobile`, `archive` and `web` reference the same account-scoped receipt key. Action stores offsets as opaque data. Its product codes are retailer-scoped, regular prices stay with the receipt, and catalog observations remain in `catalog_snapshots`. Weekly promotions and the last gift and lottery choices live in account-scoped jobs. Purchase tables contain no session credentials. Authentication material and independent option switches stay in HA entries. Removing an entry removes that authorization while retaining the purchase and action history.

The account lock serializes changes. A pending action commits before transmission. Its ID hashes account, action kind and offer identity. Coupons include their validity range. Gift and lottery IDs are conservatively single-use per account. A conditional pending-to-confirmed update permits one completion event. A crash between commit and event delivery can lose that event. Uncertain actions remain pending and require a status read. Restoring a stale backup can lose later requests. Keep automation off until the provider state is checked.

Revision 13 uses check-first creation under the store transaction. Legacy receipt IDs are copied into source references without duplicating raw payloads. Old Rossmann and Lidl integer checkpoints are reset. No remote calls or reparsing run in the migration. On interrupted DDL, reopen with the same build to retry from the committed revision. MySQL and MariaDB can commit DDL independently. The older build rejects a later revision, so restore the pre-upgrade backup to roll back. Never lower the version row by hand.

The legacy complete column means an item list exists. Detail reads derive independent coverage from nullable fields, documents and source conflicts. Historical paid observations are computed from receipt items and line_discounts. Catalog snapshots are never inputs to these calculations. Availability payloads remain provider observations. Validated GTINs may enrich missing product identifiers. The logical raw record holds complementary summary, detail, fiscal, PDF and extraction fields. It is not a byte-for-byte response archive.

Canonical assignment priority is receipt item, retailer product and verified GTIN. Corrections can restore a prior mapping while keeping the audit trail. The application reads mappings and rules at query time so a correction affects historical reports. Purpose rules resolve in item, receipt, product, group, category, account and retailer order. Descendant categories are included when filtering by a parent category. Category exclusions apply to the assigned category itself.

For reconciliation, net line value takes precedence over total line value. Refund lines contribute negative charges. A discount-kind adjustment reduces the basket total by its magnitude. If known line charges plus explicit adjustments equal the paid total, unattributed discounts are allocated to positive lines with no net value. Allocation uses proportional line value, integer floors and largest remainders with receipt line order breaking ties. Unknown or unreconciled amounts stay visible. Allocations do not overwrite source rows. Product budgets use known allocated charges. Whole-basket budgets replace fully eligible line sums with known paid totals, including packaging, and accept summary-only payments.

Revision 2 and later logical snapshots can be restored to an empty current database. The receiver reconstructs missing derived discount allocations. Perform offline restoration before setting up the destination household, which seeds the category directory.

## Backup and migration

Pause polling, finish any active imports and run the admin action `basketiq.export`. It atomically replaces `/config/basketiq/export.json` with a logical snapshot. Keep this file private. It contains shopping history and card data. HA entries and credentials are managed separately.

With the destination offline, use the development environment to run the following command against a trusted export.

```sh
uv run python -m custom_components.basketiq.database.restore export.json < destination.json
```

Use a private JSON file with engine sqlite and an absolute path, or engine postgresql, mariadb or mysql and keys host, port, username, password, database and tls. Use a fresh database. Restore checks schema version and emptiness, inserts in foreign key order and compares every table to the export before commit. Export and restore materialize the snapshot in memory. Keep the source. After verification disable the account entries, reconfigure the household to the target, then re-enable accounts. Changing the database setting alone does not copy data.

Use Store.receipts, detail, coupons and loyalty for reads. Store.save, coupon_state and transaction handle writes. Store.snapshot and restore provide the same transfer mechanism programmatically.

## Polish defaults

v0.3.0 retains revision 12. During catalog seeding the upgrade recognizes old fixed IDs with matching English names, original parents and active category options. It skips manually generated UUIDs, modified and archived entries, and duplicate Polish names. Existing trees retain their parent links. New categories and groups use stable IDs. The generated manual account name is localized only if it still has the original default. Receipt text, canonical products, assignments and budgets are unchanged.
