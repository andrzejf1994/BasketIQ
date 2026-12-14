import os

import pytest

from custom_components.basketiq.core.models import Coupon, Product, Receipt, money
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.catalog import Catalog
from custom_components.basketiq.database.finance import Finance
from custom_components.basketiq.database.store import Store, uid


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["sqlite", "postgresql", "mariadb", "mysql"])
async def test_storage(kind, tmp_path):
    if kind != "sqlite" and kind not in os.getenv("TEST_DATABASES", "").split(","):
        pytest.skip("start isolated compose services")
    port = {"postgresql": 15432, "mysql": 13306, "mariadb": 13307}.get(kind)
    config = dict(
        engine=kind,
        host="127.0.0.1",
        username="postgres" if kind == "postgresql" else "test",
        password="localtest",
        port=port,
        database="basketiq",
        tls=False,
    )
    db = await Store.open(config, tmp_path / "source.db")
    target = await Store.open({"engine": "sqlite"}, tmp_path / "destination.db")
    try:
        await db.migrate()
        for account in ("one", "two"):
            await db.account(account, "rossmann", "Test", "person.example")
            receipt = Receipt(
                "abc",
                "2026-01-01",
                "PLN",
                money("0.29"),
                [Product("Tea", "1", external="42")],
                {"nested": [{"access_token": "SECRET"}]},
                adjustments=[("discount", "coupon", 3)],
            )
            await db.save(account, "rossmann", receipt, uid("first"))
            assert not await db.save(account, "rossmann", receipt, uid("second"))
            await db.coupon_state(account, [Coupon("1", "Sale", "active", "A")])
            assert len((await db.detail(account, "abc"))["items"]) == 1
        assert len(await db.list_rows(s.receipts)) == 2
        assert not await db.detail("other", "abc")
        catalog = Catalog(db)
        await catalog.seed_categories()
        product = await catalog.edit("product", "Tea", category="dry_goods")
        await catalog.assign([("retailer_product", uid("rossmann", "42"), product)])
        (ranked,) = await catalog.products({"search": "tea"}, 10, 0, False, "frequent")
        assert ranked["occurrences"] == 2 and ranked["amount"] is None
        assert len(await catalog.receipts({"category": "food"}, 20, 0, "newest")) == 2
        (line,) = await catalog.split_items(product, 1, 0)
        assert (await catalog.similarity(line["id"]))[0]["id"] == product
        split = await catalog.split(product, [line["id"]], name="Another tea")
        assert len(await catalog.split_items(product, 10, 0)) == 1
        await catalog.undo_split(split["operation"])
        assert len(await catalog.split_items(product, 10, 0)) == 2
        await catalog.rule("product", product, "spending", False)
        result = await Finance(db).summary({"retailer": "rossmann"})
        assert result["currency_totals"][0]["actual_paid"] == 58
        assert result["expenditure"][0]["unknown_lines"] == 2
        # Exercise additive DDL after a populated revision 12 installation.
        async with db.transaction() as conn:
            for table in reversed(s.MIGRATIONS[13]):
                await conn.run_sync(table.drop)
            await conn.execute(s.version.update().values(revision=12))
            await conn.execute(
                s.state.insert().values(id="one", account="one", cursor=30)
            )
        await db.migrate()
        await db.migrate()
        assert len(await db.list_rows(s.sources)) == 2
        assert (await db.list_rows(s.state, "one"))[0]["cursor"] == 0
        assert len(await db.list_rows(s.assignments)) >= 1
        await db.account("three", "biedronka", "Test", None)
        await db.job("three", "history", cursor=4)
        await db.job("three", "current", count=6)
        async with db.transaction() as conn:
            for table in reversed(s.MIGRATIONS[14]):
                await conn.run_sync(table.drop)
            await conn.execute(s.version.update().values(revision=13))
        await db.migrate()
        assert len(await db.list_rows(s.sources)) == 2
        assert await db.job("three", "history") == {}
        assert (await db.job("three", "current"))["count"] == 6
        assert len(await db.list_rows(s.history)) >= 2
        # A populated v0.3.4 database must upgrade without any private package.
        async with db.transaction() as conn:
            for table in reversed(s.MIGRATIONS[15]):
                await conn.run_sync(table.drop)
            await conn.execute(s.version.update().values(revision=14))
        await db.migrate()
        from custom_components.basketiq.database import classification

        await classification.change(db, "lidl", "ŻÓŁĆ １２-g.", "dairy")
        await classification.change(db, "lidl", "zolc 12-g.", "food")
        async with db.transaction() as conn:
            assert (await classification.decide(conn, "lidl_plus", "żółć 12-g."))[
                0
            ] == "same"
            assert (await classification.decide(conn, "dm", "ZOLC 12-g."))[0] == "cross"
        assert len(await db.list_rows(s.names)) == 2
        from types import SimpleNamespace

        from custom_components.basketiq.core.actions import reserve

        sync = SimpleNamespace(db=db, key="one")
        assert await reserve(sync, "gift", "box", "box")
        assert not await reserve(sync, "gift", "box", "box")
        await db.coupon_state(
            "one", [Coupon("1", "Sale", "active", "A", metadata={"points": 25})]
        )
        assert len(await db.list_rows(s.offer_details)) == 1
        data = await db.snapshot()
        assert "SECRET" not in str(data)
        await target.restore(data)
        assert await target.snapshot() == data
        with pytest.raises(ValueError):
            await target.restore(data)
    finally:
        await db.close()
        await target.close()
