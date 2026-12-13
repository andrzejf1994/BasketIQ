# BasketIQ

**Collect. Understand. Optimize.**

A local-first Home Assistant custom integration for receipt history, shopping totals, loyalty data and offers from Biedronka, Lidl Plus, Rossmann and Kaufland. Development build, MIT. Retailer accounts use unofficial cloud APIs. See [validation status](docs/PROJECT_STATUS.md).

## Installation

Use **Home Assistant Core 2026.12.2 or newer**. [v0.2.3](https://github.com/andrzejf1994/BasketIQ/releases/tag/v0.2.3) is a development pre-release for functional acceptance. Review the [known limitations](docs/KNOWN_LIMITATIONS.md) before connecting retailer accounts.

### Home Assistant Marketplace

1. Open **Marketplace → ⋮ → Custom repositories**. Connect GitHub from the Marketplace integration settings if prompted.
2. Add `https://github.com/andrzejf1994/BasketIQ` and open **BasketIQ**.
3. On the BasketIQ repository page, choose **⋮ → Include pre-releases** and confirm. Select **Install** and verify the version is `v0.2.3`.
4. Restart Home Assistant when prompted.

### HACS

1. Open **HACS → ⋮ → Custom repositories**. Enter `https://github.com/andrzejf1994/BasketIQ`, select **Integration**, and add it.
2. Open **BasketIQ → Download → Need a different version?** and select `v0.2.3`. Use **Redownload** if BasketIQ is already downloaded. If your HACS version has a **Show beta versions** setting, enable it for BasketIQ first.
3. Download and restart Home Assistant.

### Manual installation

Download **Source code (zip)** from the [release](https://github.com/andrzejf1994/BasketIQ/releases/tag/v0.2.3). Extract the entire `custom_components/basketiq` directory into `/config/custom_components/`, including the compiled frontend, PDF worker, translations and brand files. Confirm the manifest is at `/config/custom_components/basketiq/manifest.json`, then restart Home Assistant.

### Setup

1. In Settings → Devices & services, add BasketIQ. Create the household. SQLite uses `/config/basketiq/basketiq.db`. External databases need a dedicated empty database and a user with schema and data permissions. TLS verification defaults to on.
2. Add BasketIQ again for each account. Keep the retailer name or enter a custom name. Additional accounts for the same retailer get numbered defaults. Select an optional person and polling interval. For Lidl Plus and Biedronka install and start [Browser Companion](https://github.com/Przemko92/homeassistant-browser-companion) on a Supervisor system. Follow the browser link to complete login and any challenges. Rossmann and Kaufland use direct sign-in.
3. Wait for the initial import. Use the account synchronization switch to pause polling. Automatic coupon activation and Biedronka shaking default to off. Account removal retains history. Signing in again with the same retailer identity reconnects it.

Copy the `account` attribute from the synchronization status sensor for admin actions. Call `basketiq.receipts` for a page of purchases, then `basketiq.receipt` with that account and the returned `external` value. Monetary amounts in responses are minor units. Household spending uses the configured HA currency. No FX conversion is applied.

Treat exports as private shopping and loyalty records. See [database migration](docs/DATABASE_SCHEMA.md) and [developer handoff](docs/HANDOFF.md).

## BasketIQ panel

Sign in as a Home Assistant administrator and open **BasketIQ** in the sidebar. The panel loads from the installed integration. Home Assistant does not need Node.js.

- Find purchased items under **Receipts**. Download the sanitized Lidl HTML layout or preview an available embedded PDF. Structured-only receipts are labeled as reconstructions. Local JSON and CSV imports are validated for exact reconciliation before saving. CSV requires `external,purchased,currency,total,name,quantity,unit,line_total` with integer minor units and an ISO purchase date. An optional `refund` column accepts `true`. JSON also supports signed deposit, correction and discount adjustments.
- Under **Categories**, create purchasing groups and organize categories. Under **Mapping**, create a canonical product, select an original item and approve the assignment. Use the retailer product or verified GTIN scope for recurring purchases. Rank mapping candidates, review the evidence, and use **Split a product** for audited corrections with undo. Define package sizes only when the quantity refers to a known package.
- Use **Analytics**, **Prices** and **Budgets** to inspect amounts by currency. Budget spending uses known item charges and reconciled basket discount allocations. The receipt paid amount remains available separately. Use **Prices** to review package changes or check a Biedronka price card by barcode and store.
- Group comparable products to enable purchase predictions. **Shopping list** generates suggestions for review and can add them to the BasketIQ list or a compatible Home Assistant To-do list. Select the default and optional product/category destinations in **Shopping list**. Automatic addition and completion are separate opt-ins per group.
- Mapping can ask an installed AI Task provider to classify one label or queue selected labels in batches. The selected provider receives those labels. The output is advisory and does not change the catalog. Compatible Assist agents can opt into the administrator BasketIQ API with separate read and shopping-approval tools.

See the [acceptance checklist](docs/ACCEPTANCE_CHECKLIST.md) and [known limitations](docs/KNOWN_LIMITATIONS.md) before using this development build.
