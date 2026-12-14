"""Synthetic mobile fixtures. No user credentials or external requests."""

import asyncio
import io
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from time import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from pypdf import PdfWriter

from custom_components.basketiq.coordinator import Coordinator
from custom_components.basketiq.core.actions import manual, pending, rewards
from custom_components.basketiq.core.models import Product, Receipt
from custom_components.basketiq.core.policy import decision, reason
from custom_components.basketiq.core.reconcile import reconcile
from custom_components.basketiq.core.sync import Sync
from custom_components.basketiq.core.sync_errors import SyncBlocked, describe_error
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.catalog import Catalog
from custom_components.basketiq.database.finance import Finance
from custom_components.basketiq.database.store import Store, uid
from custom_components.basketiq.entity import keys
from custom_components.basketiq.retailers import action, dm, graphql, zabka
from custom_components.basketiq.retailers.adapters import (
    Action,
    Biedronka,
    Lidl,
    Rossmann,
    Zabka,
    adapter,
)
from custom_components.basketiq.retailers.biedronka.api import BiedronkaApi
from custom_components.basketiq.retailers.biedronka.exceptions import BiedronkaError
from custom_components.basketiq.retailers.lidl_plus.api import LidlPlusApi
from custom_components.basketiq.retailers.transport import RateLimited

pytestmark = pytest.mark.asyncio
ZONE = ZoneInfo("Europe/Warsaw")


@pytest_asyncio.fixture
async def db(tmp_path):
    store = await Store.open({"engine": "sqlite"}, tmp_path / "mobile.db")
    try:
        yield store
    finally:
        await store.close()


async def account(db, name, client, identity="test"):
    key = uid(name, identity)
    await db.account(key, name, name, None)
    return Sync(db, key, name, client, MagicMock())


def pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


async def test_archive(db):
    api = AsyncMock()
    api.users_me.return_value = {"card_number": "test"}
    api.wallets.return_value = []
    api.loyalty_actions.return_value = []
    api.vouchers.return_value = []
    api.dashboard.return_value = []
    api.coupons.return_value = {"coupons": []}
    data = [
        {
            "id": str(i),
            "date": "2026-03-14",
            "total_price": "2.45",
            "is_e_receipt_available": True,
        }
        for i in range(43)
    ]
    api.transactions.return_value = {"transactions": data[:6], "next_page": None}
    api.archived.side_effect = [
        {"transactions": data[6:24], "page_count": 2, "next_page": 2},
        TimeoutError(),
        {"transactions": data[23:], "page_count": 2, "next_page": None},
        {"transactions": data[5:], "page_count": 1, "next_page": None},
    ]
    api.e_receipt.return_value = {
        "lines": [
            {"sellLine": {"name": "Tea", "total": 245}},
            {"sumInCurrency": {"fiscalTotal": 245, "totalWithPacks": 245}},
        ]
    }
    api.transaction_details.return_value = {
        "lines": [{"sellLine": {"name": "Tea", "ean": "4006381333931"}}]
    }
    api.receipt_pdf.return_value = pdf()
    sync = await account(db, "biedronka", Biedronka(api))
    assert "receipts" not in (await sync.sync())["errors"]
    assert len(await db.list_rows(s.receipts)) == 6
    with patch("custom_components.basketiq.core.sync.asyncio.sleep", AsyncMock()):
        assert "history" in (await sync.sync(historical=True))["errors"]
        assert (await db.job(sync.key, "history"))["cursor"] == 2
        assert (await db.job(sync.key, "current"))["count"] == 6
        await sync.sync()
        for _ in range(2):
            assert (await sync.sync(historical=True, automatic=True))[
                "status"
            ] == "success"
    assert len(await db.list_rows(s.receipts)) == 43
    receipt = await db.detail(sync.key, "5")
    assert {row["source"] for row in receipt["sources"]} == {"archive", "mobile"}
    assert receipt["coverage"]["pdf"] and receipt["coverage"]["fiscal_json"]
    assert receipt["items"][0]["gtin"] == "4006381333931"
    assert api.receipt_pdf.await_count == 43
    assert api.e_receipt.await_count == 43
    sync.emit.assert_not_called()
    api.reveal_and_activate.assert_not_called()


