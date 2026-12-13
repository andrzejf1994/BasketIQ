import json
from datetime import UTC, date, datetime, timedelta
from fractions import Fraction
from functools import partial
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from custom_components.basketiq.ai import batch_results
from custom_components.basketiq.automation import muted, once
from custom_components.basketiq.core.models import Product, Receipt
from custom_components.basketiq.core.receipt_document import layout, pdf
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.catalog import Catalog
from custom_components.basketiq.database.purchases import Purchases, recurrence
from custom_components.basketiq.database.shopping import Shopping
from custom_components.basketiq.database.store import Store, put, uid
from custom_components.basketiq.external_todo import add, complete, marker
from custom_components.basketiq.retailers.price import current_price

pytestmark = pytest.mark.asyncio


async def test_split_reorders_and_changes_prediction(tmp_path):
    db = await Store.open({"engine": "sqlite"}, tmp_path / "basket.db")
    try:
        catalog = Catalog(db)
        await db.account("one", "rossmann", "Account", None)
        group = await catalog.edit("group", "Tea")
        product = await catalog.edit("product", "Tea", equivalent=group)
        tea = Product("Tea", "1", "piece", total=100, external="sku")
        unrelated = Product("Soap", "1", "piece", total=100, external="soap")
        for day in (1, 5, 9):
            await db.save(
                "one",
                "rossmann",
                Receipt(
                    str(day), f"2026-01-{day:02d}", "PLN", 200, [tea, unrelated], {}
                ),
                str(day),
            )
        await catalog.assign([("retailer_product", uid("rossmann", "sku"), product)])
        split_items = await catalog.split_items(product, 10, 0)
        key = split_items[0]["id"]
        assert (await catalog.similarity(key))[0]["id"] == product
        split = await catalog.split(product, [key], name="Another tea")
        assert split["impact"] == {"PLN": {"amount": 100, "unknown": 0}}
        with pytest.raises(ValueError, match="no longer"):
            await catalog.split(product, [key], name="Duplicate")
        (prediction,) = await Purchases(db).predictions(date(2026, 1, 13), {})
        assert prediction["status"] == "insufficient_data"
        await db.save(
            "one",
            "rossmann",
            Receipt("9", "2026-01-09", "PLN", 200, [unrelated, tea], {}),
            "reordered",
        )
        (line,) = await catalog.split_items(split["destination"], 10, 0)
        assert line["id"] == key and line["name"] == "Tea"
        await catalog.undo_split(split["operation"])
        assert (await Purchases(db).predictions(date(2026, 1, 13), {}))[0][
            "next_purchase"
        ] == "2026-01-13"
        assert not await catalog.split_items(split["destination"], 10, 0)
        moved = await catalog.split(
            product, [key], destination=split["destination"], future=True
        )
        assert moved["lines"] == 3
        await db.save(
            "one", "rossmann", Receipt("13", "2026-01-13", "PLN", 100, [tea], {}), "new"
        )
        assert len(await catalog.split_items(split["destination"], 10, 0)) == 4
        await catalog.undo_split(moved["operation"])
        assert len(await catalog.split_items(product, 10, 0)) == 4
    finally:
        await db.close()


async def test_receipt_documents_and_quiet_hours():
    source = {
        "detail": {
            "printedReceiptHtml": '<table onclick="alert(1)"><tr><td>Milk &amp; tea</td></tr></table>'
            '<script src="remote.js">bad</script><img src="https://example.net">'
            '<svg><script>alert(1)</script></svg><a href="javascript:foo()">Link</a>'
        }
    }
    markup = layout(source)
    assert "<table><tr><td>Milk &amp; tea</td>" in markup
    assert "Link" in markup
    for unsafe in ("onclick", "<script", "<img", "<svg", "javascript:", "remote.js"):
        assert unsafe not in markup
    assert pdf({"receiptPdf": "https://example.net/receipt.pdf"}) is None
    assert pdf({"receiptPdf": "JVBERi0xLjQKJSVFT0Y="}) == "JVBERi0xLjQKJSVFT0Y="
    quiet = {"quiet_start": "22:00", "quiet_end": "07:00"}
    assert muted(datetime(2026, 1, 1, 23), quiet)
    assert muted(datetime(2026, 1, 1, 6), quiet)
    assert not muted(datetime(2026, 1, 1, 7), quiet)


