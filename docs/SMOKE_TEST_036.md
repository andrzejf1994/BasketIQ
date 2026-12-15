# BasketIQ v0.3.6 and v0.3.7.x owner smoke test

Use an isolated Home Assistant Core 2026.12.2 test instance with a backup or copy
of the v0.3.5 database. Start with automatic coupon activation disabled. After
upgrading, compare unique receipt IDs by account and confirm that history and
repair emit no historical receipt events. Check a previously mapped and
excluded item, account settings, category assignments and cached spend
totals after restarting Home Assistant.

The minima below use the owner reference histories and strict coverage greater
than 95%. Compare coverage against the corresponding reference snapshot. New
purchases can increase the on-screen totals.

| Retailer | Reference / minimum | What to check |
| --- | ---: | --- |
| Lidl Plus | 750 / 713 | Run native history and open old summary-only receipts. Check weighted lines, a repeated real product, the item discount, both signs of packaging balance and a return. Re-run history and repair and compare IDs, mappings and event counts. |
| dm | 7 / 7 | In v0.3.7, sign in, wait for My Purchases to load in Companion, then return to BasketIQ and submit. For v0.3.6, v0.3.7.1 or if v0.3.7 capture is still pending, append `#basketiq-sso-capture` to the URL in the same Companion tab and submit again. Refresh after three minutes and again after restarting HA. Check that the same receipt IDs load without a new prompt. |
| Action | 34 / 33 | Run history, check 34 unique IDs across the three observed pages and open a receipt detail. Check catalog search and weekly offers. During a transient outage, verify cached totals and the failed stage/status. Once recovered, verify resume. Genuine auth denial should start reauthentication. |
| Biedronka | 43 / 41 | Refresh recent and archived history. Open a receipt and check its saved document, loyalty status and coupon listing. |
| Kaufland | 251 / 239 | Refresh history, open an older receipt and verify item totals and account isolation. |
| Rossmann | 165 / 157 | Refresh recent and older history, check the loyalty card and list offers. |

Check the coupon policy with existing fixtures or known free offers. Automatic
activation requires opt-in and verified free eligibility. Leave any paid,
points-based or uncertain offer untouched.

## Live validation limits

- Polish Lidl native offsets 0 through 5 are verified in the Local Lab. The
  API's boundary response at offset 6 is uncharacterized. Some old entries only
  have summary data. If a repair would remove a separately mapped or excluded
  item, it preserves that receipt and reports a source conflict.
- Browser Companion returns cookie values without expiry metadata. The dm SSO
  proof resumed after roughly one hour. Automatic capture on the My Purchases
  page and longer SSO sessions still need testing on the owner's HA environment.
- Action has no verified refresh mechanism. The original sanitized HA log lacks
  the gateway error envelope, so the upstream cause of those responses remains
  unconfirmed. The revised diagnostics capture the status and a safe category
  for the owner run.

## Development validation

Run from the repository root with Python 3.14.2+ and Node.js 24.

```sh
uv sync --python 3.14
uv run python -m pytest -q
uv run ruff check custom_components tests
uv run ruff format --check custom_components tests
uv run mypy
npm ci --prefix frontend
npm run build --prefix frontend
git diff --exit-code -- custom_components/basketiq/frontend
CHROMIUM=chromium npm test --prefix frontend
docker run --rm -v "$PWD":/github/workspace:ro ghcr.io/home-assistant/hassfest
```

The Python suite passed 136 tests on Core 2026.12.2, with five skips in the
default run. The dedicated 20-case v0.3.6 regression suite passed. The pinned
frontend build matched the checked-in assets, and the Chromium smoke test
passed. Ruff, mypy and Hassfest passed.

The disposable database tests also passed when run individually for PostgreSQL,
MySQL and MariaDB. Select the corresponding service from `tests/compose.yaml`
and set `TEST_DATABASES` to `postgresql`, `mysql` or `mariadb` when running
`uv run python -m pytest -q tests/test_storage.py`.