async def test_v8_compatibility_and_atomic_rotation():
    save = AsyncMock()
    api = BiedronkaApi(None, "a", "b", save_tokens=save)
    api.request = AsyncMock(
        side_effect=[
            BiedronkaError("http_404", status=404),
            {},
            BiedronkaError("http_404", status=404),
        ]
    )
    await api.transactions()
    with pytest.raises(BiedronkaError):
        await api.archived()
    assert [c.kwargs["version"] for c in api.request.await_args_list] == [8, 7, 8]

    async def rotate(*args):
        await asyncio.sleep(0)
        return {"access_token": "c", "refresh_token": "d"}

    with patch(
        "custom_components.basketiq.retailers.biedronka.api.refresh_tokens",
        side_effect=rotate,
    ) as call:
        await asyncio.gather(api._refresh(), api._refresh())
        assert call.await_count == 1 and api.refresh_token == "d"
        save.assert_awaited_once()
        save.side_effect = RuntimeError()
        with pytest.raises(RuntimeError):
            await api._refresh()
        assert api.refresh_token == "d"


async def test_dm_roles_and_scope():
    fields = {"access_token", "scope", "token_type", "expires_in"}
    assert dm.mobile_capabilities(fields)["role"] == "application"
    user = dm.mobile_capabilities(fields | {"refresh_token", "id_token"})
    assert user["role"] == "user" and not user["independent_renewal"]
    assert user["coupons"] == "listing_unverified"
    with (
        patch.object(dm, "request", AsyncMock(return_value={"token_type": "DPoP"})),
        pytest.raises(dm.Expired),
    ):
        await dm.Login(None).exchange_code("test", "test")


def response(body, mime="application/json", status=200):
    context = MagicMock()
    obj = context.__aenter__.return_value
    obj.status = status
    obj.content_type = mime

    async def chunks(size):
        yield body

    obj.content.iter_chunked = chunks
    return context


async def test_action_login_and_errors():
    session = MagicMock()
    session.request.side_effect = [
        response(
            b'{"data":{"login":{"result":{"accessToken":"mock","refreshToken":"next"}}}}'
        ),
        response(b'{"data":{"receiptList":{"receipts":[],"offset":null}}}'),
        response(b'{"errors":[{"message":"PersistedQueryNotFound"}]}'),
        response(b'{"errors":[{"message":"secret"}],"data":{"receipt":null}}'),
        response(b"", status=401),
    ]
    credentials = await action.login(session, "fixture@example.invalid", "test")
    assert "password" not in credentials and "email" not in credentials
    assert session.request.call_args.args[0] == "POST"
    api = action.Client(session, credentials)
    assert await api.page(0) == ([], None)
    assert session.request.call_args.args[0] == "GET"
    for error in ("operation_unavailable", "partial_graphql"):
        with pytest.raises(ValueError, match=error) as exc:
            await api.page(0)
        assert "secret" not in str(describe_error(exc.value, "receipts", 0))
    for _ in range(2):
        with pytest.raises(graphql.LoginRequired):
            await api.page(0)
    assert session.request.call_count == 5
    with pytest.raises(graphql.LoginRequired):
        await action.Client(None, dict(credentials, expiry=0)).page(0)
    for name in ("RefreshToken", "GetCurrentUser", "ActivateCoupon"):
        with pytest.raises(ValueError):
            action.operation(name, {})


async def test_action_sync(db):
    api = action.Client(None, {"user_id": "test"})
    data = [
        {
            "id": str(n),
            "dateTime": "2026-03-12",
            "price": {"currency": "PLN", "total": "0.58"},
        }
        for n in range(34)
    ]

    async def read(operation, **params):
        if operation == "GetReceiptList":
            start = int(params.get("offset", 0))
            assert params["limit"] == 14
            return {
                "receiptList": {
                    "receipts": data[start : start + 14],
                    "offset": str(start + 14) if start < 28 else None,
                }
            }
        if operation == "GetReceiptDetails":
            return {
                "receipt": dict(
                    data[int(params["receiptId"])],
                    membershipId="private",
                    warrantyYears=2,
                    products=[
                        dict(
                            code="123",
                            description="Tea",
                            quantity=2,
                            totalPrice="0.58",
                            price={
                                "regularSalesPrice": "0.35",
                                "adjustedSalesPrice": "0.29",
                            },
                        )
                    ],
                )
            }
        if operation == "GetProductsByCodes":
            return {
                "products": [
                    None,
                    {
                        "code": "123",
                        "name": "Other",
                        "price": "4.90",
                        "gtin": "4006381333931",
                    },
                ]
            }
        if operation == "SearchProducts":
            assert params["input"]["pagination"] == {"limitPerPage": 20, "page": 1}
            assert params["input"]["filters"] == {}
            return {
                "searchProducts": {
                    "productResults": {
                        "searchProducts": [
                            {"product": {"title": "Tea", "code": "123"}},
                            None,
                        ]
                    }
                }
            }
        return {
            "cmsWeekdealsOverviewPage": {
                "currentWeek": [{"name": "Tea"}],
                "nextWeek": [{"name": "Coffee"}],
            }
        }

    api.read = AsyncMock(side_effect=read)
    sync = await account(db, "action", Action(api))
    with patch("custom_components.basketiq.core.sync.asyncio.sleep", AsyncMock()):
        assert (await sync.sync())["status"] == "success"
        assert len(await db.list_rows(s.receipts)) == 34
        assert (await sync.sync(historical=True))["status"] == "success"
    assert len(await db.list_rows(s.receipts)) == 34
    assert (await db.job(sync.key, "weekly"))["upcoming"][0]["name"] == "Coffee"
    receipt = await db.detail(sync.key, "3")
    assert reconcile(receipt)["difference"] == 0 and receipt["warranty_years"] == 2
    assert (
        receipt["items"][0]["regular_price"] == 35
        and receipt["items"][0]["catalog"]["price"] == "4.90"
    )
    assert receipt["items"][0]["price"] == 29 and receipt["items"][0]["quantity"] == "2"
    assert "private" not in str(await db.snapshot())
    assert len(await db.list_rows(s.catalog_snapshots)) == 1
    assert (await api.product_search("tea"))[0]["code"] == "123"
    with pytest.raises(ValueError):
        action.parse({"id": "x", "price": {"total": 0.29}}, {})
    api.read = AsyncMock(
        return_value={"receiptList": {"receipts": [data[0]], "offset": "a"}}
    )
    with pytest.raises(ValueError, match="invalid_pagination"):
        await api.page("a")
    sync.emit.assert_not_called()


