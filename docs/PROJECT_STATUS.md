# Development status · 2026-12-13

Branch `work` started clean at `2c283a1`, the partial phase 3–5 implementation. Its parent is the recovered phase 1–2 revision `2f1172c`. The current development changes are in the working tree.

## Functional acceptance build

- Receipts support passive Lidl HTML layouts, embedded PDF raster previews and explicit downloads. Structured data appears as a reconstruction. The build includes the browser worker.
- Product ranking reports deterministic evidence. Product splits preserve source receipts, update historical reads, record impact and support operation-level undo. Receipt refresh reuses recognizable line IDs across source reorderings.
- The panel exposes store-specific Biedronka current-price lookup separately from receipt observations. Verified package inputs can produce suspected shrinkflation and allow administrator confirmation of a size reduction. The notification panel configures all 15 trigger kinds, recipients, scripts, thresholds, grouping, quiet hours, snoozing and cooldown.
- The shopping panel supports native Home Assistant external To-do destinations, alongside the owned list. Separate opt-ins control auto-addition and completion. Persistent write claims and item IDs support reconciliation and preserve unrelated items. Recurrence considers seasonality when prior years agree.
- The AI Task queue persists progress and retries. It reuses cached results, validates rows individually, falls back to individual calls and leaves approved mappings untouched.

| Current development check | Result |
| --- | --- |
| Backend | 30 passed, 3 external parametrizations skipped by default, 7 warnings. Includes isolated Home Assistant and native external To-do service coverage. |
| Frontend | TypeScript/Vite production build and mobile Chromium smoke test passed. The browser test covers receipt viewing and pagination, PDF rendering, Biedronka lookup and split form submission. |
| Static analysis | Ruff check and formatting, configured mypy (two files), Git whitespace checks passed. |
| Integration validation | Official Hassfest reported 1 integration and 0 invalid. The local Marketplace parser passed in pytest. |
| Portable storage | Revision 11 passed on SQLite, PostgreSQL 17 Alpine, MariaDB 11 and MySQL 8.4 with isolated loopback databases. The expanded storage suite passed separately on each engine. The MySQL rerun used a disposable memory-backed data directory and reduced test-only InnoDB settings after the default container exited. |

Authorized retailer accounts, selected To-do and AI providers, and user functional acceptance remain pending. See [functional acceptance](ACCEPTANCE_CHECKLIST.md) and [known limitations](KNOWN_LIMITATIONS.md).

## Previously reported phase 1–2 validation

## Implemented and exercised

- Core 2026.12.2 with Python 3.14.10 booted against a temporary configuration. Household and two mocked Rossmann account entries, shared database, sensor creation, service response, reauth identity rejection and unloading were exercised.
- SQLite, PostgreSQL 17, MariaDB 11 and MySQL 8.4 passed schema creation, reopen, account isolation, idempotent replacement, sanitization, snapshot comparison, restore to SQLite and rejection of a nonempty target.
- Synthetic inputs exercise four receipt adapters, exact amounts, weighted HTML, fallback details, refunds, pagination, resume, cancellation, event suppression, incremental updates, activation checks, token rotation, concurrent refresh, PKCE state, OTP and rate limits.

## Validation log

| Check | Result |
| --- | --- |
| Python pytest full default run | 15 passed, 3 external parametrizations skipped by default, 7 warnings |
| Storage suite with TEST_DATABASES=postgresql,mariadb | 3 passed including SQLite, 1 skipped |
| Storage suite with TEST_DATABASES=mysql | 2 passed including SQLite, 2 skipped |
| Ruff check and format --check | Passed, 48 files formatted |
| mypy | Passed for core/models.py and database/store.py only |
| uv pip check, git diff --check, docker compose config | Passed |
| Official ghcr.io/home-assistant/hassfest | Passed, 1 integration, 0 invalid. Initial run rejected duplicate Core SQLAlchemy dependency and invalid service response metadata. Both fixed. |
| Core Marketplace RepositoryManifest.from_dict | Passed on hacs.json |
| HACS GitHub action | Configured, pending a GitHub revision with these files. Remote catalog checks skipped. |

Docker ran out of space with all three images. Separate disposable stacks succeeded. MySQL initially rejected unsecured public key retrieval. The test container now authenticates locally via its health check before client connections. External tests used loopback without TLS. The HA test environment logs a missing optional camera libturbojpeg optimization. BasketIQ tests passed. No final release checks.

## Implemented, awaiting live validation

Retailer authentication and refresh, Supervisor discovery, real CAPTCHA and MFA sessions, historical limits, API shape changes, coupon eligibility and activation effects, product requests, wallet history, remote TLS and migration into external destinations. Confirm paid and points exclusions with current account data before enabling automation. Automatic activation defaults to off.

## Limits and blockers

- Real accounts and a Supervisor with Browser Companion were unavailable. Real historical coverage and offer semantics remain unverified. Product queries provide sanitized source results. A common normalized remote catalog needs verified samples.
- Lidl stops at an empty previous year or a repeated page. A changed detail with an unchanged summary needs historical refresh. Biedronka fallback covers missing fiscal lines. Dedicated deposit parsing, certain pricing and discount breakdowns and complete wallet histories lack verified source fields. Ambiguous statuses remain unknown.
- No verified Kaufland coupon operations or separate points or card endpoints. No reliable cross-account identity for automatic merging.
- Backoff is in memory. Summary calculations and snapshot transfer currently read full result sets. Account removal keeps purchases. Household changes require unloading account entries first.
- Later phases extend the read layer and UI. See the current implementation and remaining limits above.
