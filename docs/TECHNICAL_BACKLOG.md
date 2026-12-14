# Retailer implementation plan, 2026-12-14

## Earlier revision 13 plan

1. Extend schema revision 12 additively. Keep account hashes, logical keys, raw storage, nullable Product fields and manual catalog records. Store independent source evidence, conflicts, job state and catalog snapshots.
2. Replace Rossmann offsets, isolate Lidl current year, parse paired spans and expose allowlisted errors. Reuse Store transactions for silent repair.
3. Attach manual web history to existing accounts with identity checks. Bound requests and validate documents. Audit Biedronka mobile gaps against Przemko92.
4. Integrate Polish dm PKCE into config flow and Adapter. Keep occurrence-only data outside price and stock computations.
5. Surface dimensions and admin operations in the bilingual panel and validate with synthetic fixtures, HA and disposable databases.
6. Require owner acceptance for live continuation, account binding, PDF accuracy, clocks, token lifetimes and mobile 400/426/503 behavior. Defer Lidl web activation and renewal, dm mobile, rewards, coupons and alternative PDF access, Kaufland coupons, Żabka including żappsy, Action and Carrefour.

## Earlier acceptance backlog

* Compare the statement date, browser view and HA timezone on real Polish Lidl receipts. Verify mobile and web ID correspondence separately per account. Establish supported history depth and investigate the mobile HTTP 400 before expanding offsets.
* Confirm Biedronka multi-page numbering, wallet history availability, fallback document formats and account matching beyond the six observed overlaps. Collect synthetic examples for distinct pack movements, addLine, partial returns and mixed tender semantics before splitting net packaging into components.
* Confirm dm login claim shape, multiple populated pages, expiry mid-page, catalogs without product tiles and any Polish downloadable receipts. Test DAN-to-GTIN stability before expanding automatic matching. Research mobile authentication, PAYBACK and coupons only in a future authorized phase.
* Review portal connection usability, authentication longevity, secure renewal options, optional OCR and repair conflicts requiring administrator decisions. Keep current imports available during research.
* Preserve Żabka export schema evidence. No verified Żappka web API, Synerise access, Action or Carrefour endpoints were established.

## Revision 14 mobile expansion implementation sequence

1. Preserve revision 13 source keys. Prefer Biedronka v8 archive for historical jobs, retain v7 compatibility on established paths and reuse saved originals.
2. Add revision 14 for offer decisions and persistent actions. Route all mutation paths through one safety check and recover uncertain outcomes by reads only.
3. Keep dm nextaccount while independent attestation access is unavailable. Integrate Action persisted queries and a separate, connection-disabled Żabka adapter with injected versioned documents for offline tests.
4. Connect account controls, diagnostics, bilingual panel and read-only Local Lab. Run upgrade, security, financial, HA, browser and database checks before owner acceptance.

### Remaining acceptance tasks after mobile evidence

* Compare the independent v8 recent and archive ID union with existing Biedronka web receipt IDs. Record coverage and conflicts without IDs. Check PDF variants and EAN alignment.
* Obtain sanitized Action schema examples for product amounts, weekly sections, search ordering and a provider-supported refresh operation. Check persisted-query retirement and account stability.
* Confirm Lidl PL reward identity discovery and terminal states. Confirm which Rossmann endpoints require an external token and which type is authorized for independent clients.
* Establish an authorized independent client and supported attestation for dm and Żabka before any mobile sign-in experiment. Verify Żabka partner audience, actual GraphQL documents, amount scales and every point-cost field. Keep paid and ambiguous activation unavailable. Verify dm listing and renewal separately.
* Keep Kaufland coupon support and Carrefour deferred. Do not extend historical JWT parsing into the current Żabka receipt service.
