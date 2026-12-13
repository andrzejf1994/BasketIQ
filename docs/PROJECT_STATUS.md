# Development status • 2026-12-13

The working tree extends the recovered phase 1–2 implementation. Production installation and live retailer calls remain pending.


## Phase 3–5 development build

The workspace started at `e3b1f32`. The phase 1–2 implementation was recovered by fast-forwarding to the upstream `basketiq/phases-1-2` branch at `2f1172c`. The current branch contains local phase 3–5 changes. The implementation is partial and is available for scoped functional acceptance.

- Phase 3 has an administrator panel with real receipt data, paginated filters, validated local JSON and CSV import, hierarchical categories, assignment approval and audit, mapping corrections, catalog packages and editable purpose rules.
- Phase 4 has currency-separated receipt and line aggregations, signed receipt reconciliation, exact largest-remainder discount allocation, historical unit prices, a weighted household index, scoped recurring budgets and native events for selected budget and mapping notifications.
- Phase 5 has quantity-aware recurrence, stored suggestions with feedback, the owned To-do list with opt-in automatic additions, manually verified coupon associations, optional AI Task classification and period explanations, and bounded Assist queries and a separate owned-list approval tool.

See [functional acceptance](ACCEPTANCE_CHECKLIST.md), [development test plan](TEST_PLAN.md) and [known limitations](KNOWN_LIMITATIONS.md). Retailer, AI-provider and user acceptance remain pending.


### Consolidated development validation

| Check | Result |
| --- | --- |
| Original baseline | 15 passed, 3 external cases skipped. |
| Current backend suite | 21 passed, 3 external cases skipped, 7 warnings. Includes isolated Core 2026.12.2 setup and unload. |
| Frontend | TypeScript/Vite production build and Chromium smoke test passed. The built panel is distributed with the integration. |
| Static analysis | Ruff check and format, configured mypy for two files, and Git whitespace checks passed. |
| Local integration validation | Official Hassfest reported 1 integration and 0 invalid. The Core Marketplace manifest parser passed as part of pytest. |
| SQLite, PostgreSQL 17 and MariaDB 11 | Current schema storage, catalog and finance cases passed. PostgreSQL used the official Alpine image after the default image hit the Docker disk limit. |
| MySQL 8.4 | Earlier expanded storage, catalog and finance cases passed. The current schema rerun hit the Docker disk limit during container creation. |
| GitHub/HACS and live acceptance | Pending. Final release qualification was not run. |

## Phase 1–2 handoff record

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
