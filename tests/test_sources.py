"""Synthetic equivalents of the December source observations."""

import base64
import json
from datetime import date
from time import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import pytest
import pytest_asyncio
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.basketiq import config_flow
from custom_components.basketiq.core.maintenance import repair, statuses
from custom_components.basketiq.core.receipt_document import layout
from custom_components.basketiq.core.reconcile import reconcile
from custom_components.basketiq.core.sync import Sync
from custom_components.basketiq.core.sync_errors import describe_error
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.finance import Finance
from custom_components.basketiq.database.purchases import Purchases
from custom_components.basketiq.database.store import Store, put, uid
from custom_components.basketiq.retailers import dm, web
from custom_components.basketiq.retailers.adapters import (
    DM,
    Biedronka,
    Lidl,
    Profile,
    Rossmann,
)
from custom_components.basketiq.retailers.biedronka.exceptions import BiedronkaError
from custom_components.basketiq.retailers.lidl_plus.auth import refresh_tokens
from custom_components.basketiq.retailers.lidl_plus.exceptions import LidlPlusError

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def db(tmp_path):
    store = await Store.open({"engine": "sqlite"}, tmp_path / "test.db")
    try:
        yield store
    finally:
        await store.close()


async def account(db, name, adapter):
    key = uid(name, "test")
    await db.account(key, name, name, None)
    return Sync(db, key, name, adapter, MagicMock())


def document():
    parts = ['<span id="purchase_list_line_0">2026-01-03</span>', "<span> </span>"]
    for i, amount in enumerate(
        [
            "2 * 5.99 11.98 C",
            "1 x 6,99 6.99 A",
            "0,126kg x 119.9 15.11 C",
            "1 × 3.49 3,49 B",
            "2 * 3.99 7.98 A",
        ]
    ):
        for text in ("Tea", amount):
            parts.append(
                f'<span class="purchase_list_line article" data-art-id="{i // 2}">{text}</span>'
            )
    parts.append('<span class="purchase_list_line discount">Offer -4,20</span>')
    return {"htmlPrintedReceipt": "".join(parts)}


async def test_lidl_repair(db):
    client = Lidl(SimpleNamespace(country="PL"))
    sync = await account(db, "lidl_plus", client)
    summary = dict(id="t", date="2026-01-03", totalAmount="41.35")
    parsed = client.parse(summary, document())
    assert len(parsed.items) == 5
    assert sum(p.total for p in parsed.items) == 4555
    assert parsed.items[2].quantity == "0.126" and parsed.items[2].unit == "kg"
    assert parsed.savings == 420 and parsed.total == 4135
    assert "background:#fff" in layout(parsed.raw)
    parsed.items *= 2
    parsed.parser = 1
    await db.save(sync.key, sync.name, parsed, "old")
    line = (await db.detail(sync.key, "t"))["items"][0]["id"]
    async with db.transaction() as conn:
        await put(conn, s.canonical, "canonical", name="Tea")
        await put(
            conn,
            s.assignments,
            "mapping",
            scope="item",
            target=line,
            canonical="canonical",
        )
        await put(
            conn,
            s.rules,
            "exclude",
            scope="item",
            target=line,
            purpose="ai",
            included=False,
        )
    for _ in range(2):
        await repair(sync)
        result = await db.detail(sync.key, "t")
        assert len(result["items"]) == 5 and result["items"][0]["id"] == line
        assert reconcile(result)["difference"] == 0 and result["coverage"]["html"]
        assert (await db.list_rows(s.assignments))[0]["target"] == line
    sync.emit.assert_not_called()


