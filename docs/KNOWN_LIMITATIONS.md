# Known limitations

See [retailer acceptance](RETAILER_UPGRADE.md) for the 2026-12-14 development branch.

## Revision 14 mobile sources

- New app evidence comes from the owner's summary. No captures were imported. Installed operation names, action payloads and parser variants need validation with authorized accounts or sanitized schema samples.
- Action uses the captured persisted GET contracts for receipts, catalog and weekly promotions. A changed operation hash can disable the corresponding request. Expiry or rejection requires login because the capture contains no refresh request. The account key derives from normalized login email.
- Żabka includes supplied read-only query documents and can parse explicitly scaled receipt totals. Live setup remains blocked on a provider-supported independent identity, App Check and separate partner authorization. The fiscal line amount scale is unverified. No activation mutation is available.
- dm can persist and rotate a bearer refresh token issued by the Polish web client. The captured Polish nextaccount flow issued no refresh token, and the standalone Browser Companion closes its temporary browser session. Mobile attestation, token binding and coupon listing remain unverified for the independent client.
- Lidl reward discovery needs an explicit userId or lotteryId from the authorized response. A lottery ID can also be supplied to the status action. Availability, final reward schema and durable uniqueness of IDs need acceptance. Unknown fields can block legitimate free rewards. Shake confirmation requires a corresponding personal offer. Indeterminate actions stay pending. No forced retry or status-to-success guess. Reused identifiers can suppress a later reward.
- Rossmann uses its existing primary session only, with an account-derived client identifier. No role for the observed external JWT has been established. The product lookup can fail independently. Biedronka v8 archival coverage and document availability remain account-specific. Current polling does not scan the archive. Run explicit mobile backfill periodically.
- Historical page counts reflect processing progress. Overlap across resumed pages can affect the count. Receipt identity and totals remain account-scoped. Backup restoration cannot recover provider mutations after the snapshot. See the [upgrade procedure](RETAILER_UPGRADE.md).

## Existing limitations

- Retailer authentication, current price/search/stock response fields, history coverage, source document availability and coupon effects need authorized live verification. Current lookup is available for Biedronka. Unrecognized or missing price and availability fields remain unknown. Kaufland coupon listing and activation are unsupported.
- Lidl HTML viewing and downloading retain passive structure and remove source styling, scripts, attributes and embedded content. Embedded PDF viewing uses raster output and original download is explicit. Biedronka PDF responses were observed in Local Lab. Content extraction and conditional dm downloads still require acceptance. Stored explicit base64 PDF fields are supported. Structured receipts are labeled reconstructions.
- Rank evidence is advisory. Future split assignment moves all historical matches for the selected retailer codes. Codes shared across different mappings require line-level corrections. Reordered matching lines preserve their IDs when identity is recognizable. Lines with ambiguous labels or changed source identity may require manual review.
- Shrinkflation uses administrator-verified package sizes for retailer products and comparable effective receipt prices. Candidate replacements require matching canonical assignment and source label/brand. Only administrator confirmation establishes that a smaller SKU replaced an older one. The current model needs distinct product codes to compare package sizes over time.
- Notification digests group eligible notices hourly and retain their queue across restart. Direct delivery suppresses messages during quiet hours or snooze. Native notification sends use at-most-once claims, so an interrupted or failed delivery can be missed. Home Assistant automations can also subscribe to `basketiq_notification`.
- External To-do writes need reliable IDs and a provider-visible description. Home Assistant's add service does not return the new ID. BasketIQ confirms it by reading a unique marker. An ambiguous write remains pending confirmation and blocks further automatic additions to that destination. A provider with missing markers or unreliable IDs requires manual management. A purchasing group whose products resolve to different lists uses the default list. Add and purchase-completion opt-ins are independent.
- Predictions estimate replenishment from purchase history and entered stock. Seasonal candidates require repeated evidence and fall back to the median interval. Historical price and prediction reads are capped at 20,000 observations per query. Shorter periods are needed for larger histories.
- AI Task is optional. Queued rows retain progress across restart and use one provider request per scheduler tick. Cancelled in-flight output is discarded when it returns. Individual fallback is used after unsupported or incomplete batch responses. Image drafts and provider-specific acceptance require a compatible live AI Task entity.

- The reported live Biedronka failure has not been reproduced. When it recurs, download diagnostics from that account. The synchronization report contains sanitized exception codes, HTTP status, stages, timings and retry deadlines. Enable DEBUG for `custom_components.basketiq.core.sync` to see stage timing in the logs.

## Visual review

- Synthetic browser fixtures exercise the bundle outside the live Home Assistant shell. Verify the actual host theme, timezone, sidebar, external list providers, AI output and activation on authorized accounts.
- The panel does not automatically request remote purchase images. Action catalog image links require an explicit click and an HTTPS Action domain. Coupon descriptions depend on the listing or details returned by each retailer.
- Product rankings group matching retailer labels and identifiers within a currency. Historical charts use up to 30 observations per series. Only comparable quantities with a known effective amount are charted. The catalog selector retains its existing 500-product limit. Period comparisons are limited to one year.
- AI output depends on the selected provider. Existing catalog names are matched locally and manual approval is still required. Existing user-supplied names and ambiguous legacy records remain unchanged.

## v0.3.3 acceptance

Use the owner reference counts for comparison only. Biedronka 43, Lidl 750, Kaufland 251, Rossmann 165, dm 7, Action 34 and Żabka 221 total 1471. The sync diagnostic reports local unique receipts, receipts without details and duplicates observed during a scan. Duplicate counts are observational across checkpoint restarts. A completed stream describes the supported endpoint window.

Lidl's full 750-receipt reference came from the web portal. Mobile history remains bounded to documented offsets. The optional saved portal session requires a receipt ID and total matching the existing account. It can resume a checkpoint while the portal accepts the session. The portal must issue a new session after expiry. Coverage against the owner counts requires an authorized live run.
