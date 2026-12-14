# Development status · 2026-12-14

The [retailer branch](RETAILER_UPGRADE.md) supersedes the older retailer and validation notes below. Revision 14 on `dev/retailer-sources-dm` extends 3e292e0. It is pending owner acceptance. No release is authorized.

## Current candidate

* Implemented and exercised offline — overlapping current and archived Biedronka history, original reuse, v8 compatibility, summary and budget handling, Action receipt pagination, separate catalog observations, persistent reward requests, duplicate suppression, delayed confirmation, point-cost rejection and account controls.
* Requiring independent acceptance — Biedronka v8 and archived documents, Action sign-in and GraphQL response shapes, Lidl promotion and reward fields, Rossmann coupon products and application token roles. The accepted Biedronka MIT implementation remains the mobile baseline.
* Blocked — Żabka production login and receipt partner authorization, independent dm mobile credentials, Action refresh and the Rossmann external JWT type. No inferred mutation amounts, mobile client keys or replay mechanisms are provided.
* Owner Lab evidence from earlier work covers Biedronka credential rotation, Rossmann JWT replacement across restart and dm web sign-in and history. The owner observed Lidl mobile authorization but forced renewal failed. See the [acceptance commands and validation record](RETAILER_UPGRADE.md) for what this branch actually exercised.

## Previous baseline · 2026-12-13

v0.2.3 introduced the synchronization hotfix. Its synchronization checks passed on GitHub, including Hassfest and configured HACS checks. The reported retailer-side Biedronka failure still needs an authorized reproduction.

## v0.3.0 visual review

The `frontend-redesign` branch contains the new seven-section panel and compiled assets. Local synthetic tests cover Polish default migration, mapped search, receipt reconciliation and price history, HA WebSocket reads, theme switching and browser navigation. Live Home Assistant review and retailer checks remain pending. Approved for publication as a GitHub pre-release.

## Functional acceptance build

- Receipts support passive Lidl HTML layouts, embedded PDF raster previews and explicit downloads. Structured data appears as a reconstruction. The build includes the browser worker.
- Product ranking reports deterministic evidence. Product splits preserve source receipts, update historical reads, record impact and support operation-level undo. Receipt refresh reuses recognizable line IDs across source reorderings.
- The panel exposes store-specific Biedronka current-price lookup separately from receipt observations. Verified package inputs can produce suspected shrinkflation and allow administrator confirmation of a size reduction. The notification panel configures all 15 trigger kinds, recipients, scripts, thresholds, grouping, quiet hours, snoozing and cooldown.
- The shopping panel supports native Home Assistant external To-do destinations, alongside the owned list. Separate opt-ins control auto-addition and completion. Persistent write claims and item IDs support reconciliation and preserve unrelated items. Recurrence considers seasonality when prior years agree.
- The AI Task queue persists progress and retries. It reuses cached results, validates rows individually, falls back to individual calls and leaves approved mappings untouched.

| Current development check | Result |
| --- | --- |
| Backend | 50 passed, 3 external cases skipped by default, 12 warnings. The external cases passed individually. |
| Frontend | TypeScript, Vite and Chromium passed. Synthetic screenshots cover nine views at 390, 768 and 1440 px in light and dark themes. |
| Static analysis | Ruff check and formatting, configured mypy (two files), Git whitespace checks passed. |
| Integration validation | Local Marketplace parser passed. Hassfest and configured HACS passed for v0.2.3. No redesign release qualification. |
| Portable storage | Revision 12 passed on SQLite, PostgreSQL 17, MariaDB 11 and MySQL 8.4 including the new product query. The MySQL retry used the same image filesystem flattened to fit Docker storage. |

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
