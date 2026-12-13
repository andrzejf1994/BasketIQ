from asyncio import Lock
from datetime import date
from fractions import Fraction
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import probatio as vol
import pytest
import sqlalchemy as sa

from custom_components.basketiq.ai import SUGGESTION, read_receipt_image
from custom_components.basketiq.automation import once
from custom_components.basketiq.core.models import Coupon
from custom_components.basketiq.core.receipt_document import extract
from custom_components.basketiq.core.reconcile import allocate_discount
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.catalog import Catalog
from custom_components.basketiq.database.finance import Finance
from custom_components.basketiq.database.imports import MANUAL, import_receipts, parse
from custom_components.basketiq.database.offers import Offers
from custom_components.basketiq.database.purchases import (
    Purchases,
    normalized,
    recurrence,
)
from custom_components.basketiq.database.shopping import Shopping
from custom_components.basketiq.database.store import Store, uid


@pytest.mark.asyncio
async def test_catalog_finance_shopping(tmp_path):
    path = tmp_path / "basket.db"
    db = await Store.open({"engine": "sqlite"}, path)
    purchases = parse(
        """[
      {"external":"1","purchased":"2026-01-01","currency":"PLN","total":102,
       "items":[{"name":"Milk","quantity":"1","unit":"l","total":100}],
       "adjustments":[{"kind":"deposit","amount":2}]},
      {"external":"2","purchased":"2026-01-05","currency":"EUR","total":95,
       "items":[{"name":"Milk","quantity":"1000","unit":"ml","total":100}],
       "adjustments":[{"kind":"discount","amount":-5}]},
      {"external":"3","purchased":"2026-01-09","currency":"PLN","total":298,
       "items":[{"name":"Milk","quantity":"3","unit":"l","total":300},
                {"name":"Bottle","quantity":"1","unit":"piece","total":2,"refund":true}]}
    ]""",
        "json",
    )
    assert await import_receipts(db, purchases) == {"imported": 3}
    assert await import_receipts(db, purchases) == {"imported": 0}
    catalog = Catalog(db)
    await catalog.seed_categories()
    with pytest.raises(ValueError, match="cycle"):
        await catalog.edit("category", "Food", "food", parent="dairy")
    group = await catalog.edit("group", "Milk")
    product = await catalog.edit("product", "Milk", category="dairy", equivalent=group)
    assert len(await catalog.receipts({"search": "milk"}, 20, 0, "newest")) == 3
    assert await catalog.receipts({"search": "%"}, 20, 0, "newest") == []
    (bottle,) = await catalog.receipts({"search": "bottle"}, 20, 0, "newest")
    assert bottle["external"] == "3"
    filtered = await Finance(db).summary({"search": "bottle"})
    (spending,) = filtered["currency_totals"]
    assert spending["actual_paid"] == 298
    ids = [uid(uid(MANUAL, external), 0) for external in ("1", "2", "3")]
    await catalog.assign([("item", item, product) for item in ids])
    assert len(await catalog.receipts({"category": "dairy"}, 20, 0, "newest")) == 3
    await catalog.rule("retailer", "manual", "spending", False)
    await catalog.rule("product", product, "spending", True)
    assert (await catalog.effective_rule(ids[0], "spending"))["scope"] == "product"
    await db.coupon_state(MANUAL, [Coupon("offer", "Offer", "available", None)])
    offers = Offers(db)
    (offer,) = await offers.list(MANUAL, 25, 0)
    assert offer["matches"] == []
    await offers.link(offer["id"], "category", "dairy", True)
    (match,) = await offers.for_groups({group})
    assert match["id"] == offer["id"]
    assert await offers.permits_automatic(MANUAL, offer["id"])
    await catalog.rule("household", "household", "coupon_auto", True)
    assert not await offers.permits_automatic(MANUAL, offer["id"])
    await catalog.rule("category", "dairy", "coupon_auto", True)
    assert await offers.permits_automatic(MANUAL, offer["id"])
    hass = SimpleNamespace(bus=Mock())
    await once(hass, db, "unmapped_product", "receipt", {"count": 1})
    await once(hass, db, "unmapped_product", "receipt", {"count": 1})
    hass.bus.async_fire.assert_called_once()
    summary = await Finance(db).summary({})
    by_currency = {row["currency"]: row for row in summary["currency_totals"]}
    assert by_currency["PLN"]["actual_paid"] == 400
    assert by_currency["PLN"]["median_basket"] == {"numerator": 200, "denominator": 1}
    assert by_currency["EUR"]["actual_paid"] == 95
    by_currency = {row["currency"]: row for row in summary["expenditure"]}
    assert by_currency["PLN"]["analyzed_expenditure"] == 400
    assert by_currency["PLN"]["excluded_expenditure"] == -2
    finance = Finance(db)
    await finance.budget("Milk", "PLN", "product", product, "", 1000, 80)
    await finance.budget("January milk", "PLN", "product", product, "2026-01", 500, 70)
    budgets = await finance.budgets("2026-01", date(2026, 1, 21))
    assert len(budgets) == 1 and budgets[0]["remaining"] == 100
    prices = await Purchases(db).prices({"product": product})
    assert {row["unit"] for row in prices} == {"l"}
    (prediction,) = await Purchases(db).predictions(date(2026, 1, 21), {})
    assert prediction["next_purchase"] == "2026-01-21"
    (index,) = await Purchases(db).price_index(
        {"currency": "PLN", "start": "2026-01-09", "end": "2026-01-09"},
        "2026-01-01",
        "2026-01-01",
    )
    assert index["index"] == {"numerator": 100, "denominator": 1}
    await Purchases(db).stock_override(group, "l", "0", "2026-01-10", None)
    (adjusted,) = await Purchases(db).predictions(date(2026, 1, 21), {})
    assert adjusted["next_purchase"] == "2026-01-10"
    await Purchases(db).stock_override(group, "l", None, "2026-01-10", None)
    shop = Shopping(db)
    await shop.generate(date(2026, 1, 21))
    (suggestion,) = await db.list_rows(s.suggestions)
    await shop.feedback([suggestion["id"]], "added", "2026-01-21")
    await db.close()
    db = await Store.open({"engine": "sqlite"}, path)
    try:
        shop = Shopping(db)
        await shop.generate(date(2026, 1, 21))
        await shop.feedback([suggestion["id"]], "added", "2026-01-21")
        (item,) = await db.list_rows(s.todo_items)
        (updated,) = await db.list_rows(s.suggestions)
        assert updated["todo_id"] == item["id"]
        assert updated["status"] == "added"
        async with db.transaction() as conn:
            await conn.execute(
                s.todo_items.update().values(created="2026-01-21T07:00:00+00:00")
            )
        for index, expected in ((4, False), (5, True)):
            later = parse(
                f'{{"external":"{index}","purchased":"2026-01-{index + 18}T08:00:00+00:00",'
                '"currency":"PLN","total":20,"items":['
                '{"name":"Milk","quantity":"500","unit":"ml","total":20}]}',
                "json",
            )
            await import_receipts(db, later)
            await Catalog(db).assign(
                [("item", uid(uid(MANUAL, str(index)), 0), product)]
            )
            assert await shop.complete_purchased(group, date(2026, 1, 24)) is expected
        assert (await db.list_rows(s.todo_items))[0]["status"] == "completed"
        await once(hass, db, "unmapped_product", "receipt", {"count": 1})
        hass.bus.async_fire.assert_called_once()
        offers = Offers(db)
        await offers.link(offer["id"], "category", "dairy", False)
        assert not await offers.for_groups({group})
        changes = await db.list_rows(s.mapping_log)
        change = next(
            row for row in changes if row["assignment"] == uid("item", ids[0])
        )
        await Catalog(db).undo(change["id"])
        with pytest.raises(ValueError, match="newer mapping"):
            await Catalog(db).undo(change["id"])
        assert (await db.detail(MANUAL, "3"))["items"][0]["name"] == "Milk"
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_revision_two_restore_and_upgrade(tmp_path):
    path = tmp_path / "old.db"
    db = await Store.open({"engine": "sqlite"}, path)
    await import_receipts(
        db,
        parse(
            '{"external":"1","purchased":"2026-01-01","currency":"PLN","total":1,'
            '"items":[{"name":"Tea","quantity":"1","unit":"piece","total":2}],'
            '"adjustments":[{"kind":"discount","amount":-1}]}',
            "json",
        ),
    )
    snapshot = await db.snapshot()
    async with db.transaction() as conn:
        for tables in reversed(tuple(s.MIGRATIONS.values())):
            for table in reversed(tables):
                await conn.run_sync(table.drop)
                snapshot.pop(table.name)
        await conn.execute(sa.update(s.version).values(revision=2))
    snapshot[s.version.name][0]["revision"] = 2
    await db.close()
    db = await Store.open({"engine": "sqlite"}, path)
    target = await Store.open({"engine": "sqlite"}, tmp_path / "restored.db")
    try:
        await target.restore(snapshot)
        assert await db.snapshot() == await target.snapshot()
        assert (await db.list_rows(s.line_discounts))[0]["amount"] == 1
    finally:
        await db.close()
        await target.close()


