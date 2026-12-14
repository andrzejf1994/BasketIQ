from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.basketiq.core.models import Coupon, Receipt, money
from custom_components.basketiq.core.sync import Sync
from custom_components.basketiq.core.sync_errors import SyncBlocked
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.store import Store, uid
from custom_components.basketiq.retailers.adapters import (
    Biedronka,
    KauflandAdapter,
    Lidl,
    Rossmann,
)
from custom_components.basketiq.retailers.lidl_plus.api import LidlPlusApi
from custom_components.basketiq.retailers.transport import RateLimited

pytestmark = pytest.mark.asyncio


async def test_kaufland():
    row = {
        "id": "r",
        "sum": "199",
        "currency": "PLN",
        "saving": "20",
        "positions": [
            {
                "total": "299",
                "gtin": "4006381333931",
                "quantity": "0.75",
                "quantityUnit": "kg",
            }
        ],
        "refundPositions": [{"total": 100}],
    }
    client = KauflandAdapter(AsyncMock())
    data = await client.detail(row)
    assert data.items[0].gtin == "4006381333931"
    assert data.items[1].total == -100 and data.savings == 20 and data.total == 199
    assert money(None) is None
    with pytest.raises(ValueError):
        money("1.234")


async def test_biedronka():
    api = AsyncMock()
    api.e_receipt.return_value = {
        "lines": [
            {"sellLine": {"name": "Tea", "total": 345}},
            {"discountLine": {"value": 15}},
        ]
    }
    client = Biedronka(api)
    row = {"id": "one", "is_e_receipt_available": True, "total_price": "3.30"}
    receipt = await client.detail(row)
    assert receipt.items[0].total == 345 and receipt.adjustments[0][2] == 15
    api.e_receipt.return_value = {}
    api.transaction_details.return_value = {
        "items": [{"name": "Tea", "total_price": "3.30"}]
    }
    assert (await client.detail(row)).items[0].total == 330


async def test_lidl():
    api = AsyncMock()
    api.country = "PL"
    api.ticket.return_value = {
        "htmlPrintedReceipt": '<span class="article" data-art-id="0067890" data-art-description="Banany luz" data-art-quantity="0.74" data-unit-price="0.89" data-tax-type="A"> Banany luz 0.66 </span>'
    }
    client = Lidl(api)
    row = {"id": "r", "totalAmount": "0.66"}
    product = (await client.detail(row)).items[0]
    assert product.total == 66 and product.quantity == "0.74" and product.unit == "kg"
    api.ticket.return_value = {
        "itemsLine": [{"name": "Tea", "originalAmount": "0.29", "quantity": "1"}]
    }
    assert (await client.detail(row)).items[0].total == 29


async def test_rotation_and_rate():
    session = MagicMock()
    save = AsyncMock()
    api = LidlPlusApi(
        session, "expired", "refresh", country="PL", language="pl-PL", save_tokens=save
    )
    session.request.return_value.__aenter__.return_value.status = 429
    session.request.return_value.__aenter__.return_value.headers = {
        "Retry-After": "120"
    }
    tokens = {"access_token": "new", "refresh_token": "rotated"}
    with patch(
        "custom_components.basketiq.retailers.lidl_plus.api.refresh_tokens",
        AsyncMock(return_value=tokens),
    ):
        with pytest.raises(RateLimited) as error:
            await api.tickets()
        assert error.value.wait == 120 and api.refresh_token == "rotated"
        save.assert_awaited_once_with(tokens)


async def test_history_and_activation(tmp_path):
    db = await Store.open({"engine": "sqlite"}, tmp_path / "test.db")
    try:
        api = AsyncMock()
        api.user_id = 1
        api.get_user.return_value = {"id": 1}
        api.get_loyalty_card.return_value = {"LoyaltyPointsAmount": 0}
        page = [
            {
                "orderType": 7,
                "orderDate": f"2026-01-{16 - i:02d}",
                "transactionId": i,
                "price": "0.29",
            }
            for i in range(1, 16)
        ]
        api.get_orders.side_effect = [
            {"orders": page},
            {"orders": page},
            TimeoutError(),
            {"orders": page},
            {"orders": page},
            {"orders": []},
            {"orders": page},
            {"orders": page},
        ]
        api.get_offline_order.return_value = {
            "productsSummary": {"products": [{"name": "Tea", "totalPrice": "0.29"}]},
            "paymentSummary": {"totalPrice": "0.29"},
        }
        coupon = {"Id": 3, "IsFree": True, "IsActivable": True, "StatusId": 0}
        api.get_coupons.return_value = [coupon]
        api.get_coupon.return_value = coupon
        key = uid("rossmann", "1")
        await db.account(key, "rossmann", "Test", None)
        events = []
        sync = Sync(
            db, key, "rossmann", Rossmann(api), lambda *args: events.append(args)
        )
        report = await sync.sync()
        assert report["status"] == "partial"
        assert report["errors"]["receipts"]["code"] == "timeout"
        assert api.get_orders.call_args.kwargs["last_date"] == "2026-01-01"
        sync.retry = None
        await sync.sync()
        await sync.sync()
        assert len(await db.list_rows(s.receipts, key)) == 15
        assert api.get_offline_order.await_count == 15 and not events
        api.activate_coupon.assert_not_called()
        api.get_coupons.side_effect = [[coupon], [dict(coupon, StatusId=1)]]
        await sync.sync(activate="*")
        api.activate_coupon.assert_awaited_once_with(3)
        assert (await db.list_rows(s.coupons, key))[0]["status"] == "active"
        assert all(r["total"] == 29 for r in await db.list_rows(s.receipts, key))
    finally:
        await db.close()


