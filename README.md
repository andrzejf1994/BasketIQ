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
