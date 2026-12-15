# Changelog

## v0.3.7.1 pre-release

- dm sign-in now uses standard Home Assistant forms to show the Browser
  Companion link, capture instructions and pending status.
- Browser Companion waits for the verified same-tab capture fragment after
  dm sign-in. This avoids starting cookie capture during the initial My
  Purchases load. Saved dm sessions still renew access tokens silently.

## v0.3.7 pre-release

- The dm sign-in form shows the Browser Companion link and capture instructions
  during setup and reauthentication. It reports pending capture while keeping
  the browser session open.
- Browser Companion can capture the dm session when My Purchases loads. The
  same-tab address fragment remains available as a fallback. Automatic capture
  still needs a live dm test.

## v0.3.6 pre-release

- Lidl Plus scans all six verified native Polish receipt windows and deduplicates
  overlapping IDs. The receipt parser pairs adjacent HTML rows in either order,
  preserves printed weighted totals, and accounts for explicit item discounts,
  signed packaging balances and returns.
- BasketIQ reparses stored Lidl receipt detail once per parser revision. It uses
  the existing database schema and keeps receipt IDs and protected item
  mappings. Repairs and history imports are silent. Summary-only purchases
  still count toward spending.
- dm renews web access with the verified Browser Companion session. Sign in
  once on My Purchases, then append `#basketiq-sso-capture` in the same tab.
  Home Assistant requests reauthentication when the saved SSO session expires.
- Action reports the actual HTTP status and separates authorization failures
  from application and transport errors. History resumes from the failed page,
  and cached spending remains available.

See the [owner smoke test](docs/SMOKE_TEST_036.md) for live acceptance and remaining limits.

## v0.3.5 pre-release

- Configure an existing account or the Household from Home Assistant's native options. Account reauthentication includes dm. Lidl portal authorization has its own repair and keeps mobile receipts available.
- Action reports sanitized GraphQL failures and restarts rejected historical cursors once. Existing pacing and retry checkpoints remain in use.
- Żabka adds SMS verification and renewable Firebase, App Check and partner sessions behind a retailer-authorized provider. Live sign-in requires Żabka to approve a Super Account client, a Firebase app and attestation provider, and an e-receipt partner. No provider registration or verified activation mutation was supplied. Coupon activation remains disabled.
- Schema 15 adds shared retailer-name assignments, conflict evidence, searchable category trees, undo and resumable local history classification. AI suggestions remain opt-in.
- The private seed is excluded. Back up the database, then place the authorized version 1 package at `/config/basketiq/basketiq_wydatkomierz_seed.zip` and restart Home Assistant. Remove the ZIP after successful import. In BasketIQ, open Mappings, expand product name mappings and run local reclassification. Refresh to see progress. Existing decisions and referenced legacy categories are retained.
- No live retailer acceptance or coverage measurements were performed.

## v0.3.4 pre-release

- Action records an entire page of summaries before reading details. Requests are paced, Retry-After survives restarts, and history resumes from the saved cursor without refetching unchanged details.
- Polish Lidl accounts can connect portal history through Browser Companion under Reconfigure → Import from web portal. Once verified against the existing account, the portal session is saved and older receipts import automatically.
- Report portal authorization and receipt counts separately from mobile history. Live historical coverage remains unverified.

## v0.3.3 pre-release

- Action follows receipt cursors on the first import and keeps catalog failures separate from receipt progress. Catalog and weekly promotions use the captured public request and response shapes.
- Lidl saves complete pages of summaries before reading optional details. A verified portal session can be remembered to resume history on the same account while the session is valid.
- dm renews and saves rotating bearer credentials when the Polish web client issues a refresh token. The captured Polish web login issued no refresh token. Coupon listing and purchase-free activation remain unverified.
- Żabka packages the supplied receipt, loyalty and deal queries. The independent app identity, partner authorization and free-coupon mutation still require provider support.
- Action's refresh operation remains unverified. Live retailer coverage was not measured.