async def test_eligibility():
    future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    assert not Coupon("a", None, "available", None).eligible
    assert (
        not Coupon("a", None, "available", None, start=future, free=True)
        .evaluate(UTC)
        .eligible
    )


async def test_kaufland_login_with_code():
    import json

    from custom_components.basketiq.retailers import kaufland as k

    login = k.Login(None, "PL")

    async def call(session, method, url, **options):
        if k.AUTHZ_PATH in url:
            return k.CIDAAS_BASE + "/login?requestId=test", ""
        if method == "GET":
            return None, ""
        if k.TOKEN_PATH in url:
            assert options["data"]["code_verifier"] == login.verifier
            return None, json.dumps(
                {"access_token": "sample", "refresh_token": "sample2"}
            )
        if not options["data"]["code"]:
            return None, json.dumps({"success": True, "exchangeId": "example"})
        return k.REDIRECT_URI + "?state=" + login.state + "&code=ok", ""

    with patch.object(k, "request", call):
        assert await login.begin("sample@example.com", "dummy") is None
        assert (await login.submit("456"))["refresh_token"] == "sample2"
        assert not login.form


async def test_wallet_and_special_offers():
    api = AsyncMock()
    api.coupons.return_value = {
        "coupons": [{"status": "READY_TO_USE", "number": "123"}]
    }
    api.dashboard.return_value = [{"type": "CAROUSELS", "param": "c"}]
    api.carousel.return_value = {
        "items": [
            {"type": "SHAKEOMARKA", "offer_id": "example"},
            {"type": "SHAKEOMAT", "offer_id": "paid", "cost": 1},
        ]
    }
    offers = await Biedronka(api).offers()
    assert [offer.eligible for offer in offers] == [False, True, False]
    assert offers[0].status == "active"


async def test_rossmann_concurrent_refresh():
    import asyncio

    from custom_components.basketiq.retailers.rossmann.auth import RossmannAuth

    save = AsyncMock()
    auth = RossmannAuth(MagicMock(), token="old", expiry=1, save_token=save)
    auth._token_request = AsyncMock(return_value=("new", 9999999999))
    await asyncio.gather(auth.async_ensure_valid(), auth.async_ensure_valid())
    save.assert_awaited_once_with("new", 9999999999)


async def test_lidl_coupon_rules():
    api = AsyncMock()
    api.country = "PL"
    api.promotions_list.return_value = {
        "sections": [
            {
                "promotions": [
                    {"id": "one", "type": "Standard", "isActivated": False},
                    {"id": "two", "type": "Standard", "pointsCost": 5},
                    {"id": "three", "type": "Assignable"},
                ]
            }
        ]
    }
    offers = await Lidl(api).offers()
    assert [offer.eligible for offer in offers] == [True, False, False]


async def test_committed_event_and_cancel(tmp_path):
    import asyncio

    db = await Store.open({"engine": "sqlite"}, tmp_path / "events.db")
    try:
        key = uid("kaufland", "123")
        await db.account(key, "kaufland", "Test", None)
        api = AsyncMock()
        api.profile.return_value = {"sub": "123"}
        api.page.return_value = []
        events = []
        sync = Sync(
            db, key, "kaufland", KauflandAdapter(api), lambda *args: events.append(args)
        )
        await sync.sync()
        row = {
            "id": "n",
            "timestamp": (datetime.now(UTC) + timedelta(seconds=1)).isoformat(),
            "positions": [{"total": 45}],
            "sum": 45,
            "currency": "PLN",
        }
        api.page.return_value = [row]
        await sync.sync()
        assert events == [("new_receipt", "n")]
        row["sum"] = 49
        await sync.sync(historical=True)
        assert len(events) == 1 and (await db.detail(key, "n"))["total"] == 49
        await db.save(
            key,
            "kaufland",
            Receipt("retry", row["timestamp"], "PLN", 49, [], {}),
            "old",
        )
        api.page.return_value = [{**row, "id": "retry"}]
        await sync.retry_receipt("retry")
        assert (await db.detail(key, "retry"))["complete"]
        assert len(events) == 1
        entered = asyncio.Event()

        async def hold(cursor):
            entered.set()
            await asyncio.sleep(300)

        api.page.side_effect = hold
        task = asyncio.create_task(sync.sync())
        await asyncio.wait_for(entered.wait(), 3)
        with pytest.raises(SyncBlocked, match="already in progress"):
            await sync.sync()
        await sync.stop()
        assert task.cancelled()
        assert (await db.detail(key, "n"))["total"] == 49
    finally:
        await db.close()
