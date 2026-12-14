# BasketIQ — sanitized evidence pack for Codex

Read this file first. The evidence comes from the eight supplied mitmproxy captures and the Home Assistant 0.3.1 log. No requests were replayed. No live credentials are included. The files are offline evidence, not executable authentication recipes.

## Priority for v0.3.2
1. Read `action/request_contracts.json` and `ha_runtime.json`. Action GET requests encode extensions, operationName and (only when present) variables as query parameters. Compare the exact observed non-secret headers, API version, preflight flag, method and persisted query identifiers to the implementation. Weekly promotions were observed without Authorization; receipt listing/details had Authorization. The capture does not prove which headers are mandatory or the cause of HTTP 400. Login succeeds in app; renewal was not captured.
2. Fix HA shared-session ownership and erroneous success reporting.
3. Biedronka: use separate recent and archived v8 streams (6 and 37 observed); preserve logical receipt identity. Inspect document availability separately.
4. Lidl/Rossmann: use captured coupon/reward response schemas, preserve free-only eligibility and asynchronous confirmation.
5. dm/Żabka: official-app auth evidence does not establish independent-client authorization. dm user refresh credential issued, but attestation and DPoP requirements remain; Żabka App Check and partner authorization remain unresolved. Do not copy protected client keys or bypass controls.
6. Use `acceptance_counts.json` as owner reference, never a hardcoded pagination stop.

## Files
- `<retailer>/api_schema.json`: selected request/response field paths and observed JSON types, status counts, header/parameter names; values are omitted. Arrays are sampled up to 100 entries per response and depth/field counts are bounded; absence from schema does not prove absence from API. Non-JSON bodies are not exported.
- `action/request_contracts.json`: observed transport contracts and public persisted query identifiers, safe header values, and pagination observations. Feature flag header values and authorization are intentionally omitted.
- `zabka/graphql/`: selected read-only GraphQL documents passing strict literal-free filter. No variables containing account data, keys or tokens. These are operation documents, not permission to access the API.
- `fixtures/`: synthetic examples (not actual receipts or complete provider responses).
- `capture_coverage.json`: flow recovery and selection counts. dm capture is malformed; recovery attempts are not a count of lost flows.
- `ha_runtime.json`: only structured BasketIQ error and stage information.

## Safety and scope
No raw HAR, flow files, fiscal PDFs, actual receipt rows, cookies, passwords, phone numbers, access/refresh tokens, App Check proofs, personal identifiers or unrelated HA activity are included. Schema keys are constrained; dynamic keys are replaced. No automatic money or loyalty-point spending; unknown cost blocks activation. No live validation or independent security audit has been performed. Preserve existing database records and mappings.

## Suggested short instruction
Use this folder as supplementary evidence for the v0.3.2 fix prompt. Read only the relevant retailer files; do not scan unrelated files. Fix confirmed defects first, enable supported functionality, keep genuine authorization blockers explicit. Run focused regression tests only. Do not attempt live login in the cloud.
