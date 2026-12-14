# Developing BasketIQ

Start with docs/HANDOFF.md. Use English for code and documentation. Update both en and pl translations with every user-facing change. Keep the integration self-contained under custom_components/basketiq. Preserve third-party attribution and inspect new upstream code before use.

For retailer API development, read the [evidence README](docs/research/retailer-api/2026-12-14/README.md) and consult the relevant files it lists before starting new API research.

Use Python 3.14.2+ and uv. Run from the repository root.

```sh
uv sync --python 3.14
uv run python -m pytest -q
uv run ruff check custom_components tests
uv run ruff format --check custom_components tests
uv run mypy
```

For external database tests, use disposable databases exclusively. Run `docker compose -f tests/compose.yaml up -d --wait`, then `TEST_DATABASES=postgresql,mariadb,mysql uv run python -m pytest -q tests/test_storage.py`. Remove only this disposable stack with `docker compose -f tests/compose.yaml down -v`. Run one service at a time on small machines.

Keep tokens in config entries. Serialize network operations per account. Use parameterized transactions, minor units, explicit unknowns and idempotent imports. Do not combine loyalty balances or different currencies. Do not expose raw receipts through entities. Test with synthetic payloads and an isolated HA config. Run the full suite before handoff and record skipped or live-only checks. Avoid production HA changes, release pushes and destructive Git commands.

The checked-in panel is built from `frontend/src.ts`. After panel changes run `npm ci --prefix frontend`, `npm run build --prefix frontend` and `npm test --prefix frontend`. Browser tests use an isolated headless Chromium process. Set `CHROMIUM` to the browser binary if needed. Keep the distributable bundle in `custom_components/basketiq/frontend`.
