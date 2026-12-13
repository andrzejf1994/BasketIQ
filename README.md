# BasketIQ

**Collect. Understand. Optimize.**

A local-first Home Assistant custom integration for receipt history, shopping totals, loyalty data and offers from Biedronka, Lidl Plus, Rossmann and Kaufland. Development build, MIT. Retailer accounts use unofficial cloud APIs. See [validation status](docs/PROJECT_STATUS.md).

## Installation

Use Home Assistant Core 2026.12.2 or newer. After the integration files are available on GitHub, add this repository as a custom integration repository in Marketplace or HACS and download BasketIQ. For local testing, copy the complete `custom_components/basketiq` directory to `/config/custom_components/basketiq`. Restart Home Assistant.

1. In Settings → Devices & services, add BasketIQ. Create the household. SQLite uses `/config/basketiq/basketiq.db`. External databases need a dedicated empty database and a user with schema and data permissions. TLS verification defaults to on.
2. Add BasketIQ again for each account. Set a name, optional person and polling interval. For Lidl Plus and Biedronka install and start [Browser Companion](https://github.com/Przemko92/homeassistant-browser-companion) on a Supervisor system. Follow the browser link to complete login and any challenges. Rossmann and Kaufland use direct sign-in.
3. Wait for the initial import. Use the account synchronization switch to pause polling. Automatic coupon activation and Biedronka shaking default to off. Account removal retains history. Signing in again with the same retailer identity reconnects it.

Copy the `account` attribute from the synchronization status sensor for admin actions. Call `basketiq.receipts` for a page of purchases, then `basketiq.receipt` with that account and the returned `external` value. Monetary amounts in responses are minor units. Household spending uses the configured HA currency. No FX conversion is applied.

Treat exports as private shopping and loyalty records. See [database migration](docs/DATABASE_SCHEMA.md) and [developer handoff](docs/HANDOFF.md).

## BasketIQ panel

Sign in as a Home Assistant administrator and open **BasketIQ** in the sidebar. The panel loads from the installed integration. Home Assistant does not need Node.js.

- Find purchased items under **Receipts**. Local JSON and CSV imports are validated for exact reconciliation before saving. CSV requires `external,purchased,currency,total,name,quantity,unit,line_total` with integer minor units and an ISO purchase date. An optional `refund` column accepts `true`. JSON also supports signed deposit, correction and discount adjustments.
- Under **Categories**, create purchasing groups and organize categories. Under **Mapping**, create a canonical product, select an original item and approve the assignment. Use the retailer product or verified GTIN scope for recurring purchases. Define package sizes only when the quantity refers to a known package.
- Use **Analytics**, **Prices** and **Budgets** to inspect amounts by currency. Budget spending uses known item charges and reconciled basket discount allocations. The receipt paid amount remains available separately.
- Group comparable products to enable purchase predictions. **Shopping list** generates suggestions for review and can add them to the native BasketIQ To-do entity. Automatic additions are opt-in per group.
- Mapping can ask an installed AI Task provider to classify one product label. The request sends that label to the selected provider. The output is advisory and does not change the catalog. Compatible Assist agents can opt into the administrator BasketIQ API with separate read and shopping-approval tools.

See the [acceptance checklist](docs/ACCEPTANCE_CHECKLIST.md) and [known limitations](docs/KNOWN_LIMITATIONS.md) before using this development build.