async def test_lidl_portal(db):
    portal = web.Portal(None, "test", "lidl_plus")
    sync = await account(db, "lidl_plus", portal.parser)
    row = {"id": "x", "date": "2026-01-01", "totalAmount": "4.15"}
    page = {"items": [row], "totalCount": 1, "size": 10, "page": 1}
    portal.fetch = AsyncMock(
        side_effect=[
            page,
            {"ticket": {"id": "x", "totalAmount": 0}},
            {
                "sections": [
                    {
                        "items": [
                            {
                                "id": "p",
                                "isActivated": False,
                                "price": "0",
                                "locked": False,
                            }
                        ]
                    }
                ]
            },
        ]
    )
    await web.backfill(sync, portal)
    result = await db.detail(sync.key, "x")
    assert result["total"] == 415 and not result["coverage"]["identified"]
    assert portal.fetch.await_count == 3
    assert portal.fetch.call_args.args[0].endswith("promotionslist")
    assert not (await db.coupons(sync.key))[0]["free"]
    finance = Finance(db)
    await finance.budget("All", "PLN", "household", None, "", 1000, 90)
    assert (await finance.budgets("2026-01", date(2026, 1, 7)))[0]["actual"] == 415
    portal.fetch = AsyncMock(
        side_effect=[
            dict(page, size=1, totalCount=2),
            {"ticket": {"id": "x"}},
            dict(page, size=1, totalCount=2, page=2),
        ]
    )
    await web.backfill(sync, portal)
    assert (await db.job(sync.key, "web"))["status"] == "invalid_pagination"


async def test_lidl_portal_resumes_after_session_expiry(db):
    portal = web.Portal(None, "session", "lidl_plus")
    sync = await account(db, "lidl_plus", portal.parser)
    first = {"id": "known", "date": "2026-01-02", "totalAmount": "4.15"}
    second = {"id": "older", "date": "2026-01-01", "totalAmount": "2.50"}
    await db.save(sync.key, sync.name, portal.summary(first), "mobile")
    portal.page = AsyncMock(
        side_effect=[([first], 2, 2), PermissionError("unauthorized")]
    )
    portal.detail = AsyncMock(side_effect=PermissionError("unauthorized"))
    verified = AsyncMock()
    await web.backfill(sync, portal, verify_lidl=True, on_verified=verified)
    verified.assert_awaited_once()
    state = await db.job(sync.key, "web")
    assert (state["page"], state["count"], state["auth"]) == (2, 1, "reauth_required")

    portal.page = AsyncMock(side_effect=[([first], 2, 2), ([second], 2, 2)])
    portal.promotions = AsyncMock(return_value={})
    await web.backfill(sync, portal, verify_lidl=True)
    state = await db.job(sync.key, "web")
    assert (state["status"], state["count"]) == ("success", 2)
    assert (await db.detail(sync.key, "older"))["total"] == 250
    assert len(await db.receipts(sync.key)) == 2