async def test_action_history_resumes_after_retry_after_and_regular_success(db):
    fixture = Path(
        "docs/research/retailer-api/2026-12-14/fixtures/action_receipt.synthetic.json"
    )
    receipt = json.loads(fixture.read_text())["data"]["receipt"]
    summaries = [
        dict(id=str(n), dateTime=receipt["dateTime"], price=receipt["price"])
        for n in range(34)
    ]
    session = MagicMock()
    details = []
    offsets = []

    def request(method, url, **kwargs):
        params = parse_qs(urlsplit(str(url)).query)
        operation = params["operationName"][0]
        variables = json.loads(params.get("variables", ["{}"])[0])
        if operation == "GetReceiptList":
            index = int(variables.get("offset", 0))
            offsets.append(index)
            data = {
                "receiptList": {
                    "receipts": summaries[index : index + 14],
                    "offset": str(index + 14) if index < 28 else None,
                }
            }
        elif operation == "GetReceiptDetails":
            key = variables["receiptId"]
            if key == "16" and key not in details:
                details.append(key)
                limited = response(b"", status=429)
                limited.__aenter__.return_value.headers = {"Retry-After": "120"}
                return limited
            details.append(key)
            data = {"receipt": {**receipt, "id": key}}
        elif operation == "GetProductsByCodes":
            data = {"products": []}
        else:
            data = {"cmsWeekdealsOverviewPage": {"current": {"content": []}}}
        return response(json.dumps({"data": data}).encode())

    session.request.side_effect = request
    credentials = {"user_id": "test", "access_token": "fixture"}
    sync = await account(db, "action", Action(action.Client(session, credentials)))
    await db.job(sync.key, "current", head="0")

    with patch.object(action.asyncio, "sleep", AsyncMock()) as sleep:
        result = await sync.sync(historical=True)
        state = await db.job(sync.key, "history")
        assert result["errors"]["history"]["stage"] == "receipt_details"
        assert state["status"] == "rate_limited" and state["cursor"] == "14"
        deadline = datetime.fromisoformat(state["retry_deadline"])
        assert 119 <= (deadline - datetime.now(UTC)).total_seconds() <= 120
        assert len(await db.receipts(sync.key)) == 28
        assert any(
            0.5 < call.args[0] <= action.READ_INTERVAL for call in sleep.await_args_list
        )

        restarted = Sync(
            db,
            sync.key,
            "action",
            Action(action.Client(session, credentials)),
            sync.emit,
        )
        with pytest.raises(SyncBlocked, match="rate limit"):
            await restarted.sync()
        restarted.retry = datetime.now(UTC) - timedelta(seconds=1)
        assert (await restarted.sync())["status"] == "success"
        assert (await db.job(sync.key, "history"))["cursor"] == "14"

        coordinator = SimpleNamespace(
            sync=restarted,
            key=sync.key,
            db=db,
            enabled=True,
            entry=SimpleNamespace(data={}),
            _sync_account=AsyncMock(side_effect=restarted.sync),
            read=AsyncMock(),
        )
        await Coordinator._async_update_data(coordinator)

    assert coordinator._sync_account.await_args_list[0].kwargs == {"historical": True}
    assert offsets == [0, 14, 0, 14, 28, 0]
    assert details == [str(n) for n in range(17)] + [str(n) for n in range(16, 34)]
    assert (await db.job(sync.key, "history"))["status"] == "success"
    assert len(await db.receipts(sync.key)) == 34


