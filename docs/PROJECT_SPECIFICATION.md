# Product scope

BasketIQ aggregates household purchases under one local-first Home Assistant domain. Account histories survive removal. Access to retailer endpoints is capability-based, polling is independent and automation is opt-in. Amounts retain their original currency. English and Polish are required interface languages.

1. Foundation covers HA lifecycle, household and account setup, isolated credentials, database migrations, portable backups, diagnostics and repairs.
2. Retailer integration covers Biedronka, Lidl Plus, Rossmann and Kaufland. Import available receipt history, track line items, refunds and discounts, maintain loyalty and coupon data, verify eligible activations and expose useful entities and admin actions.
3. Proposed next scope covers read models, authenticated WebSocket access, a panel, canonical product matching and categories.
4. Proposed next scope covers analytics, comparable prices, savings and budgets with precise unit and currency handling.
5. Proposed next scope covers purchase predictions, shopping suggestions, To-do links, notifications, Assist and opt-in AI with explicit privacy boundaries.

The sequencing of phases 3–5 is provisional. No additional retailers, advanced panel, budgets, predictions, To-do or AI belong in this implementation. Final release qualification is separate.