def test_reconciliation_and_compatible_units():
    assert allocate_discount(2, [1, 1, 1]) == [1, 1, 0]
    assert normalized("1000", "ml") == (Fraction(1), "l")
    assert normalized("1", "box") is None
    assert normalized("NaN", "kg") is None
    assert (
        recurrence({date(2026, 1, 1): Fraction(1)}, date(2026, 1, 3))["status"]
        == "insufficient_data"
    )
    with pytest.raises(ValueError, match="reconcile"):
        parse(
            "external,purchased,currency,total,name,quantity,unit,line_total\n1,2026-01-01,PLN,101,Tea,1,piece,100",
            "csv",
        )


def test_ai_output_validation():
    result = {
        "normalized_name": "Milk",
        "product_type": None,
        "category": "Dairy",
        "group": "Milk",
        "explanation": "Label gives the product name",
        "model_confidence": 0.6,
    }
    assert SUGGESTION(result)["product_type"] is None
    with pytest.raises(vol.Invalid):
        SUGGESTION({**result, "gtin": "4000000000000"})
    with pytest.raises(vol.Invalid):
        SUGGESTION({**result, "model_confidence": 1.01})


def test_receipt_html_text_extraction():
    document = {
        "detail": {
            "htmlPrintedReceipt": (
                "<head><title>Hidden</title></head><body><p>Tea 2.50</p>"
                '<script>malicious()</script><img src="https://invalid.example/" onerror="malicious()">'
                "<p>token=private</p><p>&lt;img&gt;</p></body>"
            )
        }
    }
    assert extract(document) == "Tea 2.50\n[redacted]\n<img>"