async def test_zabka_challenge_and_boundaries():
    now = [0]
    challenge = zabka.Challenge(lambda: now[0])
    send = AsyncMock(return_value="challenge")
    await challenge.start("fixture", send)
    with pytest.raises(graphql.LoginRequired):
        await challenge.start("fixture", send)
    challenge.cancel()
    with pytest.raises(graphql.LoginRequired):
        await challenge.verify("test", AsyncMock())
    now[0] = 100
    await challenge.start("fixture", send)
    now[0] = 300
    with pytest.raises(graphql.LoginRequired):
        await challenge.verify("test", AsyncMock())
    assert send.await_count == 2
    with pytest.raises(graphql.LoginRequired):
        adapter(None, {"retailer": "zabka"}, None)
    auth = {
        graphql.ZAPPKA: dict(
            value="test", audience=graphql.ZAPPKA, expires=time() + 200
        )
    }
    client = zabka.Client(None, {}, auth)
    with pytest.raises(graphql.LoginRequired):
        await client.document("1", "pdf")
    auth[zabka.PARTNER] = dict(
        value="test", audience=zabka.PARTNER, expires=time() + 200
    )
    with pytest.raises(graphql.LoginRequired):
        client.token(zabka.PARTNER)
    auth[zabka.PARTNER]["value"] = "partner"
    auth[graphql.ZAPPKA]["expires"] = 0
    with pytest.raises(graphql.LoginRequired):
        client.token(graphql.ZAPPKA)
    with pytest.raises(ValueError):
        await client.query("ActivateCoupon")


async def test_eprints_partner_documents(db):
    api = zabka.Client(None, {}, {})
    api.query = AsyncMock(
        side_effect=[
            dict(
                ePrints=[{"id": str(page * 20 + n)} for n in range(20)],
                pagination={"cursor": str(page + 1)},
                totalSavings=400,
            )
            for page in range(6)
        ]
        + [
            dict(ePrints=[], pagination={"cursor": None}),
            dict(ePrints=[{"id": "x"}], pagination={"cursor": "x"}),
            dict(balance=23),
        ]
    )
    cursor = 0
    seen = set()
    for _ in range(6):
        rows, cursor = await api.page(cursor)
        seen.update(r["id"] for r in rows)
    assert len(seen) == 120 and cursor == "6" and api.savings == 400
    assert api.query.await_args_list[0].kwargs == {}
    assert api.query.await_args_list[1].kwargs == {"cursor": "1"}
    assert await api.page(cursor) == ([], None)
    with pytest.raises(ValueError):
        await api.page("x")
    profile = SimpleNamespace()
    await Zabka(api).loyalty(profile)
    assert profile.balance == "23"

    def amount(value, digits=2):
        return dict(value=value, fractionDigits=digits, currency="PLN")

    raw = {
        "lines": [
            {
                "sellLine": {
                    "name": "Tea",
                    "quantity": "2",
                    "price": amount(1000, 3),
                    "total": amount(2, 0),
                }
            },
            {"discountVat": {"value": amount(25)}},
            {
                "sumInCurrency": {
                    "fiscalTotal": amount(175),
                    "totalWithPacks": amount(225),
                }
            },
        ]
    }
    session = MagicMock()
    session.get.side_effect = [
        response(json.dumps(raw).encode()),
        response(pdf(), "application/pdf"),
        response(b"<html><body>Tea</body></html>", "text/html"),
    ]
    api = zabka.Client(
        session,
        {},
        {
            zabka.PARTNER: dict(
                value="partner", audience=zabka.PARTNER, expires=time() + 200
            )
        },
    )
    r = await api.detail(dict(id="1", date="2026-01-02", total=amount(225)))
    assert r.items[0].price == 100 and r.savings is None
    sync = await account(db, "zabka", Zabka(api))
    await db.save(sync.key, sync.name, r, uid("test"))
    stored = await db.detail(sync.key, "1")
    assert reconcile(stored)["difference"] == 0
    assert all(stored["coverage"][k] for k in ("pdf", "fiscal_json", "html"))
    assert zabka.minor({"value": 100}) is None