async def test_lidl_existing_entry_companion_starts_portal_history(
    db, tmp_path, monkeypatch
):
    cleared = MagicMock()
    monkeypatch.setattr("custom_components.basketiq.repairs.portal_issue", cleared)
    parser = Lidl(SimpleNamespace(country="PL"))
    sync = await account(db, "lidl_plus", parser)
    recent = {"id": "known", "date": "2026-01-02", "totalAmount": "4.15"}
    older = {"id": "older", "date": "2026-01-01", "totalAmount": "2.50"}
    await db.save(sync.key, sync.name, parser.parse(recent, {}), "mobile")
    assert "web" not in await statuses(sync)

    hass = HomeAssistant(str(tmp_path))
    flow = config_flow.Flow()
    flow.hass = hass
    entry = SimpleNamespace(
        unique_id=sync.key,
        data={
            "retailer": "lidl_plus",
            "country": "PL",
            "access_token": "existing-mobile",
        },
        runtime_data=SimpleNamespace(sync=sync, enabled=True),
        async_create_background_task=MagicMock(),
    )
    monkeypatch.setattr(flow, "_get_reconfigure_entry", lambda: entry)
    monkeypatch.setattr(config_flow, "async_get_clientsession", lambda hass: object())
    update = MagicMock()
    monkeypatch.setattr(
        hass, "config_entries", SimpleNamespace(async_update_entry=update)
    )
    client = SimpleNamespace(
        create_session=AsyncMock(return_value={"id": "fixture"}),
        wait_captured=AsyncMock(
            return_value={
                "url": web.LIDL_HISTORY_URL,
                "cookies": {"portal-session": "synthetic", "other": "ignored"},
            }
        ),
        delete_session=AsyncMock(),
    )
    endpoint = SimpleNamespace(
        client=lambda session: client, slug="test_browser_companion"
    )
    monkeypatch.setattr(config_flow, "discover", AsyncMock(return_value=endpoint))
    request = AsyncMock(
        side_effect=[
            {"page": 1, "size": 1, "totalCount": 2, "items": [recent]},
            PermissionError("unauthorized"),
            {"page": 2, "size": 1, "totalCount": 2, "items": [older]},
            {},
        ]
    )
    monkeypatch.setattr(web, "request", request)

    menu = await flow.async_step_reconfigure({"web_import": True})
    assert menu["type"] == FlowResultType.MENU
    assert "portal_companion" in menu["menu_options"]
    start = await flow.async_step_portal_companion({"cookie_names": "portal-session"})
    await start["progress_task"]
    assert (await flow.async_step_companion_starting())["step_id"] == "companion"
    progress = await flow.async_step_companion()
    assert progress["progress_action"] == "portal_companion_wait"
    await progress["progress_task"]
    assert (await flow.async_step_companion())["step_id"] == "companion_done"
    assert (await flow.async_step_companion_done())["reason"] == "web_started"
    client.delete_session.assert_awaited_once_with("fixture")
    options = client.create_session.await_args.kwargs
    assert options["wait"]["url_prefixes"] == [web.LIDL_HISTORY_URL]
    assert options["navigate_after"]["cookies"] == ["portal-session"]

    update.assert_not_called()
    await entry.async_create_background_task.call_args.args[1]
    cleared.assert_called_once_with(hass, entry, False)
    update.assert_called_once_with(
        entry, data={**entry.data, "portal_session": "portal-session=synthetic"}
    )
    assert (
        request.await_args_list[0].kwargs["headers"]["Cookie"]
        == "portal-session=synthetic"
    )
    assert len(await db.receipts(sync.key)) == 2
    assert (await db.detail(sync.key, "older"))["total"] == 250
    progress = (await statuses(sync, portal_configured=True))["web"]
    assert (
        progress["status"],
        progress["auth"],
        progress["count"],
        progress["expected"],
    ) == ("success", "connected", 2, 2)


@pytest.mark.parametrize(
    "status,payload,code",
    [
        (400, {"error": "invalid_grant"}, "invalid_grant"),
        (400, {"error": "private"}, "token_rejected"),
        (200, {}, "missing_access_token"),
        (200, [], "invalid_token_response"),
    ],
)
async def test_safe_errors(status, payload, code):
    session = MagicMock()
    response = session.post.return_value.__aenter__.return_value
    response.status = status
    response.json = AsyncMock(return_value=payload)
    with pytest.raises(LidlPlusError) as err:
        await refresh_tokens(session, "private")
    info = describe_error(err.value, "profile", 1)
    assert (
        info["code"] == code
        and info["http_status"] == status
        and "private" not in str(info)
    )


