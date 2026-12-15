import asyncio
import base64
import json
from decimal import Decimal
from time import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import parse_qs, urlsplit

import pytest
from test_mobile import account, response
from test_mobile import db as db

from custom_components.basketiq.coordinator import Coordinator
from custom_components.basketiq.core.reconcile import reconcile
from custom_components.basketiq.core.sync_errors import describe_error
from custom_components.basketiq.retailers import action, dm, graphql
from custom_components.basketiq.retailers.adapters import Action, Lidl
from custom_components.basketiq.retailers.lidl_plus.exceptions import LidlPlusError

pytestmark = pytest.mark.asyncio


def amount(minor):
    return f"{minor / 100:.2f}"


def item(gross, *, reverse=False, code="001", qty="1", unit=None):
    price = amount(gross) if unit is None else unit
    span = f'<span class="article" data-art-id="{code}" data-art-quantity="{qty}" data-unit-price="{price}">'
    named = f"{span}Synthetic product</span>"
    numeric = f"{span}{qty}{'kg' if unit else ''} x {price} {amount(gross)} A</span>"
    return numeric + named if reverse else named + numeric


@pytest.mark.parametrize(
    ("gross", "discount", "balance", "paid"),
    [
        (2196, 300, 0, 1896),
        (9744, 0, 200, 9944),
        (18302, 916, 50, 17436),
        (2673, 0, -50, 2623),
        (11287, 0, 300, 11587),
        (6955, 0, 50, 7005),
        (29343, 4703, 50, 24690),
        (3405, 0, -50, 3355),
    ],
)
async def test_lidl_audit_reconciliation(db, gross, discount, balance, paid):
    client = Lidl(SimpleNamespace(country="PL"))
    sync = await account(db, "lidl_plus", client)
    # The first synthetic receipt contains two real identical items in reversed row order.
    markup = (
        item(gross, reverse=True) if balance else item(gross // 2, reverse=True) * 2
    )
    if discount:
        markup += f'<span class="discount">Rabat -{amount(discount)}</span>'
    if balance:
        markup += (
            f'<div id="purchase_summary"><span>Opakowania i zwroty razem '
            f"<b>{amount(balance)}</b></span></div>"
        )
    receipt = client.parse(
        {"id": "test", "totalAmount": amount(paid)},
        {"totalAmount": 0, "htmlPrintedReceipt": markup},
    )
    assert receipt.total == paid and sum(line.total for line in receipt.items) == gross
    assert receipt.savings == (discount or None)
    if balance:
        assert receipt.adjustments == [("packaging_balance", None, balance)]
    if discount:
        assert receipt.items[-1].net == receipt.items[-1].total - discount
    await db.save(sync.key, sync.name, receipt, "test")
    assert reconcile(await db.detail(sync.key, "test"))["status"] == "reconciled"


async def test_lidl_printed_weight_return_and_legacy_summary():
    client = Lidl(SimpleNamespace(country="PL"))
    receipt = client.parse(
        {"id": "test"},
        {
            "totalAmount": "-3.72",
            "htmlPrintedReceipt": item(-372, qty="-0.534", unit="6.99"),
        },
    )
    assert receipt.total == -372
    line = receipt.items[0]
    assert (line.quantity, line.unit, line.total, line.refund) == (
        "-0.534",
        "kg",
        -372,
        True,
    )
    summary = client.parse({"id": "old", "total_price": "4.85"}, {"totalAmount": 0})
    assert summary.total == 485 and not summary.items
    assert client.parse({"id": "zero", "totalAmount": 0}, {}).total == 0
    assert client.parse({"id": "missing"}, {"totalAmount": 0}).total is None

    net_only = client.parse(
        {"id": "net", "totalAmount": "3.20"},
        {
            "itemsLine": [
                {"name": "Fixture", "totalAmount": "3.20", "totalDiscount": "0.80"}
            ]
        },
    )
    assert net_only.savings == 80 and not net_only.adjustments
    assert (net_only.items[0].total, net_only.items[0].net) == (None, 320)
    returned = client.parse(
        {"id": "return", "totalAmount": "-3.20"},
        {
            "itemsLine": [
                {"name": "Fixture", "originalAmount": "-4.00", "totalAmount": "-3.20"}
            ]
        },
    )
    assert returned.items[0].net == -320 and returned.items[0].refund


async def test_lidl_legacy_checkpoint_six_windows_overlap_and_http_400(db, monkeypatch):
    api = AsyncMock(country="PL")
    client = Lidl(api)
    sync = await account(db, "lidl_plus", client)
    api.loyalty_id.return_value = "test"
    api.tickets.side_effect = lambda offset: [
        {"id": "overlap", "totalAmount": "4.00"},
        {"id": str(offset), "totalAmount": "1.00"},
    ]
    api.ticket.return_value = {}
    await db.job(sync.key, "history", status="limited", count=300, cursor=1)
    monkeypatch.setattr(
        "custom_components.basketiq.core.sync.asyncio.sleep", AsyncMock()
    )
    await sync.sync(historical=True)
    assert [call.args[0] for call in api.tickets.await_args_list] == list(range(6))
    assert api.ticket.await_count == 7
    assert len(await db.receipts(sync.key)) == 7
    assert (await db.job(sync.key, "history"))["duplicates"] == 5
    sync.emit.assert_not_called()
    api.tickets.side_effect = LidlPlusError("http_400", status=400)
    result = await sync.sync(historical=True)
    assert result["errors"]["history"]["http_status"] == 400
    assert (await db.job(sync.key, "history"))["status"] == "partial_history"


def capture():
    return {
        "url": dm.CAPTURE,
        "cookies": dict.fromkeys(dm.COOKIE_NAMES, "fixture-secret"),
    }


@pytest.mark.parametrize("purchase_url", [dm.PURCHASES, dm.CAPTURE])
async def test_dm_verified_flow_session_rotation_and_restart(monkeypatch, purchase_url):
    requests = []
    state = None

    def request(method, url, **kwargs):
        nonlocal state
        requests.append((method, url, kwargs))
        if method == "GET":
            params = parse_qs(urlsplit(url).query)
            state = params["state"][0]
            assert params["prompt"] == ["none"] and params["code_challenge_method"] == [
                "S256"
            ]
            return response(
                b'<form method="post" action="/dm-pl/oauth-authorize">'
                b'<input type="hidden" name="token" value="opaque">'
                b'<input type="hidden" name="state" value="form-state"></form>'
            )
        assert kwargs["data"] == {"token": "opaque", "state": "form-state"}
        redirect = response(b"", status=302)
        redirect.__aenter__.return_value.headers = {
            "Location": f"{dm.REDIRECT}?code=fixture&state={state}"
        }
        return redirect

    def session(*, cookie_jar, timeout):
        assert len(cookie_jar.filter_cookies(dm.URL(dm.AUTHORIZE))) == 6
        assert not cookie_jar.filter_cookies(dm.URL(dm.PURCHASES))
        cookie = dm.SimpleCookie()
        cookie["ssm"] = "rotated"
        cookie["ssm"]["path"] = "/"
        cookie["ssm"]["max-age"] = 600
        cookie_jar.update_cookies(cookie, dm.URL(dm.AUTHORIZE))
        browser = MagicMock()
        browser.__aenter__.return_value = SimpleNamespace(request=request)
        return browser

    monkeypatch.setattr(dm, "ClientSession", session)
    claims = base64.urlsafe_b64encode(b'{"customerId":"fixture"}').decode()
    token = AsyncMock(return_value={"access_token": f"x.{claims}.x", "expires_in": 150})
    monkeypatch.setattr(dm, "request", token)
    first = await dm.renew_sso(
        None, dm.capture_session({**capture(), "url": purchase_url})
    )
    assert first["user_id"] == "fixture"
    assert first["sso_cookies"]["ssm"]["value"] == "rotated"
    assert first["sso_cookies"]["ssm"]["expiry"] > time()
    saved = AsyncMock()
    restarted = dm.Client(None, json.loads(json.dumps({**first, "expiry": 0})), saved)
    await asyncio.gather(restarted.ensure_token(), restarted.ensure_token())
    assert token.await_count == 2 and saved.await_count == 1
    assert requests[0][1] != requests[2][1]
    with pytest.raises(dm.Expired, match="account_mismatch"):
        await dm.renew_sso(None, first["sso_cookies"], "different")
    assert saved.await_count == 1


async def test_dm_capture_and_silent_reauth_errors():
    for url in (
        dm.PURCHASES + "/other",
        dm.CAPTURE + "-fake",
        "https://evil.invalid/purchases",
    ):
        with pytest.raises(dm.Expired, match="invalid_auth"):
            dm.capture_session({**capture(), "url": url})
    with pytest.raises(dm.Expired, match="invalid_auth"):
        dm.capture_session({**capture(), "cookies": {"ssm": "fixture-secret"}})
    session = MagicMock()
    for location, exc, code in (
        (
            dm.REDIRECT + "?error=consent_required&state=state",
            dm.Expired,
            "unauthorized",
        ),
        (
            dm.REDIRECT + "?code=fixture-secret&state=wrong",
            ValueError,
            "invalid_response",
        ),
        ("https://evil.invalid/?code=fixture-secret", ValueError, "invalid_response"),
    ):
        redirect = response(b"", status=302)
        redirect.__aenter__.return_value.headers = {"Location": location}
        session.reset_mock()
        session.request.return_value = redirect
        with pytest.raises(exc, match=code) as error:
            await dm.silent_code(session, dm.AUTHORIZE, "state")
        assert "fixture-secret" not in str(error.value)
        session.request.assert_called_once()
    expired = {name: {"value": "fixture", "expiry": 1} for name in dm.COOKIE_NAMES}
    client = dm.Client(
        None, {"expiry": 0, "user_id": "test", "sso_cookies": expired}, AsyncMock()
    )
    with pytest.raises(dm.Expired):
        await client.ensure_token()
    assert client.reauth_required
    client.save.assert_not_called()


@pytest.mark.parametrize(
    ("status", "code", "category"),
    [
        (200, "graphql_error", "api_failure"),
        (400, "partial_graphql", "api_failure"),
        (200, "unauthorized", "authentication_failure"),
        (503, "http_503", "api_failure"),
        (403, "invalid_response", "api_failure"),
    ],
)
async def test_action_status_and_safe_error_classification(status, code, category):
    session = MagicMock()
    errors = [{"message": "fixture-secret"}]
    if code == "unauthorized":
        errors[0]["extensions"] = {"code": "TOKEN_EXPIRED"}
    body = {"errors": errors}
    if code == "partial_graphql":
        body["data"] = {"receipt": None}
    session.request.return_value = response(json.dumps(body).encode(), status=status)
    session.request.return_value.__aenter__.return_value.headers = {}
    if status == 403:
        session.request.return_value.__aenter__.return_value.content_type = "text/html"
    client = action.Client(session, {"access_token": "fixture"})
    with pytest.raises((ValueError, graphql.LoginRequired)) as error:
        await client.page(0)
    detail = describe_error(error.value, "receipts", 0)
    assert (detail["http_status"], detail["code"], detail["category"]) == (
        status,
        code,
        category,
    )
    assert "fixture-secret" not in str(detail)
    assert client.rejected == (category == "authentication_failure")


async def test_action_partial_detail_does_not_advance_history_checkpoint(
    db, monkeypatch
):
    api = action.Client(None, {"user_id": "test"})
    summary = {"id": "current", "price": {"currency": "PLN", "total": "1.20"}}
    api.page = AsyncMock(return_value=([summary], "next"))
    api.detail = AsyncMock(side_effect=graphql.ActionResponseError("partial_graphql"))
    sync = await account(db, "action", Action(api))
    await db.job(sync.key, "history", cursor="previous", count=14)
    monkeypatch.setattr(
        "custom_components.basketiq.core.sync.asyncio.sleep", AsyncMock()
    )
    result = await sync.sync(historical=True)
    assert result["status"] != "success"
    assert result["errors"]["history"]["stage"] == "receipt_details"
    job = await db.job(sync.key, "history")
    assert (job["status"], job["cursor"]) == ("partial_history", "previous")
    assert (await db.detail(sync.key, "current"))["total"] == 120
    sync.emit.assert_not_called()


async def test_lidl_history_refetches_and_repairs_missing_raw_detail(db, monkeypatch):
    api = AsyncMock(country="PL")
    client = Lidl(api)
    sync = await account(db, "lidl_plus", client)
    api.loyalty_id.return_value = "test"
    summary = {"id": "test", "totalAmount": "4.00"}
    old = client.parse(summary, {"htmlPrintedReceipt": item(400) * 2})
    old.raw = {"summary": summary}
    old.parser = 2
    await db.save(sync.key, sync.name, old, "old")
    original = await db.detail(sync.key, "test")
    api.tickets.side_effect = lambda offset: [summary] if offset == 0 else []
    api.ticket.return_value = {"htmlPrintedReceipt": item(400)}
    monkeypatch.setattr(
        "custom_components.basketiq.core.sync.asyncio.sleep", AsyncMock()
    )
    for _ in range(2):
        assert (await sync.sync(historical=True))["status"] == "success"
        current = await db.detail(sync.key, "test")
        assert current["id"] == original["id"]
        assert [line["id"] for line in current["items"]] == [original["items"][0]["id"]]
    api.ticket.assert_awaited_once()
    sync.emit.assert_not_called()


async def test_action_weekly_failure_preserves_completed_receipts_and_retries(db):
    summary = {"id": "test", "price": {"currency": "PLN", "total": "1.20"}}
    api = action.Client(None, {"user_id": "test"})
    api.page = AsyncMock(return_value=([summary], None))
    api.detail = AsyncMock(
        return_value=action.parse(
            summary,
            {
                **summary,
                "products": [
                    {"description": "Fixture", "code": "001", "totalPrice": "1.20"}
                ],
            },
        )
    )
    api.enrich = AsyncMock(side_effect=[ValueError("operation_unavailable"), None])
    api.weekly = AsyncMock(side_effect=[ValueError("operation_unavailable"), {}])
    sync = await account(db, "action", Action(api))
    partial = await sync.sync()
    assert partial["status"] == "partial"
    assert set(partial["errors"]) == {"catalog", "weekly"}
    assert (await db.job(sync.key, "current"))["status"] == "partial"
    assert (await db.detail(sync.key, "test"))["total"] == 120
    assert (await sync.sync())["status"] == "success"
    api.detail.assert_awaited_once()
    assert api.enrich.await_count == 2 and api.weekly.await_count == 2
    sync.emit.assert_not_called()

    api.page.side_effect = TimeoutError()
    failed = await sync.sync()
    assert failed["status"] == "api_failure"

    async def executor(function, *args):
        return function(*args)

    coordinator = SimpleNamespace(
        sync=sync,
        key=sync.key,
        db=db,
        enabled=True,
        currency="PLN",
        entry=SimpleNamespace(data={}),
        hass=SimpleNamespace(
            data={"basketiq": {"accounts": {}}}, async_add_executor_job=executor
        ),
    )
    coordinator.calculate = lambda *args: Coordinator.calculate(coordinator, *args)
    cached = await Coordinator.summary(coordinator)
    assert cached["spending"] == Decimal("1.2") and cached["receipts"] == 1
    assert cached["connected"] and cached["problems"]
    coordinator.entry.data["login_required"] = True
    assert (await Coordinator.summary(coordinator))["connected"] is False