async def test_zabka_supplied_eprints_document():
    response_body = {
        "data": {
            "ePrints": {
                "ePrints": [
                    {
                        "id": "receipt",
                        "createdAt": "2026-01-02T10:00:00+01:00",
                        "paymentAmount": {
                            "amount": 225,
                            "currencyCode": "PLN",
                            "fractionDigits": 2,
                        },
                        "pdfUrl": "https://example.invalid/signed",
                    }
                ],
                "pagination": {"cursor": "next"},
            }
        }
    }
    session = MagicMock()
    session.request.return_value = response(json.dumps(response_body).encode())
    api = zabka.Client(
        session,
        None,
        {
            graphql.ZAPPKA: dict(
                value="app", audience=graphql.ZAPPKA, expires=time() + 200
            )
        },
    )
    (row,), cursor = await api.page("previous")
    receipt = await api.detail(row)
    assert cursor == "next" and receipt.total == 225
    assert (
        receipt.purchased == row["createdAt"] and "pdfUrl" not in receipt.raw["summary"]
    )
    call = session.request.call_args
    assert call.args == ("POST", graphql.ZAPPKA)
    assert "query EPrints" in call.kwargs["json"]["query"]
    assert call.kwargs["json"]["variables"] == {"cursor": "previous"}
    session.get.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [
        {"price": None},
        {"price": {"pricePoints": 2}},
        {"price": {"pricePoints": -1}},
        {"price": {"pricePoints": False}},
        {"price": {"pricePoints": "bad"}},
        {"newPrice": 0},
        {"price": {"pricePoints": 0, "other": 3}},
        {"requiresSelection": True},
        {"isActivated": True},
        {"end": "2000-01-01"},
    ],
)
async def test_point_protection(change):
    deal = dict(id="id", ployPrice=0)
    info = dict(
        id="id",
        price={"pricePoints": 0},
        start="2020-01-01",
        end="2100-01-01",
        isEligible=True,
        isActivated=False,
        requiresSelection=False,
    )
    offer = zabka.classify(deal, info, ZONE)
    assert offer.eligible
    for auto in (True, False):
        assert decision("zabka", offer, automatic=auto) == "unsupported_action"
    assert not zabka.classify(deal, {**info, **change}, ZONE).eligible
    assert not zabka.classify(dict(deal, ployPrice=10), info, ZONE).eligible
    assert not zabka.classify(deal, None, ZONE).eligible
    assert not zabka.classify({"id": "id"}, info, ZONE).eligible
    assert not Zabka.caps.activation


@pytest.mark.parametrize("kind", ["gift", "scratch"])
async def test_pending_restart_and_confirmation(db, kind):
    api = AsyncMock()
    api.country = "PL"
    api.reward_user = "test"
    api.lottery = "x"
    api.loyalty_id.return_value = "test"
    item = {"id": "x", "isEligible": True, "isFree": True, "isEarned": True}
    detail = {"boxes": [item]} if kind == "gift" else item
    api.reward.side_effect = [
        detail,
        *([{"status": "PENDING"}] * 4),
        {"status": "COMPLETED", "reward": {"id": "r"}},
        detail,
    ]
    sync = await account(db, "lidl_plus", Lidl(api))
    with patch("custom_components.basketiq.core.actions.asyncio.sleep", AsyncMock()):
        assert await rewards(sync, kind, "x") == "pending"
    assert api.reward.await_count == 5 and len(await pending(sync)) == 1
    sync.emit.assert_not_called()
    other = await account(db, "lidl_plus", Lidl(api))
    assert await rewards(other, kind, "x") == "confirmed"
    assert await rewards(other, kind, "x") == "already_requested"
    assert len([c for c in api.reward.await_args_list if c.args[-1] == "open"]) == 1
    other.emit.assert_called_once_with("action_confirmed", "x")
    obj = SimpleNamespace(
        sync=other, enabled=True, entry=SimpleNamespace(data={"country": "PL"})
    )
    assert {"auto", "auto_gift", "auto_scratch"} <= set(keys(obj, "switch"))
    assert not other.options
    async with other.lock:
        with pytest.raises(SyncBlocked):
            await manual(obj, "open_gift", "x")


async def test_lidl_selection_and_unknown_outcome(db):
    session = MagicMock()
    api = LidlPlusApi(session, "a", "b", country="PL", language="pl-PL")
    with patch.object(api, "request", AsyncMock()) as request:
        await api.activate_promotion("id")
        assert request.await_args.kwargs["json"] == {"articleSelection": []}
    api.ensure_fresh_token = AsyncMock()
    session.request.return_value = response(b'{"status":"CONFIRMED"}', status=202)
    api.reward_user = "test"
    assert (await api.reward("gift", "x", "status"))["status"] == "PENDING"
    api = AsyncMock()
    api.country = "PL"
    api.reward_user = "test"
    sync = await account(db, "lidl_plus", Lidl(api))
    api.reward.return_value = {
        "boxes": [dict(id=x, isEligible=True, isFree=True) for x in ("a", "b")]
    }
    assert await rewards(sync, "gift", automatic=True) == "selection_required"
    api.reward.assert_awaited_once()
    row = dict(id="x", type="Standard", isActivated=False, isFree=True)
    api.promotions_list.return_value = {"sections": [{"promotions": [row]}]}
    api.promotion_detail.return_value = dict(row, requiresArticleSelection=True)
    await sync.activate_offers(await sync.coupons(), "*")
    api.activate_promotion.assert_not_called()
    api.promotion_detail.return_value = row
    api.activate_promotion.side_effect = TimeoutError()
    with pytest.raises(TimeoutError):
        await sync.activate_offers(await sync.coupons(), "*")
    await sync.activate_offers(await sync.coupons(), "*")
    api.activate_promotion.assert_awaited_once()
    for risk in (
        {"pricePoints": 25},
        {"requiresConsent": True},
        {"activationCost": "-1"},
        {"articleSelection": ["a"]},
    ):
        assert reason(risk)


