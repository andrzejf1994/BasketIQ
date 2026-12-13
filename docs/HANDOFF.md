# BasketIQ handoff

The implementation is on the basketiq/phases-1-2 branch of andrzejf1994/BasketIQ, based on main at e3b1f32. Read [status and validation](PROJECT_STATUS.md) before relying on retailer operations. See [scope](PROJECT_SPECIFICATION.md), [architecture](ARCHITECTURE.md), [schema and transfer](DATABASE_SCHEMA.md) and [pinned sources](RETAILER_API_ANALYSIS.md).

## Start here

Use Python 3.14.2+ and run `uv sync --python 3.14` followed by `uv run python -m pytest -q`. In the current cloud workspace use `.ha/bin/python -m pytest -q`. See [AGENTS.md](../AGENTS.md) for Ruff, mypy and disposable database commands. For an isolated manual run create a test config directory with a configuration.yaml and copy custom_components into it. Run `uv run hass -c /absolute/test/config`. Follow [setup](../README.md) to create the household first and add accounts individually.

## Module map and contracts

- `custom_components/basketiq/__init__.py` registers services and manages the shared store. `config_flow.py` handles UI setup, credentials, reauth and reconfiguration. `auth/browser.py` parses callbacks. Account configuration includes retailer, name, optional person, minutes, region and token fields. Never serialize entry.data. Options enabled and auto control polling and overrides. Household auto defaults are keyed by retailer.
- `coordinator.py` exposes refresh, activate and read. `entity.py` selects platforms and stable IDs. `services.py` registers admin-only calls. `diagnostics.py` uses an allowlist. `repairs.py` manages database connectivity issues.
- `retailers/adapters.py` defines Adapter, Capabilities and Profile. Each private client handles its own token strategy. Use the existing per-account sync lock for every added network operation. Never invoke a paid offer, redeem points or automate challenges.
- `core/models.py` defines Receipt(external, purchased, currency, total, items, raw, savings, store, adjustments, net) and Product(name, quantity, unit, price, total, external, gtin, refund, brand, image, link, package, net). Amounts are nullable integers. Quantities preserve decimal text. Treat external identifiers as strings. Raw fields are private. Coupon.evaluate applies its window in the retailer zone. Coupon.eligible requires available status and a free operation.
- `core/sync.py` orchestrates pages, normalized details, state checkpoints, loyalty and activation history. `database/store.py` is the reusable persistence interface. Use the methods below for offline history. An account ID is the stable hash exposed on its status sensor.

```python
runtime = hass.data["basketiq"]
household = runtime["home"]
account = runtime["accounts"][account_id]
db = household.db
page = await db.receipts(account_id, limit=25, offset=0)
if page:
    purchase = await db.detail(account_id, page[0]["external"])
offers = await db.coupons(account_id)
profile = await db.loyalty(account_id)
await account.refresh(historical=False)
```

For intentional activation check `account.sync.client.caps.activation` then call `await account.activate(external)` for one or `await account.activate("*")` for all. Biedronka shaking uses the separate shake capability and action. The service layer exposes refresh, historical, receipts, receipt, coupons, activate, activate_all, shake and export under basketiq. Preserve HA authorization when adding transports.

HA bus events `basketiq_new_receipt` and `basketiq_new_coupon` contain account and external strings. Each event entity uses the corresponding short event type. Writes commit first. Initial and forced historical imports are silent. Incremental receipt events require a purchase timestamp later than the previous success.

## Validation and next work

Synthetic fixtures are inline in tests/test_sync.py. tests/test_ha.py uses a temporary HA configuration, mocked retailer calls, Browser Companion cleanup and the installed Marketplace parser. tests/test_storage.py exercises one portable dataset against the engines in tests/compose.yaml. CI is in .github/workflows/validate.yml.

Before extending the backend collect sanitized samples for the open items in PROJECT_STATUS.md and test real browser cancellation, rotated tokens and store-specific coupon costs. Keep newly discovered mappings in adapters. Profile the full-history reads and consider SQL aggregates for large accounts. Add authenticated read APIs and canonical product assignments in phase 3, analytics and budgets in phase 4, then opt-in suggestions, To-do, Assist and AI in phase 5. Keep new tables in numbered migrations alongside their first consumers.