async def test_rossmann(db):
    api = AsyncMock()
    api.user_id = "test"
    client = Rossmann(api)
    sync = await account(db, "rossmann", client)
    rows = [
        dict(transactionId=i, orderType=7, orderDate=f"2026-02-{21 - i:02d}")
        for i in range(1, 21)
    ]
    rows[14]["orderType"] = 3

    async def page(user_id, *, start_index, rows_count, last_date):
        assert start_index == 0
        return {
            "orders": [r for r in rows if not last_date or r["orderDate"] < last_date][
                :rows_count
            ]
        }

    api.get_orders.side_effect = page
    api.get_user.return_value = {"id": "test"}
    api.get_loyalty_card.return_value = {}
    api.get_coupons.return_value = []
    api.get_offline_order.return_value = {
        "productsSummary": {"products": [{"name": "Tea", "totalPrice": "1"}]},
        "paymentSummary": {"totalPrice": "1"},
    }
    async with db.transaction() as conn:
        await put(conn, s.state, sync.key, account=sync.key, cursor=30)
    await sync.sync()
    assert len(await db.receipts(sync.key)) == 19
    assert (
        api.get_orders.await_args_list[2].kwargs["last_date"] == rows[14]["orderDate"]
    )
    rows[15]["orderDate"] = rows[14]["orderDate"]
    with pytest.raises(ValueError, match="uncertain_boundary"):
        await client.page(0)
    rows[15]["orderDate"] = "2026-02-05"
    api.get_orders.side_effect = [{"orders": rows}, TimeoutError(), {"orders": []}]
    await sync.sync(historical=True)
    assert (await db.job(sync.key, "history"))["cursor"] == rows[-1]["orderDate"]
    await sync.sync(historical=True)
    assert api.get_orders.call_args.kwargs["last_date"] == rows[-1]["orderDate"]
    sync.emit.assert_not_called()


async def test_dm_pkce():
    login = dm.Login(None)
    url = urlsplit(login.prepare())
    params = parse_qs(url.query)
    assert url.netloc == "signin.dm.pl" and params["code_challenge_method"] == ["S256"]
    assert params["scope"] == ["openid email roles customerId"]
    claims = base64.urlsafe_b64encode(b'{"customerId":"test"}').decode()
    with patch.object(
        dm,
        "request",
        AsyncMock(return_value={"access_token": f"x.{claims}.x", "expires_in": 150}),
    ):
        data = await login.exchange_code("test", login.verifier)
    assert "refresh_token" not in data and data["user_id"] == "test"
    data["expiry"] = 0
    with pytest.raises(dm.Expired):
        await DM(dm.Client(None, data)).profile()


async def test_dm_rotates_only_web_refresh_credentials():
    save = AsyncMock()
    request = AsyncMock(
        side_effect=[
            {"access_token": "new", "refresh_token": "rotated", "expires_in": 150},
            {"purchaseHistoryItems": [], "hasMoreElements": False},
        ]
    )
    client = dm.Client(None, {"expiry": 0, "web_refresh_token": "previous"}, save)
    with patch.object(dm, "request", request):
        assert await client.page(None) == ([], None)
    assert request.await_args_list[0].kwargs["data"] == {
        "client_id": "nextaccount",
        "grant_type": "refresh_token",
        "refresh_token": "previous",
    }
    assert request.await_args_list[1].kwargs["headers"]["Authorization"] == "Bearer new"
    assert save.await_args.args[0]["web_refresh_token"] == "rotated"
    with pytest.raises(dm.Expired):
        await dm.Client(
            None, {"expiry": 0, "refresh_token": "mobile"}, save
        ).ensure_token()
    assert save.await_count == 1