## v0.3.2 pre-release

- Correct Action persisted GET encoding and preflight signaling. Preserve receipt summaries and report detail failures with sanitized HTTP status.
- Detach Kaufland's login session without closing Home Assistant's shared connector.
- Automatically resume mobile backfills, report stored receipt coverage and reject invalid continuation. Biedronka archive documents work independently of the web portal.
- Harden Rossmann JWT expiry and Lidl refresh handling. Preserve Rossmann coupon product associations.
- Action refresh, independent dm mobile renewal and coupons, and live Żabka authorization remain blocked. Lidl history beyond the documented mobile window uses the optional portal import.

## v0.3.1 pre-release

- Add Biedronka mobile archive backfill and Action receipt imports, catalog search and weekly promotions.
- Improve Lidl and Rossmann coupon checks and track pending Lidl reward confirmations.
- Upgrade to database revision 14. Live acceptance is pending. dm remains on demand and Żabka is available offline.

## v0.3.0 development pre-release

- Organize the Lit panel into seven bilingual sections with accessible local charts, responsive layouts, period filters and receipt drill-downs.
- Search original or mapped names, compare historical unit prices by retailer and inspect mappings from purchases. Keep live price checks separate.
- Present coupon eligibility, loyalty campaigns, shopping suggestions, native To-do items and per-account synchronization diagnostics in context.
- Seed Polish catalog and purchasing group names, migrate unchanged English defaults and request Polish classifications. Retain source labels and approved assignments.
- Enter budget, manual receipt and filter amounts in major currency units. Storage and import formats remain unchanged.

## v0.2.3 development pre-release

- Track receipt, coupon and loyalty synchronization independently. Preserve the last successful data and expose sanitized stage failures, HTTP status, timings and retry deadlines.
- Distinguish retailer Retry-After from internal cooldowns on manual refresh and prevent overlapping synchronization.
- Fix Biedronka response parsing, explicit next-page handling and receipt amount fallbacks. Verify optional wallet-history and carousel responses before committing their data.

The exact reported live Biedronka failure remains unconfirmed. This release adds diagnostics for the next authorized live check.

## v0.2.2 development pre-release

- Fix Home Assistant HTTP serialization for account setup and reconfiguration. Trim account names on submission and report invalid lengths in the form.
- Preserve the household device links through the supported device registry ID API.
- Load the household before retailer accounts at startup and preserve independent account reloads. The Supervisor discovery fix from v0.2.1 remains in place.

## v0.2.1 development pre-release

- Discover Browser Companion through Home Assistant's supported Supervisor client. Report discovery, startup and browser session failures separately and clean up cancelled sessions.
- Default new accounts and devices to the retailer name, with numbered defaults for multiple accounts. Existing names, identities and history are preserved.
- Include the older SQLite compatibility fix for catalog rule precedence.

Live retailer and provider verification is pending. See [known limitations](docs/KNOWN_LIMITATIONS.md).

## v0.2.0 development pre-release

- Home Assistant setup for the household and supported Biedronka, Lidl Plus, Rossmann and Kaufland account operations. Receipt, coupon, loyalty and activation capabilities depend on the retailer.
- Administrator panel in English and Polish with safe receipt viewing, local import, catalog mapping, ranked suggestions and audited splitting with undo.
- Currency-separated analytics, budgets, historical prices, shrinkflation evidence, store-specific Biedronka lookup and configurable notifications.
- Quantity-aware seasonal predictions, owned and external Home Assistant To-do lists, optional AI Task classification and administrator Assist tools.
- Revision 11 storage for SQLite, PostgreSQL, MariaDB and MySQL. The release includes the built panel, receipt PDF worker and local brand assets.

The [acceptance checklist](docs/ACCEPTANCE_CHECKLIST.md) covers the remaining user checks. Authorized retailer and provider verification is pending. See [known limitations](docs/KNOWN_LIMITATIONS.md).
