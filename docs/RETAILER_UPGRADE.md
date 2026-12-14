# Retailer branch acceptance • 2026-12-14

This development branch starts at 558505c. No release version or production database was changed. Use the complete branch integration folder on isolated Core 2026.12.2 with Python 3.14.2 or newer. The existing published package does not contain these changes.

## Mobile acceptance for revision 14

Use the branch candidate based on `3e292e0`. Keep a private matching backup of HA entries and SQL data. A downgraded integration cannot safely read this schema. Restore both backups for rollback. Review pending actions in the provider app before allowing any automation after a restore.

1. With automatic actions disabled, confirm existing names, connection state and mobile current sync on a disposable installation. Reauthenticate only an affected source. A permanent credential rejection pauses scheduled reads for that account until login. Refresh rotation is serialized and HA entry updates keep the token pair together.
2. Run Biedronka mobile backfill first. The recent and archive streams have separate checkpoints and share account-scoped receipt IDs with existing web data. Compare the union and document coverage to web history. On the observed account the target was six recent plus 37 archived, with zero duplicates. Do not expect every account or later run to have these counts. Check interruption, restart and repeat. No history operation should emit a new purchase, activate anything or enqueue shopping or AI work. Use the portal only for additional evidence.
3. Repair old Lidl receipts once as described below. Check the PL promotion detail, channel, validity and selection fields. Read gift status and lottery status without opening anything. A missing authorized user or lottery ID is a capability gap. Keep manual portal import available for earlier purchases.
4. Sign in to Action via the email/password form only on an authorized test account. The password is discarded. Confirm recent receipts, then Mobile backfill, offsets, totals and overlapping refresh. Check regular and paid unit prices against the original. Check weekly offers, catalog timestamps and search under Settings → Accounts. Confirm a known expiry or server rejection requests another login. The stored refresh token has no supported exchange yet.
5. Exercise Rossmann JWT restart and product lookup, then dm on-demand import and expiry. Verify Kaufland still works unchanged. Selecting Żabka explains the authorization block before any phone or SMS request.
6. Only after separately authorizing a real action, test one verified free offer, then inspect the provider state and HA action history. Never use a paid, point-funded or unclear case for live testing. Test uncertain responses with the synthetic suite.

### Automation and admin actions

The account device holds the existing free coupon or Shakeomat switch, plus a separate Shakeomarka switch on Biedronka and independent gift and scratch switches on Polish Lidl accounts. All new switches default off. Existing account-specific choices remain. Household-wide defaults alone no longer authorize any account. Review each switch explicitly after upgrading.

`basketiq.gift_status` takes the account key. `basketiq.scratch_status` also accepts an optional lottery ID as `external`. Both perform reads. `basketiq.open_gift` and `basketiq.reveal_scratch` need an explicit eligible box or lottery ID. `basketiq.coupon_products` takes a Rossmann coupon ID. `basketiq.action_search` takes a search term. All use the account key and return responses. The panel and services share the account lock and action checks. Assist exposes saved status and weekly names to administrators and has no retailer mutation tool.

Coupon mutations require positive evidence of free activation and reject contradictory cost, lock and selection indicators. Automatic coupon actions also require a known validity window. Manual and bulk operations cannot bypass the policy. Żabka has no registered activation mutation, including for apparent zero cost. A positive point cost, missing price or an unknown cost schema is blocked. No generic action can buy a lottery entry, accept terms or choose among multiple gift boxes automatically. Scratch cards require explicit earned status. A new reward request is recorded before sending. Up to three status checks follow a submission. Later sync or manual checks only read the pending state. Confirmed transitions emit `basketiq_action_confirmed` once. A pending action can remain unresolved indefinitely. Never clear the ledger to retry it.

### Standalone Local Lab

Run from the repository root with the documented development environment. The default mode is offline. The following commands include **operator-only** live tests. The CLI makes no purchase, activation, reveal, opening or SMS request. Sign-in and explicitly requested credential rotation do contact the provider. Use a private interactive terminal, a fresh authorized session and no recording. Do not pass passwords, cookies or tokens on the command line. PKCE tests print a temporary authorization URL to the terminal and accept the full redirect without echo. Complete any normal provider verification yourself. Stop at a provider block. No login data goes into the JSON report or SQL.

```sh
uv run python -m custom_components.basketiq.lab biedronka --live --pages 10 --details 43 --refresh
uv run python -m custom_components.basketiq.lab action --live --pages 10 --details 34
uv run python -m custom_components.basketiq.lab lidl_plus --live --details 10 --refresh
uv run python -m custom_components.basketiq.lab lidl_plus --live --pending gift
uv run python -m custom_components.basketiq.lab lidl_plus --live --pending scratch
uv run python -m custom_components.basketiq.lab rossmann --live --pages 5 --details 5 --refresh
uv run python -m custom_components.basketiq.lab dm --live --wait-expiry --details 7
uv run python -m custom_components.basketiq.lab zabka
uv run python -m pytest -q tests/test_mobile.py tests/test_sources.py
```

Use pending checks only for an existing pending reference. The CLI checks a bounded sample per stream. Counts, overlap, terminal flags, document and reconciliation counts are reported without identifiers. The reference totals are comparisons only. `--refresh` runs after data reads. `reconstructed` means an in-memory client was recreated. A true restart requires the isolated HA test. The dm test uses web OAuth and demonstrates the local expiry guard. It cannot prove a mobile request works after expiry. Żabka runs an offline points matrix only. No claims are made about protected client authorization, unsupported refresh or unobserved coupon listing endpoints.