async def test_dm_import(db):
    client = dm.Client(None, dict(user_id="test", expiry=time() + 150))
    sync = await account(db, "dm", DM(client))
    amounts = ["36.95", "152.93", "6.66", "27.95", "18.15", "128.24", "213.95"]
    discounts = ["0", "46.97", "0.74", "0", "0", "5.46", "25"]
    history = [
        dict(
            id=str(i),
            dateTimePlaced=f"2026-01-{10 - i:02d}",
            totalAmount=v,
            purchaseType="MARKET",
        )
        for i, v in enumerate(amounts)
    ]

    async def get(url, **kwargs):
        if url == dm.HISTORY:
            return dict(
                purchaseHistoryItems=history,
                hasMoreElements=False,
                ebonFailed=False,
                orderHistoryFailed=False,
            )
        if url.startswith(dm.SHOP):
            return [
                {"dan": d, "gtin": "4006381333931", "price": "999.99"}
                for d in url.split("/")[-1].split(",")
            ]
        i = int(url.split("/")[-1])
        return dict(
            id=str(i),
            totalAmount=amounts[i],
            discount=discounts[i],
            totalPaybackPoints=13 if not i else 0,
            hasDownloadableReceipt=False,
            bonItems=[
                dict(dan=str(j), description="Original")
                for j in range([1, 2, 1, 1, 3, 10, 10][i])
            ],
        )

    client.get = AsyncMock(side_effect=get)
    for _ in range(2):
        assert (await sync.sync())["status"] == "success"
    receipts = await db.receipts(sync.key)
    assert (
        len(receipts) == 7
        and sum(r["total"] for r in receipts) == 58483
        and sum(r["savings"] for r in receipts) == 7817
    )
    lines = await db.list_rows(s.items)
    assert len(lines) == 28 and all(
        p["price"] is p["total"] is p["quantity"] is None and p["gtin"] for p in lines
    )
    assert len(await db.list_rows(s.catalog_snapshots)) == 10
    assert not await Purchases(db).prices({})
    assert not sync.client.caps.coupons and not sync.client.caps.balance
    assert (await web.original(db, sync.key, "0"))["detail"]["totalPaybackPoints"] == 13
    assert any("," in call.args[0] for call in client.get.await_args_list)
    await Finance(db).budget("Household", "PLN", "household", None, "", 70000, 90)
    assert (await Finance(db).budgets("2026-01", date(2026, 1, 12)))[0][
        "actual"
    ] == 58483
    sync.emit.assert_not_called()


async def test_dm_partial():
    api = dm.Client(None, {})
    api.get = AsyncMock(
        return_value=dict(
            hasMoreElements=True,
            purchaseHistoryItems=[{"dateTimePlaced": "2026-01-01"}],
        )
    )
    with pytest.raises(ValueError, match="uncertain_boundary"):
        await api.page("2026-01-01")
    api.get.return_value = dict(
        hasMoreElements=False, purchaseHistoryItems=[], ebonFailed=True
    )
    assert await api.page("2026-01-01") == ([], None) and api.partial


def fiscal():
    return {
        "lines": [
            {
                "sellLine": {
                    "name": "Tea",
                    "total": 26595,
                    "quantity": "1.125",
                    "unit": "kg",
                    "ean": "4006381333931",
                }
            },
            {"discountLine": {"value": 1428}},
            {"sumInCurrency": {"fiscalTotal": 25167, "totalWithPacks": 25217}},
            {"payment": {"cash": 100, "card": 25117}},
            {"vatSummary": {"vatAmount": 102}},
        ]
    }


async def test_hybrid(db):
    api = AsyncMock()
    api.e_receipt.return_value = fiscal()
    sync = await account(db, "biedronka", Biedronka(api))
    for i in range(6):
        r = await sync.client.detail(
            dict(id=str(i), is_e_receipt_available=True, total_price="252.17")
        )
        await db.save(sync.key, sync.name, r, "mobile")
    entries = [
        dict(
            Id=str(i),
            DateTime="2026-01-01",
            TotalValue="252.17",
            IsElectronicPrintoutRequested=True,
        )
        for i in range(43)
    ]
    portal = web.Portal(None, "test", "biedronka")

    async def fetch(path, **kw):
        if path.endswith("paragons"):
            assert kw["data"]["short"] == "0" and kw["data"]["page"] == "0"
            return {"Receipts": entries, "NumberOfPages": 1}
        if "/json/" in path:
            if int(path.split("/")[-1]) >= 36:
                return "<script>alert('Błąd pobrania pliku')</script>".encode()
            return json.dumps(fiscal()).encode()
        assert "/download/" in path
        return b"<html>not a PDF</html>"

    portal.fetch = fetch
    with patch.object(web.asyncio, "sleep", AsyncMock()):
        await web.backfill(sync, portal)
    assert len(await db.receipts(sync.key, limit=100)) == 43
    result = await db.detail(sync.key, "0")
    assert len(result["items"]) == 1 and len(result["sources"]) == 2
    assert reconcile(result)["difference"] == 0 and reconcile(result)["deposits"] == 50
    assert not (await db.detail(sync.key, "42"))["coverage"]["pdf"]
    assert (await web.original(db, sync.key, "42"))["json_unavailable"]
    r = portal.summary(dict(entries[0], TotalValue="11.00"))
    r.source = "web"
    await db.save(sync.key, sync.name, r, "changed")
    result = await db.detail(sync.key, "0")
    assert result["total"] == 25217 and result["coverage"]["source_conflict"]
    sync.emit.assert_not_called()


