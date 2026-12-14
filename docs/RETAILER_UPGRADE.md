# Retailer branch acceptance • 2026-12-14

This development branch starts at 558505c. No release version or production database was changed. Use the complete branch integration folder on isolated Core 2026.12.2 with Python 3.14.2 or newer. The existing published package does not contain these changes.

## Safe upgrade and recovery

1. Stop the test instance. Keep a consistent database backup and a matching HA config backup, including the config entries. Store exports privately. They can contain purchase details and documents. Use synthetic data for automated tests.
2. Install the entire integration including the compiled panel and PDF worker. Start the isolated instance. Verify [revision 13](DATABASE_SCHEMA.md), account titles, totals by currency, mappings, exclusions, categories, budgets, shopping state, notification rules and coupon history. Older snapshots restore into an empty current database. Interrupted migration can be retried on the same build. Rollback requires the old code and its matching backup.
3. Check current sync before running backfill. The account lock serializes requests. A pending manual history job cannot run simultaneously with a poll. Cooldowns apply to the affected provider. In Settings → Accounts choose Mobile backfill for a connected account. The existing historical service also works. Pause and repeat the same operation to resume. A page interrupted before its checkpoint may be replayed. Saved IDs are upserted. A completed explicit job can be run again. No ordinary startup repair is scheduled.
4. For Lidl, first run Repair Lidl receipts in Settings → Accounts. It reads stored sanitized detail, skips already processed parser versions and reuses stable line IDs. Unresolvable item assignments or exclusions roll back the receipt. Investigate source conflicts before continuing. Missing or redacted originals require another download. Confirm five lines, gross 4555, discount 420, paid 4135, zero difference in the synthetic case. Reopen price charts and check mapping overrides. A second repair should make no further line changes. Verify no receipt, shopping, notification, activation or AI actions during maintenance.
5. For Polish Lidl or Biedronka, use the account's HA Reconfigure → Import from web portal. Sign in normally in a private browser, use a secure connection to HA, confirm the account, and supply only the Cookie header value for the corresponding portal in the password field. Treat it as a password. Never send it in chat, logs, service calls or reports. It stays in memory during the operation. Close or sign out of the web session afterwards. Reauthorize and repeat to continue. Do not reconnect mobile for an expired web session. Biedronka requires a stored mobile overlap with matching fiscal data. Select a range including that overlap. Without it import stops. For Lidl, the administrator's confirmation is the association check. Exact IDs are used within that account. Test for differing mobile and portal IDs before relying on combined spending. A conflicting total is flagged. Date and amount never identify a purchase.
6. For dm choose Add account → dm and complete interactive login in Browser Companion. Reconfigure → Sign in again triggers another import after expiration. No scheduled login or silent refresh is attempted. Check the history flags, then compare receipt IDs, currencies, receipt PAYBACK points and reported savings. Confirm that missing quantities remain blank, no catalog price appears as paid and after three distinct dates an assigned purchase group can show a date-only estimate. No stock or To-do quantities are generated from these estimates.
7. Test restart, expired session, interruption and replay on the test instance. Compare counts and amounts per source before approving deployment. Keep automatic coupon operations disabled during acceptance.

## Evidence and limits

