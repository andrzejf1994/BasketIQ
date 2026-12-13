# Product scope

BasketIQ aggregates household purchases under one local-first Home Assistant domain. Account histories survive removal. Access to retailer endpoints is capability-based, polling is independent and automation is opt-in. Amounts retain their original currency. English and Polish are required interface languages.

1. Foundation covers HA lifecycle, household and account setup, isolated credentials, database migrations, portable backups, diagnostics and repairs.
2. Retailer integration covers Biedronka, Lidl Plus, Rossmann and Kaufland. Import available receipt history, track line items, refunds and discounts, maintain loyalty and coupon data, verify eligible activations and expose useful entities and admin actions.
3. The application adds an authenticated administrator panel, local receipt import, catalog editing, mapping audit and purpose-specific exclusions over preserved source receipts.
4. Financial tools expose separate currency series, exact minor-unit reconciliation, historical comparable prices, a weighted household price index and recurring scoped budgets with monthly overrides.
5. The shopping workflow combines approved equivalent groups, quantity-aware recurrence, persistent suggestions and native BasketIQ To-do. AI Task classification is optional, and the Assist API limits access to authenticated administrators.

The remaining items and acceptance status are tracked in [ACCEPTANCE_CHECKLIST.md](ACCEPTANCE_CHECKLIST.md). Additional retailers and final release qualification are outside this development work.