@pytest.mark.asyncio
async def test_ai_receipt_draft_is_validated_without_committing():
    draft = {
        "purchased": "2026-01-03",
        "currency": "PLN",
        "total": 123,
        "items": [
            {
                "name": "Tea",
                "unit": "piece",
                "quantity": "1",
                "total": 123,
                "refund": False,
            }
        ],
        "adjustments": [],
    }
    home = SimpleNamespace(ai_lock=Lock())
    provider = AsyncMock(
        side_effect=[
            SimpleNamespace(data=draft),
            SimpleNamespace(data={**draft, "total": 124}),
        ]
    )
    with patch("custom_components.basketiq.ai.async_generate_data", provider):
        for expected in (True, False):
            result = await read_receipt_image(
                object(),
                home,
                "ai_task.example",
                "media-source://media_source/local/receipt.png",
                None,
            )
            assert result["valid"] is expected
            assert "image-" in result["draft"]
        with pytest.raises(ValueError, match="local media identifier"):
            await read_receipt_image(
                object(),
                home,
                "ai_task.example",
                "media-source://media_source/local/../receipt.png",
                None,
            )
    assert provider.await_count == 2
    assert (
        provider.await_args.kwargs["attachments"][0]["media_content_type"]
        == "image/png"
    )


@pytest.mark.asyncio
async def test_polish_upgrade_and_catalog_search(tmp_path):
    from custom_components.basketiq.ai import POLISH_LABELS, prefer_existing

    db = await Store.open({"engine": "sqlite"}, tmp_path / "upgrade.db")
    try:
        catalog = Catalog(db)
        await catalog.edit("category", "Food", "food")
        await catalog.edit("category", "Dairy", "dairy", parent="food")
        await catalog.edit("category", "My bread", "bakery", parent="food")
        await catalog.edit("category", "Fruit", "fruit", parent="food", archived=True)
        custom = await catalog.edit("category", "Dairy")
        group = await catalog.edit("group", "mleko")
        product = await catalog.edit(
            "product", "Mleko pełne", category="dairy", equivalent=group
        )
        await catalog.seed_categories()
        state = await db.snapshot()
        await catalog.seed_categories()
        assert await db.snapshot() == state
        directory = await catalog.directory()
        names = {r["id"]: r["name"] for r in directory["categories"]}
        assert names["food"] == "Żywność"
        assert names["dairy"] == "Nabiał i jaja"
        assert names["bakery"] == "My bread"
        assert names["fruit"] == "Fruit"
        assert names[custom] == "Dairy"
        assert [
            r["id"] for r in directory["groups"] if r["name"].casefold() == "mleko"
        ] == [group]
        assert "Masło" in {r["name"] for r in directory["groups"]}
        assert "Polish" in POLISH_LABELS
        async with db.transaction() as conn:
            match = await prefer_existing(
                conn,
                dict(
                    normalized_name="mleko pełne",
                    category="Dairy",
                    group="Milk",
                ),
            )
            assert match == dict(
                normalized_name="Mleko pełne", category="Nabiał i jaja", group="mleko"
            )
        await import_receipts(
            db,
            parse(
                '[{"external":"1","purchased":"2026-01-02","currency":"PLN","total":429,"items":[{"name":"ML 1L","quantity":"1","unit":"l","total":429}]}]',
                "json",
            ),
        )
        await catalog.assign([("item", uid(uid(MANUAL, "1"), 0), product)])
        (line,) = await catalog.products({"search": "mleko"}, 25, 0, False, "highest")
        assert line["amount"] == 429 and line["name"] == "ML 1L"
        (receipt,) = await catalog.receipts({"search": "mleko"}, 25, 0, "newest")
        assert receipt["item_count"] == 1 and receipt["total"] == line["amount"]
        (series,) = await Purchases(db).prices({"product": product})
        assert series["history"][0]["price"] == dict(numerator=429, denominator=1)
        assert series["history"][0]["external"] == "1"
    finally:
        await db.close()