| Capability | Evidence and outstanding acceptance |
| --- | --- |
| Rossmann | Lab verified direct sign-in, restart renewal, increasing prefixes and date slices. Offline tests cover interrupted backfill, filtered anchors, ties, legacy cursor reset and over 15 purchases. A full page uses a one-record lookahead to check for a split timestamp. An uncertain anchor stops advancement. The returned history has no verified lifetime guarantee. |
| Lidl | Lab verified browser list and sampled detail, one Companion exchange and a failed forced refresh. Regression tests cover the paired parser, placeholder zero, summary budget, repeated pages, redaction and silent repair. v3 offset 0 is current and 0–1 are history. The reason for HTTP 400, additional offsets, v2, mobile renewal, identity, clock offset and HTML retention require live evidence. Web offers are read-only and kept separate from mobile offers. |
| Biedronka | Accepted MIT client behavior and owner Lab overlap. Regression tests cover 43 plus six yielding 43, missing JSON despite the electronic flag, actual payments, packaging, returns, wallet isolation, version upgrade, and the synthetic page-zero alias. Confirm personalized offers, manual code, opening hours, inbox, nearby stock and any opt-in shake separately. Wallet history remains a limited movement feed. 503 does not remove previously saved moves. |
| dm | Lab verified seven MARKET eBons and Polish endpoints. Synthetic tests reproduce counts and amount sums, unknown quantities, batched enrichment and date-only prediction. Live acceptance must confirm the customer claim, callback, tile envelopes, market IDs, token lifetime and multi-page continuation. Online orders are summary-only. Catalog metadata is best effort, capped at 100 distinct uncached DANs per history page in batches of 20, cached during the session. Current observations are stored separately. |
| Documents | Web responses are bounded to 2 MB. PDF import requires a PDF header, EOF and readable page structure of at most 20 pages. Biedronka fallback recognizes only explicit text equations and marks candidates. No OCR. dm only requests a declared PDF and retains extracted text without mapping it to DAN by position. Polish PDF extraction is unverified. Fiscal components without known monetary semantics stay in the private original. Packaging is the signed net difference between paid-with-packs and fiscal total. Individual payments, tax rounding and all adjustment subtypes have not been independently validated. |
| Deferred | No automatic web renewal, Lidl web activation, dm coupon, mobile-token, reward wallet or alternative PDF mechanisms, Kaufland coupon changes, Żabka, Action or Carrefour adapters. See [evidence](RETAILER_API_ANALYSIS.md) and [backlog](TECHNICAL_BACKLOG.md). |

The account and receipt views report separate source progress and data availability. Sync success means a requested pass finished. It does not certify complete account history or a complete set of documents. The manual portal flow requires a configured account. There is no standalone web-only setup. Current analytics are read from normalized receipt rows. Source snapshots retain complementary fields and a conflict indicator, not all prior versions of every remote response.

## Validation record

All data was synthetic. No live retailer credentials, production instance, real database, remote HACS catalog, release workflow or owner acceptance was used.

| Command from the repository root | Result |
| --- | --- |
| `uv sync --python 3.14` | Python 3.14.10, Core 2026.12.2, pypdf 7.4.0 |
| `uv run python -m pytest -q` | 69 passed, 3 external cases skipped by default, 12 dependency warnings. Includes isolated HA lifecycle, Marketplace manifest, SQLite clean install, snapshot restore, populated upgrades and synthetic source tests. |
| `uv run ruff check custom_components tests` and `uv run ruff format --check custom_components tests` | Passed, 76 files formatted |
| `uv run mypy` | Passed for the two files configured in pyproject.toml. No claim of full-tree type coverage. |
| `npm ci --prefix frontend`, `npm run build --prefix frontend`, `CHROMIUM=chromium npm test --prefix frontend` | Install, TypeScript, Vite and one headless browser test passed. Mobile viewport, both languages, themes, sandboxed HTML and PDF preview exercised. npm reported an esbuild install-script policy warning. |
| `docker run --rm -v "$PWD":/github/workspace:ro ghcr.io/home-assistant/hassfest` | One integration, zero invalid after correcting coordinate selector step. The remote HACS action was not run. |
| `git diff --check` | Passed |

The first combined Compose pull ran out of Docker layer space. Sequential runs succeeded. Each test invocation below passed SQLite and its selected external case with the two other engines skipped. These runs exercise the populated 12→13 migration, repeated migrate, mapping retention and cross-engine snapshot restore. They do not simulate abrupt database process death or all retailer workflows on each dialect.

```sh
docker compose -f tests/compose.yaml up -d --wait maria
TEST_DATABASES=mariadb uv run python -m pytest -q tests/test_storage.py
docker compose -f tests/compose.yaml down -v
docker compose -f tests/compose.yaml up -d --wait postgres
TEST_DATABASES=postgresql uv run python -m pytest -q tests/test_storage.py
docker compose -f tests/compose.yaml down -v
docker compose -f tests/compose.yaml up -d --wait mysql
TEST_DATABASES=mysql uv run python -m pytest -q tests/test_storage.py
docker compose -f tests/compose.yaml down -v
```

Python warnings came from Home Assistant's aiohttp application inheritance and AppKey/RequestKey usage and backoff's deprecated asyncio.iscoroutinefunction. The Chromium fixture runs outside the HA shell. Live phone layout, auth challenges, real document parsing, history depth, sign-in expiration and provider rate limits remain owner acceptance items.