async def test_wallet():
    api = AsyncMock()
    api.wallets.return_value = [dict(perspectiv_id="id", balance=3)]
    api.loyalty_actions.return_value = [
        dict(
            id="x",
            wallet_first="id",
            status="active",
            type="CARRIER",
            award1_stickers_value=5,
        )
    ]
    api.wallet_history.side_effect = BiedronkaError(status=503)
    client = Biedronka(api)
    for _ in range(2):
        profile = Profile("test")
        await client.loyalty(profile)
        assert profile.history_unavailable and profile.campaigns[0]["remaining"] == 2
    api.wallet_history.assert_awaited_once()


async def test_http_upgrade():
    from custom_components.basketiq.retailers.biedronka.api import BiedronkaApi

    session = MagicMock()
    upgrade, success = MagicMock(), MagicMock()
    upgrade.__aenter__.return_value.status = 426
    upgrade.__aenter__.return_value.headers = {
        "min-supported-version-android": "99.0.0"
    }

    async def content(size):
        yield b'{"transactions":[]}'

    upgrade.__aenter__.return_value.content.iter_chunked = content
    success.__aenter__.return_value.status = 200
    success.__aenter__.return_value.content_type = "application/json"
    success.__aenter__.return_value.content.iter_chunked = content
    session.request.side_effect = [upgrade, success]
    save = AsyncMock()
    api = BiedronkaApi(session, "test", "test", save_app_version=save)
    api.ensure_fresh_token = AsyncMock()
    assert await api.transactions() == {"transactions": []}
    save.assert_awaited_once_with("99.0.0")
    assert session.request.call_args.kwargs["headers"]["User-Agent"] == "Android/99.0.0"


async def test_returns_storno_and_deposit(db):
    api = AsyncMock()
    api.e_receipt.return_value = {
        "lines": [
            {
                "sellLine": {
                    "name": "A",
                    "quantity": "1.125",
                    "total": 1000,
                    "unit": "kg",
                }
            },
            {"sellLine": {"name": "B", "quantity": "-1", "total": 100}},
            {
                "sellLine": {
                    "name": "C",
                    "isStorno": True,
                    "quantity": "1",
                    "total": 200,
                }
            },
            {"discountLine": {"isPercent": True, "value": 10}},
            {"discountLine": {"value": 15}},
            {"discountSummary": {"discounts": 85}},
            {"vatSummary": {"vatRatesSummary": [{"vatId": "A", "vatAmount": 13}]}},
            {"sumInCurrency": {"fiscalTotal": 615, "totalWithPacks": 565}},
            {"payment": {"cash": 65, "card": 500}},
        ]
    }
    sync = await account(db, "biedronka", Biedronka(api))
    receipt = await sync.client.detail(dict(id="return", is_e_receipt_available=True))
    await db.save(sync.key, sync.name, receipt, "test")
    detail = await db.detail(sync.key, "return")
    assert detail["fiscal_total"] == 615 and detail["total"] == 565
    assert detail["items"][1]["quantity"] == "-1"
    assert reconcile(detail)["returns"] == -300 and reconcile(detail)["difference"] == 0
    assert receipt.adjustments == [
        ("discount", None, 85),
        ("deposit_return", None, -50),
    ]