async def test_rossmann_products(db):
    api = AsyncMock()
    api.get_user.return_value = {"id": 1}
    row = {"Id": 3, "IsActivable": True, "StatusId": 0, "IsFree": True}
    api.get_coupon.return_value = row
    api.get_coupons.return_value = [row]
    api.get_coupon_products.return_value = {"Products": [{"Id": 42}]}
    sync = await account(db, "rossmann", Rossmann(api), "1")
    result = await manual(
        SimpleNamespace(sync=sync, enabled=True), "coupon_products", "3"
    )
    assert result == {"products": ["42"]}
    await sync.coupons()
    assert json.loads((await db.coupons(sync.key))[0]["products"]) == ["42"]


async def test_whole_basket_exclusions(db):
    key = "one"
    await db.account(key, "action", "Action", None)
    for external, items in [
        ("a", []),
        ("b", [Product("Tea", total=300), Product("Milk", total=100)]),
    ]:
        await db.save(
            key,
            "action",
            Receipt(external, "2026-03-01", "PLN", 500, items, {}),
            uid(external),
        )
    finance = Finance(db)
    await finance.budget("B", "PLN", "household", "", "", 2000, 80)

    async def actual():
        return (await finance.budgets("2026-03", date(2026, 3, 14)))[0]["actual"]

    assert await actual() == 1000
    await Catalog(db).rule("receipt", uid(key, "a"), "budgets", False)
    assert await actual() == 500
    line = (await db.detail(key, "b"))["items"][0]
    await Catalog(db).rule("item", line["id"], "budgets", False)
    assert await actual() == 100
    await Catalog(db).rule("account", key, "budgets", False)
    assert await actual() == 0


async def test_backfill_status_only_and_summary_on_document_error(db):
    api = AsyncMock()
    api.users_me.return_value = {"card_number": "test"}
    api.archived.return_value = {
        "transactions": [{"id": "r", "total_price": "9.99", "date": "2026-03-01"}],
        "page_count": 1,
        "next_page": None,
    }
    api.e_receipt.side_effect = RateLimited(120)
    sync = await account(db, "biedronka", Biedronka(api))
    failed = await sync.sync(historical=True, automatic=True)
    assert failed["status"] == "rate_limited"
    assert (await db.detail(sync.key, "r"))["total"] == 999
    assert (await db.job(sync.key, "history"))["status"] == "partial_history"
    sync.emit.assert_not_called()
    restart = await account(db, "biedronka", Biedronka(api))
    with pytest.raises(SyncBlocked):
        await restart.sync()
    api.coupons.assert_not_called()


async def test_auto_shake_separate_and_recovery(db):
    from custom_components.basketiq.core.models import Coupon

    api = AsyncMock()
    sync = await account(db, "biedronka", Biedronka(api))
    eligible = dict(
        free=True,
        kind="shake",
        metadata={"verified_zero": True},
        start="2020-01-01",
        end="2100-01-01",
    )
    offers = {
        key: Coupon(key, None, "available", kind, **eligible)
        for key, kind in (("shake_a", "SHAKEOMAT"), ("shake_b", "SHAKEOMARKA"))
    }
    await db.coupon_state(sync.key, list(offers.values()))
    await sync.activate_offers(offers, None)
    api.reveal_and_activate.assert_not_called()
    sync.options = {"auto_shakeomarka": True}
    sync.client.offers = AsyncMock(return_value=[offers["shake_a"]])
    with pytest.raises(ValueError, match="activation_unconfirmed"):
        await sync.activate_offers(offers, None)
    api.reveal_and_activate.assert_awaited_once_with("b")
    sync.emit.assert_not_called()
    sync.client.offers.return_value = [
        Coupon("personal_b", None, "active", None, kind="personal")
    ]
    await sync.coupons()
    await sync.coupons()
    sync.emit.assert_called_once_with("action_confirmed", "shake_b")


