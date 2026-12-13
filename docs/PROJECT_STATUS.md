# Development status • 2026-12-13

Local working tree based on e3b1f32. Phase 1–2 implementation is available for development testing. Production installation and live retailer calls remain pending.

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
- Future phases cover the advanced UI, product matching, analytics, budgets, predictions, To-do and AI.
