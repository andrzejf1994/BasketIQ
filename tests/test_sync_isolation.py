"""Synchronization regression tests with synthetic retailer replies."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.basketiq.core.sync import Sync
from custom_components.basketiq.core.sync_errors import SyncBlocked
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.store import Store, uid
from custom_components.basketiq.diagnostics import async_get_config_entry_diagnostics
from custom_components.basketiq.retailers.adapters import Biedronka
from custom_components.basketiq.retailers.biedronka.api import BiedronkaApi
from custom_components.basketiq.retailers.biedronka.exceptions import BiedronkaError
from custom_components.basketiq.retailers.transport import RateLimited, check_rate

pytestmark = pytest.mark.asyncio


def fake_api():
    api = AsyncMock()
    api.users_me.return_value = {"card_number": "private-card-id"}
    api.transactions.return_value = {
        "transactions": [{"id": "test", "total_price": "1.25"}]
    }
    api.transaction_details.return_value = {
        "items": [{"name": "Tea", "total_price": "1.25"}]
    }
    api.wallets.return_value = []
    api.loyalty_actions.return_value = []
    api.coupons.return_value = {
        "coupons": [{"number": "voucher-test", "status": "READY_TO_USE"}]
    }
    api.dashboard.return_value = []
    return api


async def test_partial_optional_failure_keeps_receipts_and_prior_coupons(
    tmp_path, caplog
):
    db = await Store.open({"engine": "sqlite"}, tmp_path / "basket.db")
    try:
        caplog.set_level("DEBUG", logger="custom_components.basketiq.core.sync")
        api = fake_api()
        key = uid("biedronka", "private-card-id")
        await db.account(key, "biedronka", "Account", None)
        sync = Sync(db, key, "biedronka", Biedronka(api), MagicMock())
        first = await sync.sync()
        assert first["status"] == "success"
        prior = first["features"]["coupons"]["last_success"]

        api.transactions.return_value = {
            "transactions": [{"id": "test-2", "total_price": "1.25"}]
        }
        api.coupons.return_value = {"coupons": []}
        api.dashboard.return_value = [
            {"type": "CAROUSELS", "param": "private-campaign"}
        ]
        api.carousel.side_effect = BiedronkaError(
            "private-payload Authorization=Bearer never-log", status=503
        )
        api.wallets.return_value = {"unexpected": "private-payload"}

        report = await sync.sync()
        assert report["status"] == "partial"
        assert report["features"]["receipts"]["status"] == "success"
        assert report["features"]["loyalty"]["status"] == "parsing_failure"
        assert report["features"]["coupons"]["last_success"] == prior
        assert report["errors"]["coupons"]["http_status"] == 503
        assert report["retry_deadline"] is None
        assert len(await db.receipts(key)) == 2
        assert (await db.coupons(key))[0]["status"] == "active"
        assert (await db.list_rows(s.state, key))[0]["success"] == report["features"][
            "receipts"
        ]["last_success"]
        entry = SimpleNamespace(
            unique_id=key,
            data={"retailer": "biedronka", "token": "never-log"},
            options={},
            version=1,
            state=SimpleNamespace(value="loaded"),
        )
        hass = SimpleNamespace(
            data={"basketiq": {"accounts": {key: SimpleNamespace(sync=sync)}}}
        )
        diagnostic = await async_get_config_entry_diagnostics(hass, entry)
        for private in (
            "private-payload",
            "private-campaign",
            "private-card-id",
            "never-log",
            "Authorization",
        ):
            assert private not in caplog.text and private not in str(diagnostic)
        assert "stage=receipts outcome=ok" in caplog.text
        assert "stage=coupons category=api_failure" in caplog.text
    finally:
        await db.close()


async def test_retry_after_and_internal_backoff_are_distinct(tmp_path):
    db = await Store.open({"engine": "sqlite"}, tmp_path / "basket.db")
    try:
        api = fake_api()
        key = uid("biedronka", "private-card-id")
        await db.account(key, "biedronka", "Account", None)
        sync = Sync(db, key, "biedronka", Biedronka(api), MagicMock())
        api.transactions.side_effect = RateLimited(120, status=503)
        report = await sync.sync()
        assert report["status"] == "rate_limited"
        assert report["errors"]["receipts"]["http_status"] == 503
        assert api.coupons.await_count == 0
        reopened = Sync(db, key, "biedronka", Biedronka(api), MagicMock())
        with pytest.raises(SyncBlocked, match="Retailer rate limit") as blocked:
            await reopened.sync()
        assert 115 <= blocked.value.seconds <= 120 and api.transactions.await_count == 1

        reopened.retry = datetime.now(UTC) - timedelta(seconds=1)
        api.transactions.side_effect = BiedronkaError("http_503", status=503)
        report = await reopened.sync()
        assert report["errors"]["receipts"]["category"] == "api_failure"
        with pytest.raises(SyncBlocked, match="cooldown after an error") as blocked:
            await reopened.sync()
        assert 25 <= blocked.value.seconds <= 30
        assert api.transactions.await_count == 2
    finally:
        await db.close()


async def test_biedronka_pagination_amounts_and_content_type():
    api = fake_api()
    adapter = Biedronka(api)
    api.transactions.return_value = {
        "transactions": [],
        "next_page": 4,
        "page_count": 5,
    }
    assert await adapter.page(0) == ([], 4)
    api.transactions.assert_awaited_once_with(1)
    with pytest.raises(ValueError, match="partial_history"):
        await adapter.page(4)
    api.transactions.assert_awaited_with(4)
    api.transactions.return_value = {
        "transactions": [],
        "next_page": None,
        "page_count": 5,
    }
    assert await adapter.page(5) == ([], None)
    api.transaction_details.return_value = {
        "items": [{"name": "Tea", "unit_price": "1.25", "total_price": "2.50"}],
        "total_price": "2.50",
        "store_name": "Test store",
        "date": "2026-01-01",
    }
    receipt = await adapter.detail({"id": "one"})
    assert (receipt.total, receipt.items[0].price, receipt.items[0].total) == (
        250,
        125,
        250,
    )
    assert receipt.store == "Test store" and receipt.purchased == "2026-01-01"
    api.e_receipt.return_value = {
        "lines": [
            {"sellLine": {"name": "Tea", "unit": "szt", "price": 125, "total": 250}},
            {"discountLine": {"value": 20, "isPercent": True}},
            {"discountSummary": {"discounts": 50}},
            {
                "sumInCurrency": {
                    "fiscalTotal": 200,
                    "totalWithPacks": 200,
                    "currency": "PLN",
                }
            },
        ]
    }
    receipt = await adapter.detail({"id": "two", "is_e_receipt_available": True})
    assert (
        receipt.total == 200
        and receipt.savings == 50
        and receipt.items[0].unit == "szt"
    )
    assert receipt.adjustments == [("discount", None, 50)]

    session = MagicMock()
    response = session.request.return_value.__aenter__.return_value
    response.status = 200
    response.content_type = "text/plain"

    async def content(size):
        yield b'{"total_price": 1.25}'

    response.content.iter_chunked = content
    client = BiedronkaApi(session, "fake", "fake")
    client.ensure_fresh_token = AsyncMock()
    assert await client.transactions() == {"total_price": "1.25"}
    check_rate(SimpleNamespace(status=503, headers={}))
    with pytest.raises(RateLimited, match="120"):
        check_rate(SimpleNamespace(status=503, headers={"Retry-After": "120"}))