async def test_earned_reward_required_and_status_identity(db):
    api = AsyncMock()
    api.country = "PL"
    api.lottery = "one"
    sync = await account(db, "lidl_plus", Lidl(api))
    offer = dict(id="one", isEligible=True, isFree=True)
    for extra in (
        {},
        {"isEarned": True, "pricePoints": 1},
        {"isEarned": True, "newField": "cost"},
        {"isEarned": True, "country": "DE"},
    ):
        api.reward.return_value = {**offer, **extra}
        with pytest.raises(ValueError):
            await rewards(sync, "scratch", automatic=True)
    assert all(c.args[-1] == "detail" for c in api.reward.await_args_list)
    api.reward.side_effect = [
        dict(offer, isEarned=True),
        {"status": "PENDING"},
        *([dict(status="CONFIRMED", lotteryId="other", reward={"id": "gift"})] * 3),
    ]
    with patch("custom_components.basketiq.core.actions.asyncio.sleep", AsyncMock()):
        assert await rewards(sync, "scratch", automatic=True) == "pending"
    sync.emit.assert_not_called()


async def test_zabka_mutation_unreachable(db):
    from custom_components.basketiq.core.models import Coupon

    api = AsyncMock()
    sync = await account(db, "zabka", Zabka(api))
    for points in (0, 7, None):
        coupon = Coupon(
            "offer",
            None,
            "available",
            "Deal",
            "2020-01-01",
            "2100-01-01",
            True,
            metadata={"points": points, "verified_zero": points == 0},
        )
        await db.coupon_state(sync.key, [coupon])
        for target in ("*", None):
            await sync.activate_offers({"offer": coupon}, target)
        with pytest.raises(ValueError):
            await sync.activate_offers({"offer": coupon}, "offer")
    assert not api.mock_calls
    assert not await pending(sync)


async def test_lab_offline():
    from custom_components.basketiq.lab import LIMITS, offline

    for name in LIMITS:
        assert not offline(name)["mutations"]
    assert offline("zabka")["funded"] == "point_cost"
    assert offline("zabka")["unknown"] == "unknown_cost"


async def test_schema_allowlist_and_automation_consent():
    from custom_components.basketiq.coordinator import Coordinator
    from custom_components.basketiq.lab import inspect_schema

    schema = inspect_schema(
        {
            "operationName": "private",
            "account": "personal",
            "data": {"nested": [{"pricePoints": 75, "refresh_token": "private"}]},
        }
    )
    assert schema == {
        "operation": "unknown",
        "has_errors": False,
        "fields": ["pricePoints", "refresh_token"],
    }
    entry = SimpleNamespace(options={})
    assert not Coordinator.automatic.fget(SimpleNamespace(entry=entry))
    entry.options["auto"] = True
    assert Coordinator.automatic.fget(SimpleNamespace(entry=entry))


async def test_action_get_query_on_wire_and_weekly():
    from urllib.parse import parse_qs, urlsplit

    session = MagicMock()
    session.request.side_effect = [
        response(b'{"data":{"receiptList":{"receipts":[],"offset":null}}}'),
        response(
            b'{"data":{"cmsWeekdealsOverviewPage":{"current":{"content":[],'
            b'"leafletUrl":"https://example.invalid/leaflet"},'
            b'"next":{"content":[{"weekdealsProductsGrid":{"promotion":'
            b'{"label":"Coffee","startDate":"2026-12-16","endDate":"2026-12-22"}}}]}}}}'
        ),
    ]
    api = action.Client(session, {"access_token": "fixture"})
    assert await api.page("a+b/=") == ([], None)
    weekly = await api.weekly()
    assert weekly["current"] == []
    assert weekly["upcoming"][0]["name"] == "Coffee"
    assert weekly["leaflet"][0]["url"] == "https://example.invalid/leaflet"
    for call, name, variables in zip(
        session.request.call_args_list,
        ("GetReceiptList", "GetCmsWeekdealsOverviewPage"),
        ({"limit": 14, "offset": "a+b/="}, None),
        strict=True,
    ):
        method, url = call.args
        query = parse_qs(urlsplit(str(url)).query)
        assert method == "GET"
        assert query["operationName"] == [name]
        assert list(query) == ["extensions", "operationName"] + (
            ["variables"] if variables else []
        )
        if variables:
            assert json.loads(query["variables"][0]) == variables
            assert call.kwargs["headers"]["Authorization"] == "Bearer fixture"
        else:
            assert "Authorization" not in call.kwargs["headers"]
        assert (
            json.loads(query["extensions"][0])["persistedQuery"]["sha256Hash"]
            == action.QUERIES[name]
        )
        assert call.kwargs["headers"]["Apollo-Require-Preflight"] == "true"
        assert call.kwargs["headers"]["Api-Version"] == "1"
        assert "json" not in call.kwargs and "params" not in call.kwargs


