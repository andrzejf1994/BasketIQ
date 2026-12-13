# Architecture

One household config entry owns a SQLAlchemy async engine and household coordinator. Another config entry per account provides independent setup, authentication failure, reauthentication, reconfiguration, reload and unload. HA exposes subentry management, but its reauth flow targets a config entry. Separate entries keep each account independently recoverable. The device registry connects accounts to the household via `via_device`. HA entity platforms register stable entity IDs. Account unique IDs hash retailer and verified account identity. They are independent of display names and person assignment.

Each entry exposes its coordinator in `runtime_data`. The household must load first. HA retries accounts that start earlier. Disable account entries before changing the household database. Removal unloads runtime state and keeps rows. The account switch pauses subsequent polls. A blocked retailer leaves committed history accessible. The database never falls back to another engine.

Config flows authenticate before account creation. The browser mixin manages discovery, progress and cleanup. PKCE and human challenges stay in that flow. Direct passwords live in the login flow only. Token callbacks update entry data on rotation. Sync serializes network work per account and uses a separate database transaction lock. Auth errors trigger HA reauth. Other failures preserve previous data and defer retries until a later poll after the backoff deadline.

Adapter capabilities gate entity creation and action execution. Adapter pages carry private source rows to detail parsers. Normalized Receipt, Product, Coupon and Profile objects cross into synchronization. Source data goes through recursive filtering. Sticker and points campaigns remain separate. Only explicit purchase identities within an account are deduplicated. No reviewed API proves that a transaction ID is globally unique across accounts.

Compatibility baseline is the tested stable Core 2026.12.2, Python 3.14.2+, SQLAlchemy 2.1.9. References include the [config entry lifecycle](https://developers.home-assistant.io/docs/config_entries_index/), [Core config entries](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/config_entries.py), [frontend entry management](https://github.com/home-assistant/frontend/blob/dev/src/data/config_entries.ts) and [HACS integration requirements](https://hacs.xyz/docs/publish/integration/). Core Marketplace reads hacs.json. Distribution includes an integration manifest, local brand icon and translations.


## Household application

The household registers an admin-only custom sidebar panel. Home Assistant serves the built Lit module through a static route and authorizes private data through two authenticated WebSocket commands. The household removes the panel and administrator Assist registration on unload. The static route serves executable assets only. Receipt text is rendered through Lit interpolation.

Catalog, finance, purchase and shopping services use SQLAlchemy Core through the existing store. Receipt and product results are paginated. Finance aggregates receipt and line cohorts in SQL. Price and recurrence reads enforce an observation limit and accept a bounded source date range. Raw retailer data remains in the existing private store.

The household price index is calculated per currency and compatible product/unit pair. Each product's mean price per normalized unit is its known charge divided by purchased quantity. Reference-period quantity weights both periods. Basket index equals 100 times the comparison-period cost divided by the reference cost for pairs observed in both. Coverage is the reference spending share represented by those pairs. The panel chooses the immediately preceding equal-length reference period.

Recurrence groups purchases by date, approved equivalent group and normalized unit. It requires three purchase days. Median recent interval and quantity establish the usual rate. The ratio of last purchase quantity to median quantity stretches or shortens the interval. History size and interval variability affect the confidence score. Shopping suggestion identity combines group, normalized unit and most recent purchase day. The owned To-do write and link commit together.

Notifications subscribe to the existing incremental receipt event. Budget and unmapped product notices claim persistent keys before emitting `basketiq_notification`. Home Assistant automations can route those events to notification actions. Initial and forced historical sync remain silent. To-do additions and completion use separate per-group opt-ins. Completion checks compatible purchases after the linked item was created and leaves incomplete quantities open.
