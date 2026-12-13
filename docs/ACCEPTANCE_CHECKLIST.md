# Functional acceptance

| Area | State | Acceptance exercise |
| --- | --- | --- |
| Household and retailer adapters | Implemented, previous baseline reproduced, awaiting live verification | Set up the household and one account per available retailer. Verify account identity, refresh, reauthentication, history coverage and loyalty. |
| Panel and data access | Implemented, development-tested, awaiting user acceptance | Open BasketIQ as an administrator in both languages and theme modes. Verify non-admin access is denied and inspect a real or locally imported receipt. |
| Imports and catalog | Implemented, development-tested, awaiting user acceptance | Import a balanced receipt, retry the same import and reject a mismatched receipt. Map an item across history, change its category, and verify rule precedence. |
| Financial analysis | Implemented in part, development-tested, awaiting user acceptance | Reconcile paid amounts, line charges, discounts, deposits and refunds. Inspect currency separation, observed prices, price-index coverage and scoped budget overrides. |
| Alerts | Implemented in part, awaiting user acceptance | Select a test notify entity and use an incremental purchase that crosses a budget threshold. Inspect the event and repeat refresh after a restart. Confirm historical sync stays silent. |
| Predictions and owned To-do | Implemented in part, development-tested, awaiting user acceptance | Map three purchase days, compare a usual purchase with a bulk purchase, generate twice and approve a suggestion. Restart and verify its To-do link. |
| Optional AI and Assist | Implemented in part, awaiting provider verification and user acceptance | Run a classification and a local media receipt draft on a compatible AI Task provider. Correct or reject the draft before importing. Select the BasketIQ API for a compatible conversation agent and exercise admin access. |
| Kaufland coupon listing and activation | Unsupported | Keep capability off until verified API evidence is available. |
| Live retailer verification | Blocked on authorized credentials and applicable Supervisor/browser setup | Record verified capabilities per account and locale. |
| Marketplace and HACS | Local manifest parser tested, remote validation pending | Run hosting-side checks after the implementation revision is available on GitHub. |

No retailer or AI provider was live-verified in this development workspace. See [known limitations](KNOWN_LIMITATIONS.md) for incomplete requirements. Final qualification remains a separate future activity.