async def test_failed_action_detail_is_saved_and_reported(db):
    api = action.Client(None, {"user_id": "test"})
    row = {"id": "test", "price": {"currency": "PLN", "total": "2.00"}}
    api.page = AsyncMock(return_value=([row], None))
    api.detail = AsyncMock(side_effect=ValueError("http_400"))
    api.weekly = AsyncMock(return_value={"current": []})
    sync = await account(db, "action", Action(api))
    result = await sync.sync()
    assert result["status"] != "success"
    assert result["errors"]["receipts"]["stage"] == "receipt_details"
    assert result["errors"]["receipts"]["http_status"] == 400
    assert (await db.detail(sync.key, "test"))["total"] == 200
    from custom_components.basketiq.core.maintenance import statuses

    assert (await statuses(sync))["history"]["missing_details"] == 1


async def test_rossmann_proactive_400_uses_still_valid_token():
    from custom_components.basketiq.retailers.rossmann.auth import (
        RossmannAuth,
        token_expiry,
    )
    from custom_components.basketiq.retailers.rossmann.exceptions import (
        RossmannAuthError,
    )

    expiry = int(time()) + 40
    assert token_expiry("opaque", expiry * 1000) == expiry
    auth = RossmannAuth(None, token="opaque", expiry=expiry)
    auth._token_request = AsyncMock(
        side_effect=RossmannAuthError("invalid_auth", status=400)
    )
    await auth.async_ensure_valid()
    assert auth.token == "opaque"
    with pytest.raises(RossmannAuthError):
        await auth.async_refresh(force=True, rejected_token="opaque")
    await auth.async_refresh(force=True, rejected_token="already-replaced")
    assert auth._token_request.await_count == 2


async def test_automatic_history_resumes_pending_job():
    from custom_components.basketiq.coordinator import Coordinator

    entry = SimpleNamespace(data={})
    fake = SimpleNamespace(
        sync=SimpleNamespace(name="biedronka"),
        db=SimpleNamespace(
            job=AsyncMock(
                side_effect=[
                    {"status": "partial_history", "cursor": 2},
                    {"status": "success"},
                ]
            )
        ),
        key="test",
        enabled=True,
        entry=entry,
        read=AsyncMock(),
        _sync_account=AsyncMock(
            return_value={"features": {"receipts": {"status": "success"}}}
        ),
    )
    await Coordinator._async_update_data(fake)
    await Coordinator._async_update_data(fake)
    assert [call.kwargs for call in fake._sync_account.await_args_list] == [
        {},
        {"historical": True},
        {},
    ]


async def test_kaufland_history_terminal_at_short_page():
    from custom_components.basketiq.retailers.adapters import KauflandAdapter

    api = AsyncMock()
    api.page.side_effect = [
        [{"id": str(i)} for i in range(start, min(start + 50, 251))]
        for start in range(0, 251, 50)
    ]
    client = KauflandAdapter(api)
    cursor = 0
    ids = set()
    while cursor is not None:
        receipts, cursor = await client.page(cursor)
        ids.update(row["id"] for row in receipts)
    assert len(ids) == 251
    assert [call.args[0] for call in api.page.await_args_list] == [
        0,
        50,
        100,
        150,
        200,
        250,
    ]


async def test_login_cleanup_detaches_only_owned_session():
    from custom_components.basketiq.config_flow import Flow

    flow = Flow()
    flow.hass = SimpleNamespace(data={})
    flow.flow_id = "fixture"
    shared = MagicMock()
    owned = MagicMock()
    flow.login = SimpleNamespace(_session=shared)
    flow._kaufland_session = owned
    await flow._close_login()
    await flow._close_login()
    owned.detach.assert_called_once()
    owned.close.assert_not_called()
    shared.close.assert_not_called()
    shared.detach.assert_not_called()


async def test_lidl_ticket_envelope_validation():
    from custom_components.basketiq.retailers.lidl_plus.exceptions import LidlPlusError

    api = LidlPlusApi(None, "fixture", "fixture", country="PL", language="pl-PL")
    api.request = AsyncMock(
        side_effect=[{"data": {"tickets": []}}, {"unexpected": True}]
    )
    assert await api.tickets() == []
    with pytest.raises(LidlPlusError, match="invalid_response"):
        await api.tickets()


async def test_invalid_archive_checkpoint(db):
    from custom_components.basketiq.retailers.graphql import InvalidCursor

    api = action.Client(None, {"user_id": "test"})
    api.page = AsyncMock(side_effect=[InvalidCursor("invalid_cursor"), ([], None)])
    sync = await account(db, "action", Action(api))
    await db.job(sync.key, "history", cursor="stale", count=12)
    await sync.receipts("stale", True, True, None, set())
    assert [a.args[0] for a in api.page.await_args_list] == ["stale", 0]
    assert not (await db.job(sync.key, "history")).get("cursor")