async def test_external_todo_lost_confirmation_and_restart(tmp_path):
    path = tmp_path / "basket.db"
    db = await Store.open({"engine": "sqlite"}, path)
    group = await Catalog(db).edit("group", "Tea")
    async with db.transaction() as conn:
        await put(
            conn,
            s.suggestions,
            "suggestion",
            equivalent=group,
            unit="piece",
            name="Tea",
            quantity="2",
            status="pending",
        )
    entity = "todo.external"
    state = SimpleNamespace(
        entity_id=entity,
        name="External",
        state="1",
        attributes={"supported_features": 1 | 4 | 64},
    )
    entries = [{"uid": "manual", "summary": "Tea", "status": "needs_action"}]
    fail = True

    async def call(domain, action, data, **kwargs):
        nonlocal fail
        assert domain == "todo" and kwargs["target"] == {"entity_id": entity}
        if action == "get_items":
            return {entity: {"items": entries}}
        if action == "add_item":
            entries.append(
                {
                    "uid": "external-id",
                    "summary": data["item"],
                    "status": "needs_action",
                    "description": data["description"],
                }
            )
            if fail:
                fail = False
                raise TimeoutError("Lost write response")
        elif action == "update_item":
            assert data["item"] == "external-id"
            entries[1].update({k: v for k, v in data.items() if k != "item"})

    service = AsyncMock(side_effect=call)
    hass = SimpleNamespace(
        states=SimpleNamespace(
            async_all=lambda domain: [state], get=lambda entity: state
        ),
        services=SimpleNamespace(async_call=service),
    )
    home = SimpleNamespace(
        db=db,
        entry=SimpleNamespace(options={"todo_destinations": {"default": entity}}),
        shopping_list=SimpleNamespace(entity_id="todo.owned"),
    )
    with pytest.raises(TimeoutError):
        await add(hass, home, "suggestion", "2026-01-01")
    await db.close()
    home.db = db = await Store.open({"engine": "sqlite"}, path)
    try:
        assert await add(hass, home, "suggestion", "2026-01-01")
        assert await add(hass, home, "suggestion", "2026-01-01")
        (link,) = await db.list_rows(s.external_todo)
        assert link["item_uid"] == "external-id"
        async with db.transaction() as conn:
            await put(
                conn, s.external_todo, "suggestion", created="2026-01-01T10:00:00+00:00"
            )
        await db.account("one", "rossmann", "Account", None)
        catalog = Catalog(db)
        product = await catalog.edit("product", "Tea", equivalent=group)
        for day in (2, 3):
            purchased = f"2026-01-0{day}T08:00:00+00:00"
            await db.save(
                "one",
                "rossmann",
                Receipt(
                    str(day),
                    purchased,
                    "PLN",
                    50,
                    [
                        Product("Tea", "1", "piece", total=50),
                    ],
                    {},
                ),
                str(day),
            )
            (line,) = (await db.detail("one", str(day)))["items"]
            await catalog.assign([("item", line["id"], product)])
            await Shopping(db).complete_purchased(
                group, date(2026, 1, day), partial(complete, hass)
            )
            if day == 2:
                assert entries[1]["description"] == f"1 piece\n{marker('suggestion')}"
                assert entries[1]["status"] == "needs_action"
        assert entries[1]["status"] == "completed"
        assert (await db.list_rows(s.suggestions))[0]["status"] == "purchased"
        assert entries[0]["status"] == "needs_action"
        assert sum(call.args[1] == "add_item" for call in service.call_args_list) == 1
    finally:
        await db.close()


async def test_seasonality_and_partial_ai_results():
    first = date(2026, 6, 1)
    recent = {first + timedelta(days=14 * i): Fraction(1) for i in range(8)}
    now = date(2026, 10, 1)
    assert "seasonal_years" not in recurrence(recent, now)
    prior = {
        date(year, 9, 1) + timedelta(days=6 * i): Fraction(1)
        for year in (2024, 2025)
        for i in range(4)
    }
    # The latest purchase is in September, selecting the matching calendar quarter.
    result = recurrence({**recent, **prior}, now)
    assert result["seasonal_years"] == [2024, 2025]
    assert result["typical_interval_days"] == {"numerator": 7, "denominator": 1}
    suggestion = dict(
        normalized_name="Tea",
        product_type=None,
        category=None,
        group=None,
        explanation="Common label",
        model_confidence=0.9,
    )
    assert batch_results(
        {
            "results": [
                {"index": 0, **suggestion},
                {"index": 1, **suggestion},
                {"index": 1, **suggestion},
                {"index": 2, "model_confidence": -3},
            ]
        },
        3,
    ) == {0: suggestion}


async def test_current_price_respects_lock_and_does_not_infer_regular_price():
    from asyncio import Lock

    lock = Lock()

    async def product(operation, **params):
        assert lock.locked() and operation == "product_price"
        assert params == {"store_code": "123", "ean": "5900000000000"}
        return {"price": "4.99", "available": True}

    sync = SimpleNamespace(
        lock=lock, stopped=False, retry=None, client=SimpleNamespace(product=product)
    )
    row = await current_price(sync, "123", "5900000000000")
    assert row["current"] == 499 and row["regular"] is None and row["available"] is True
    assert datetime.fromisoformat(row["observed"]).tzinfo == UTC