async def test_lidl_structured_and_html(db):
    client = Lidl(SimpleNamespace(country="PL"))
    data = dict(
        document(),
        itemsLine=[
            {
                "name": "Tea",
                "originalAmount": "45.55",
                "totalAmount": "41.35",
                "discounts": [{"amount": "4.20"}],
            }
        ],
        totalDiscount="4.20",
    )
    receipt = client.parse(dict(id="one", totalAmount="41.35"), data)
    assert len(receipt.items) == 1 and receipt.adjustments == []
    assert receipt.items[0].net == 4135 and receipt.savings == 420
    assert receipt.items[0].quantity is None
    sync = await account(db, "lidl_plus", client)
    await db.save(sync.key, sync.name, receipt, "test")
    assert reconcile(await db.detail(sync.key, "one"))["difference"] == 0
    empty = client.parse(dict(id="one", totalAmount="41.35"), {})
    await db.save(sync.key, sync.name, empty, "retry")
    detail = await db.detail(sync.key, "one")
    assert detail["coverage"]["html"] and len(detail["items"]) == 1


async def test_portal_account_gate(db):
    sync = await account(db, "biedronka", Biedronka(AsyncMock()))
    portal = web.Portal(None, "test", "biedronka")
    portal.page = AsyncMock(return_value=([{"Id": "other"}], None, 1))
    await web.backfill(sync, portal)
    assert (await db.job(sync.key, "web"))["status"] == "account_mismatch"
    assert not await db.receipts(sync.key) and not sync.retry
    sync.client.api.transactions.return_value = {
        "transactions": [{"id": i} for i in range(1, 7)],
        "page_count": 1,
        "next_page": None,
    }
    result, cursor = await sync.client.page(0)
    assert len(result) == 6 and cursor is None


async def test_pdf_content():
    import io

    from pypdf import PdfWriter

    from custom_components.basketiq.retailers.documents import pdf_document

    writer = PdfWriter()
    writer.add_blank_page(width=250, height=200)
    stream = io.BytesIO()
    writer.write(stream)
    assert pdf_document(stream.getvalue())["receiptPdf"]
    assert not pdf_document(b"%PDF-1.6\ninvalid\n%%EOF")
    products = web.printed_products("Tea 0,500kg x 10,00 5,00 B\nBad 2 x 1,00 2,10 C")
    assert len(products) == 1 and products[0].total == 500


async def test_dm_occurrence_forecast(db):
    from custom_components.basketiq.core.models import Product, Receipt

    sync = await account(db, "dm", DM(None))
    async with db.transaction() as conn:
        await put(conn, s.groups, "group", name="Tea")
        await put(conn, s.canonical, "tea", name="Tea", equivalent="group")
        await put(
            conn,
            s.assignments,
            "mapping",
            scope="retailer_product",
            target=uid("dm", "100"),
            canonical="tea",
        )
    for d in (1, 4, 7):
        r = Receipt(
            str(d),
            f"2026-01-0{d}",
            "PLN",
            100,
            [Product("Tea", external="100")],
            {},
            source="ebon",
        )
        await db.save(sync.key, sync.name, r, "test")
    p = Purchases(db)
    assert not await p.predictions(date(2026, 1, 8), {})
    (prediction,) = await p.predictions(date(2026, 1, 8), {}, occurrences=True)
    assert (
        prediction["next_purchase"] == "2026-01-10"
        and "suggested_quantity" not in prediction
    )


async def test_web_indexing_probe(db):
    sync = await account(db, "biedronka", Biedronka(AsyncMock()))
    portal = web.Portal(None, "test", "biedronka")
    first = [dict(Id="a", DateTime="2026-01-01", TotalValue="1")]
    second = [dict(first[0], Id="b")]
    portal.page = AsyncMock(
        side_effect=[(first, None, 2), (first, None, 2), (second, None, 2)]
    )
    portal.detail = AsyncMock(side_effect=ValueError("invalid_response"))
    with patch.object(web, "verify", AsyncMock()):
        await web.backfill(sync, portal)
    assert (await db.job(sync.key, "web"))["status"] == "success"
    assert len(await db.receipts(sync.key)) == 2
    assert [call.args[0] for call in portal.page.await_args_list] == [0, 1, 2]
