# Development test plan

Run the repository backend tests, Ruff and configured mypy. Run `npm ci --prefix frontend`, `npm run build --prefix frontend` and `npm test --prefix frontend`. The browser smoke test uses headless Chromium with a mobile viewport and fixture WebSocket responses for safe receipt display, PDF rendering and pagination. The HA lifecycle test boots an isolated Core instance and exercises WebSocket authorization, admin service behavior, account isolation, native external To-do services, platform setup and unloading.

The catalog and financial tests exercise receipt import idempotence, refund and deposit handling, exact discount rounds, period budgets, currency boundaries, mapping and exclusions, comparable units, bulk replenishment estimates, restart linkage and upgrade from revision 2. Focused acceptance fixtures cover split undo, reordered receipt lines, alert deduplication, shrinkflation, current prices, external list reconciliation after restart, seasonality and AI batch fallback. Run storage cases against disposable SQLite, PostgreSQL, MariaDB and MySQL. Test only one external image at a time when Docker storage is limited.

Run the official Hassfest workflow and local Marketplace manifest parser. The GitHub workflow includes remote HACS validation. Record actual results in [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Future qualification

After functional acceptance, select candidate revisions and create a clean HA installation plus a copy of an earlier isolated database. Verify installation, update, reload, restore and rollback. Exercise real authorized retailer flows with representative accounts, locale and receipt formats. Test supported AI providers independently, review what data they receive and confirm cancellation and offline behavior. Record per-capability evidence and remaining limits before a release decision. This procedure remains pending.