For local review of a **sanitized JSON envelope**, use `uv run python -m custom_components.basketiq.lab action --inspect < sanitized.json` or change the retailer argument. This offline mode accepts up to 2 MB, reports allowlisted field and operation names only and cannot replay a request. Do not provide mitmproxy captures, secrets, personal data or original fiscal files.

## Safe upgrade and recovery

1. Stop the test instance. Keep a consistent database backup and a matching HA config backup, including the config entries. Store exports privately. They can contain purchase details and documents. Use synthetic data for automated tests.
2. Install the entire integration including the compiled panel and PDF worker. Start the isolated instance. Verify [revision 14](DATABASE_SCHEMA.md), account titles, totals by currency, mappings, exclusions, categories, budgets, shopping state, notification rules and coupon history. Older snapshots restore into an empty current database. Interrupted migration can be retried on the same build. Rollback requires the old code and its matching backup.
3. Check current sync before running backfill. The account lock serializes requests. A pending manual history job cannot run simultaneously with a poll. Cooldowns apply to the affected provider. In Settings → Accounts choose Mobile backfill for a connected account. The existing historical service also works. Pause and repeat the same operation to resume. A page interrupted before its checkpoint may be replayed. Saved IDs are upserted. A completed explicit job can be run again. No ordinary startup repair is scheduled.
4. For Lidl, first run Repair Lidl receipts in Settings → Accounts. It reads stored sanitized detail, skips already processed parser versions and reuses stable line IDs. Unresolvable item assignments or exclusions roll back the receipt. Investigate source conflicts before continuing. Missing or redacted originals require another download. Confirm five lines, gross 4555, discount 420, paid 4135, zero difference in the synthetic case. Reopen price charts and check mapping overrides. A second repair should make no further line changes. Verify no receipt, shopping, notification, activation or AI actions during maintenance.
5. For optional complementary history on Polish Lidl or Biedronka, use the account's HA Reconfigure → Import from web portal. Sign in normally in a private browser, use a secure connection to HA, confirm the account, and supply only the Cookie header value for the corresponding portal in the password field. Treat it as a password. Never send it in chat, logs, service calls or reports. It stays in memory during the operation. Close or sign out of the web session afterwards. Reauthorize and repeat to continue. Do not reconnect mobile for an expired web session. Biedronka requires a stored mobile overlap with matching fiscal data. Select a range including that overlap. Without it import stops. For Lidl, the administrator's confirmation is the association check. Exact IDs are used within that account. Test for differing mobile and portal IDs before relying on combined spending. A conflicting total is flagged. Date and amount never identify a purchase.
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
| Deferred | No automatic web renewal, Lidl web activation, dm coupon, mobile-token, reward wallet or alternative PDF mechanisms, Kaufland coupon changes, live Żabka connection, Action refresh or Carrefour adapter. See [evidence](RETAILER_API_ANALYSIS.md) and [backlog](TECHNICAL_BACKLOG.md). |

The account and receipt views report separate source progress and data availability. Sync success means a requested pass finished. It does not certify complete account history or a complete set of documents. The manual portal flow requires a configured account. There is no standalone web-only setup. Current analytics are read from normalized receipt rows. Source snapshots retain complementary fields and a conflict indicator, not all prior versions of every remote response.

## Validation record

Revision 14 validation ran on this branch. The first mobile test run exposed an incorrectly shaped coupon fixture and a missing authorization check before attempting to open a partner request. Both were corrected. A later test import error was corrected before the final full run. The HA flow suite verifies an Action re-login clears the polling pause and Żabka stops before credential entry. Offline lab checks covered the point-cost matrix, dm capability summary and field-name filtering. No live command in the procedure above ran here.

All data was synthetic. No live retailer credentials, production instance, real database, remote HACS catalog, release workflow or owner acceptance was used.

| Command from the repository root | Result |
| --- | --- |
| `uv sync --python 3.14` | Python 3.14.10, Core 2026.12.2, pypdf 7.4.0 |
| `uv run python -m pytest -q` | 97 passed, 3 external cases skipped by default, 12 dependency warnings. Includes isolated HA lifecycle, Marketplace manifest, SQLite clean install, snapshot restore, populated upgrades and synthetic source tests. |
| `uv run ruff check custom_components tests` and `uv run ruff format --check custom_components tests` | Passed, 84 files formatted |
| `uv run mypy` | Passed for the 16 files configured with check_untyped_defs in pyproject.toml. No claim of full-tree type coverage. |
| `npm ci --prefix frontend`, `npm run build --prefix frontend`, `CHROMIUM=chromium npm test --prefix frontend` | Install, TypeScript, Vite and one headless browser test passed. Mobile viewport, both languages, themes, sandboxed HTML and PDF preview exercised. npm reported an esbuild install-script policy warning. |
| `docker run --rm -v "$PWD":/github/workspace:ro ghcr.io/home-assistant/hassfest` | One integration, zero invalid after correcting coordinate selector step. The remote HACS action was not run. |
| `git diff --check` | Passed |

The earlier combined Compose pull ran out of Docker layer space. Revision 14 used the same sequential approach successfully. Each test invocation below passed SQLite and its selected external case with the two other engines skipped. These runs exercise the populated 12→13→14 migrations, stale archive reset, durable pending state, repeated migrate, mapping retention and cross-engine snapshot restore. They do not simulate abrupt database process death or all retailer workflows on each dialect.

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