async def test_notification_claim_is_durable(tmp_path):
    path = tmp_path / "basket.db"
    db = await Store.open({"engine": "sqlite"}, path)
    hass = SimpleNamespace(bus=Mock())
    await once(hass, db, "price_decrease", "receipt1:product1", {"change": -31})
    await db.close()
    db = await Store.open({"engine": "sqlite"}, path)
    try:
        await once(hass, db, "price_decrease", "receipt1:product1", {"change": -31})
        hass.bus.async_fire.assert_called_once()
    finally:
        await db.close()


async def test_batch_queue_retries_invalid_results_individually(tmp_path, monkeypatch):
    from asyncio import Lock

    from custom_components.basketiq import ai

    db = await Store.open({"engine": "sqlite"}, tmp_path / "basket.db")
    try:
        await db.account("one", "rossmann", "Account", None)
        await db.save(
            "one",
            "rossmann",
            Receipt(
                "1",
                "2026-01-01",
                "PLN",
                3,
                [
                    Product("Tea", "1", "piece", total=1),
                    Product("Bread", "1", "piece", total=2),
                ],
                {},
            ),
            "prime",
        )
        keys = [row["id"] for row in (await db.detail("one", "1"))["items"]]
        result = dict(
            normalized_name="Known label",
            product_type=None,
            category=None,
            group=None,
            explanation="Example",
            model_confidence=0.8,
        )
        provider = AsyncMock(
            side_effect=[
                SimpleNamespace(
                    data={
                        "results_json": json.dumps(
                            [{"index": 0, **result}, {"index": 1}]
                        )
                    }
                ),
                SimpleNamespace(data=result),
            ]
        )
        monkeypatch.setattr(ai, "async_generate_data", provider)
        hass = SimpleNamespace(states=SimpleNamespace(get=lambda entity: True))
        home = SimpleNamespace(db=db, ai_lock=Lock())
        await ai.enqueue(home, "ai_task.test", keys, 2)
        await ai.process_queue(hass, home)
        assert sorted(row["status"] for row in await db.list_rows(s.ai_queue)) == [
            "done",
            "queued",
        ]
        await ai.process_queue(hass, home)
        assert {row["status"] for row in await db.list_rows(s.ai_queue)} == {"done"}
        assert provider.await_count == 2
        assert (
            provider.call_args.kwargs["task_name"] == "BasketIQ product classification"
        )
        assert not await db.list_rows(s.assignments)
    finally:
        await db.close()


async def test_shrinkflation_uses_exact_unit_prices_and_explicit_confirmation(tmp_path):
    db = await Store.open({"engine": "sqlite"}, tmp_path / "basket.db")
    try:
        await db.account("one", "rossmann", "Account", None)
        catalog = Catalog(db)
        product = await catalog.edit("product", "Tea")
        for day, size, charge in ((1, "500", 400), (9, "400", 399)):
            code = f"sku{day}"
            key = uid("rossmann", code)
            await db.save(
                "one",
                "rossmann",
                Receipt(
                    str(day),
                    f"2026-01-{day:02d}",
                    "PLN",
                    charge,
                    [
                        Product(
                            "Tea",
                            "1",
                            "piece",
                            total=charge,
                            external=code,
                            brand="Example",
                        ),
                    ],
                    {},
                ),
                code,
            )
            async with db.transaction() as conn:
                await put(conn, s.packages, key, size=size, unit="g", count=1)
            await catalog.assign([("retailer_product", key, product)])
        (suspect,) = await Purchases(db).shrinkflation({})
        assert suspect["status"] == "suspected_shrinkflation"
        assert suspect["old_price"] == {"numerator": 800, "denominator": 1}
        assert suspect["new_price"] == {"numerator": 1995, "denominator": 2}
        async with db.transaction() as conn:
            await put(conn, s.package_successors, suspect["id"], stamp="2026-01-10")
        (confirmed,) = await Purchases(db).shrinkflation({})
        assert confirmed["status"] == "confirmed_reduction"
    finally:
        await db.close()


async def test_incremental_price_and_spending_alerts_respect_rules(tmp_path):
    from custom_components.basketiq.purchase_alerts import purchase_alerts

    db = await Store.open({"engine": "sqlite"}, tmp_path / "basket.db")
    try:
        account = "one"
        await db.account(account, "rossmann", "Account", None)
        for day in (1, 3, 5, 7, 9, 10):
            cost = 250 if day == 10 else 100
            await db.save(
                account,
                "rossmann",
                Receipt(
                    str(day),
                    f"2026-01-{day:02d}",
                    "PLN",
                    cost,
                    [
                        Product("Tea", "1", "piece", total=cost, external="sku"),
                    ],
                    {},
                ),
                str(day),
            )
        receipt = await db.detail(account, "10")
        labels = {kind async for kind, _, _ in purchase_alerts(db, receipt, {})}
        assert labels == {"price_increase", "unusual_spending"}
        line = receipt["items"][0]["id"]
        await Catalog(db).rule("item", line, "notifications", False)
        assert not [
            kind
            async for kind, _, _ in purchase_alerts(
                db, receipt, {"thresholds": {"spending": 200}}
            )
        ]
    finally:
        await db.close()
