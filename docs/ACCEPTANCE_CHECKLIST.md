# Functional acceptance

| Area | State | Acceptance exercise |
| --- | --- | --- |
| Household and retailer adapters | Development-tested · live verification required | Configure authorized accounts. Confirm identity, history coverage, refunds, reauthentication, loyalty and activation behavior for each retailer and locale. |
| v0.3.0 visual review | Synthetic browser checks · approval pending | Check all seven sections at 390, 768 and 1440 px in both themes. Filter by period and store, open a chart bar, inspect a receipt, select a product and review its mapping and price chart. |
| Polish defaults | Development-tested · user review pending | Switch HA between English and Polish. Confirm that seeded terms stay Polish and customized categories, products and assignments keep their original names. Verify a zł budget after saving and reopening. |
| Account refresh | Synthetic checks · live review pending | Compare panel reload with an explicit account synchronization. Inspect last feature successes, partial errors and retry deadlines without changing other accounts. |
| Panel and permissions | Development-tested · user acceptance pending | Open the administrator panel in English and Polish on desktop and mobile. Check non-admin WebSocket and Assist rejection. |
| Receipts and imports | Development-tested · live document fixtures required | Open Lidl HTML, download the sanitized layout, preview and download an embedded PDF, and inspect a labeled reconstructed receipt. Repeat a balanced import and reject a mismatched one. |
| Ranking, corrections and splitting | Development-tested | Compare ranked evidence, approve a mapping, split selected lines, check prices and recurrence, then undo from split history. Exercise the explicit option to move all past and future matches for selected retailer codes. |
| Financial analysis and package changes | Development-tested · real-data acceptance pending | Reconcile paid and allocated charges by currency. Inspect package evidence and confirm a replacement after checking variants and package units. |
| Biedronka current prices | Implemented and synthetic-tested · authorized retailer verification required | Search by product name, select a barcode or enter one directly, and verify price and stock at a known store. Compare timestamp and price with the separate receipt history. |
| Notifications | Implemented · selected paths development-tested | Check each trigger, test two recipients and a script, quiet hours, snooze, grouping, thresholds, account/category rules and cooldown. Restart and check duplicate suppression. Confirm initial and forced historical synchronization stay silent. |
| Recurrence | Development-tested | Compare baseline, seasonality with two previous years of evidence, bulk quantities, stock overrides and purpose exclusions. |
| Owned and external To-do | Development-tested through native HA services and provider doubles · provider acceptance required | Set a default list and a category or product override. Exercise manual and automatic additions, repeat after restart, make a partial purchase, then complete by quantity. Verify unrelated items remain untouched. |
| AI and Assist | Development-tested with synthetic responses · provider verification required | Queue selected labels, set the batch size, cancel one row, retry another, verify valid partial results and individual fallback. Try budget explanations and image draft import. Confirm no request changes an approved mapping. |
| Database and migration | Development-tested | Repeat backup and restore on an isolated copy of the user's database, including existing mappings, suggestions and credentials kept in config entries. |
| Kaufland coupon listing/activation and current price outside Biedronka | Unsupported | Verify the panel omits the corresponding actions. |
| Final qualification and production deployment | Deferred by user decision | Proceed after functional acceptance. |

Live retailer checks require the user's authorization and applicable credentials and Supervisor/Browser Companion setup. See [known limitations](KNOWN_LIMITATIONS.md) for provider and evidence boundaries.
