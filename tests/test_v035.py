"""Account recovery and local catalog regression tests."""

import os
import shutil
from time import perf_counter, time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import sqlalchemy as sa

from custom_components.basketiq import config_flow as cf
from custom_components.basketiq import repairs
from custom_components.basketiq.ai import needs_ai
from custom_components.basketiq.core.models import Product, Receipt
from custom_components.basketiq.core.sync_errors import describe_error
from custom_components.basketiq.database import classification as c
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.catalog import Catalog
from custom_components.basketiq.database.store import Store, dump, put, uid
from custom_components.basketiq.retailers import graphql, zabka

pytestmark = pytest.mark.asyncio


async def test_native_options():
    hass = MagicMock()
    for retailer in [*cf.ADAPTERS, None]:
        entry = MagicMock(
            entry_id="entry",
            title="Test",
            options={},
            data={"retailer": retailer, "country": "PL"},
            unique_id=uid(retailer, "1") if retailer else cf.HOUSE,
        )
        hass.config_entries.async_get_known_entry.return_value = entry
        flow = cf.Flow.async_get_options_flow(entry)
        flow.hass = hass
        flow.handler = entry.entry_id
        form = await flow.async_step_init()
        assert ("login_again" in form["data_schema"].schema) == bool(retailer)
        if retailer:
            flow.authenticate = AsyncMock()
            await flow.async_step_init({"login_again": True})
            flow.authenticate.assert_awaited_once()
            assert (await flow.finish("2"))["reason"] == "wrong_account"
            assert (await flow.finish("1"))["reason"] == "reconfigure_successful"
            assert hass.config_entries.async_update_entry.call_args.args[0] is entry
    with (
        patch.object(repairs.ir, "async_create_issue") as create,
        patch.object(repairs.ir, "async_delete_issue") as delete,
    ):
        repairs.portal_issue(hass, entry, True)
        repairs.portal_issue(hass, entry, False)
        assert create.call_args.kwargs["config_entry_id"] == entry.entry_id
        assert create.call_args.args == delete.call_args.args


async def test_authorized_provider(monkeypatch):
    end = time() + 3600
    provider = SimpleNamespace(
        app_id="app",
        api_key="test",
        attest=AsyncMock(return_value=dict(app_id="app", value="proof", expires=end)),
        app_session=AsyncMock(
            return_value=dict(value="application", audience=zabka.ZAPPKA, expires=end)
        ),
        authorize_partner=AsyncMock(
            return_value=dict(value="partner", audience=zabka.PARTNER, expires=end)
        ),
        profile_id=AsyncMock(return_value="1"),
        send_code=AsyncMock(return_value="challenge"),
        sign_in=AsyncMock(return_value="custom"),
    )
    request = AsyncMock(
        side_effect=[
            dict(idToken="id", refreshToken="refresh", expiresIn="3600"),
            dict(id_token="next", refresh_token="rotated", expires_in=3600),
        ]
    )
    monkeypatch.setattr(zabka, "request", request)
    monkeypatch.setattr(cf, "async_get_clientsession", lambda hass: None)
    flow = cf.Flow()
    flow.hass = MagicMock(data={"basketiq_zabka_provider": provider})
    flow.finish = AsyncMock()
    flow.data = {"retailer": "zabka"}
    assert (await flow.authenticate())["step_id"] == "phone"
    assert (await flow.async_step_phone({"phone": "+48123456789"}))["step_id"] == "sms"
    await flow.async_step_sms({"code": "123456"})
    flow.finish.assert_awaited_once_with("1")
    assert set(flow.data) == {
        "retailer",
        "firebase_id",
        "firebase_refresh",
        "firebase_expiry",
    }
    save = AsyncMock()
    auth = zabka.Authorization(None, provider, flow.data, save)
    assert (await auth.grant(zabka.PARTNER))["value"] == "partner"
    provider.authorize_partner.assert_awaited_once_with("application", "proof")
    assert request.await_count == 1
    auth.check["expires"] = auth.data["firebase_expiry"] = 0
    provider.attest.return_value = dict(app_id="app", value="fresh", expires=end)
    assert await auth.firebase() == "next"
    assert request.call_args.kwargs["headers"]["X-Firebase-AppCheck"] == "fresh"
    assert save.call_args.args[0]["firebase_refresh"] == "rotated"
    with pytest.raises(graphql.LoginRequired):
        await zabka.Authorization(None, None, {}, save).identity()


async def test_graphql_codes():
    for code, category in [
        ("UNAUTHENTICATED", "authentication_failure"),
        ("RATE_LIMITED", "rate_limited"),
        ("GRAPHQL_VALIDATION_FAILED", "api_failure"),
        ("private", "api_failure"),
    ]:
        with pytest.raises(Exception) as err:
            graphql.extract(
                {"errors": [{"extensions": {"code": code}, "message": "secret"}]}
            )
        report = describe_error(err.value, "receipts", 0)
        assert report["category"] == category
        assert "secret" not in str(report) and "private" not in str(report)
    with pytest.raises(graphql.InvalidCursor):
        graphql.extract({"errors": [{"extensions": {"code": "INVALID_CURSOR"}}]})


async def test_shared_classification(tmp_path):
    db = await Store.open({"engine": "sqlite"}, tmp_path / "test.db")
    try:
        catalog = Catalog(db)
        a = await catalog.edit("category", "Root")
        b = await catalog.edit("category", "Leaf", parent=a)
        with pytest.raises(ValueError):
            await catalog.edit("category", "Root", key=a, parent=b)
        assert await catalog.edit("category", "Moved", key=b) == b
        assert c.normalize("  ŻÓŁĆ  １２-g. ") == "żółć 12-g."
        await c.change(db, "zappka", "Test 20g", a)
        await c.change(db, "lidl", "Test 20g", a)
        async with db.transaction() as conn:
            assert (await c.decide(conn, "action", "TEST 20g"))[0] == "cross"
            assert (await c.decide(conn, "lidl_plus", "Test 20g"))[0] == "same"
            assert (await c.decide(conn, "dm", "Testy 20g"))[0] == "suggestions"
        (change,) = await c.change(db, "zabka", "test 20g", b)
        async with db.transaction() as conn:
            assert (await c.decide(conn, "action", "Test 20g"))[0] == "suggestions"
        await catalog.undo(change)
        await db.account("a", "action", "Test", None)
        await db.save(
            "a",
            "action",
            Receipt(
                "a",
                "2026-01-01",
                "PLN",
                100,
                [Product("Test 20g", "1"), Product("Other", "1")],
                {},
            ),
            "test",
        )
        item = next(r["id"] for r in await db.list_rows(s.classified) if r["target"])
        async with db.transaction() as conn:
            assert not await needs_ai(conn, item)
        product = await catalog.edit("product", "Mine", category=b)
        await catalog.assign([("item", item, product)])
        progress = await c.reclassify(db)
        assert progress["manual"] == progress["unrecognized"] == 1
        async with db.transaction() as conn:
            progress["status"] = "running"
            await put(conn, s.catalog_state, "history", payload=dump(progress))
        assert (await c.reclassify(db))["processed"] == 2
        assert (
            len(
                (await c.search(db, {"search": "TEST", "category": a}, 1, 1))["records"]
            )
            == 1
        )
    finally:
        await db.close()


@pytest.mark.parametrize("upgrade", [False, True])
async def test_local_package(tmp_path, upgrade):
    if not (source := os.getenv("BASKETIQ_SEED")):
        pytest.skip("optional private package")
    config = {"engine": "sqlite"}
    path = tmp_path / "test.db"
    package = tmp_path / "basketiq_wydatkomierz_seed.zip"
    nodes, names = c.read_package(source)
    sample = [r for r, v in names.values() if len(v) == 1]
    conflict = next(r for r, v in names.values() if len(v) > 1)
    if upgrade:
        db = await Store.open(config, path)
        catalog = Catalog(db)
        await catalog.seed_categories()
        product = await catalog.edit("product", "Manual", category="dairy")
        await db.account("a", conflict["retailer"], "Test", None)
        await db.save(
            "a",
            conflict["retailer"],
            Receipt(
                "a",
                "2026-01-01",
                "PLN",
                100,
                [Product(conflict["label"], "1"), Product("Manual", "1")],
                {},
            ),
            "test",
        )
        items = sorted(await db.list_rows(s.items), key=lambda r: r["position"])
        await catalog.assign([("item", items[-1]["id"], product)])
        async with db.transaction() as conn:
            assert not await c.state(conn, c.SEED)
            for table in reversed(s.MIGRATIONS[15]):
                await conn.run_sync(table.drop)
            await conn.execute(s.version.update().values(revision=14))
        await db.close()
    shutil.copyfile(source, package)
    start = perf_counter()
    db = await Store.open(config, path)
    try:
        report = await c.initialize(db, package)
        print("import", report, perf_counter() - start)
        assert (report["categories"], report["mappings"], report["conflicts"]) == (
            324,
            4722,
            51,
        )
        assert report["previous_assignments"] == int(upgrade)
        assert (
            len(await db.list_rows(s.categories)) == 324 + report["legacy_categories"]
        )
        assert len(await db.list_rows(s.names)) == 4773
        if upgrade:
            progress = await c.reclassify(db)
            print("history", progress)
            assert progress["manual"] == progress["conflicts"] == 1
            async with db.transaction() as conn:
                item = items[0]["id"]
                review = await c.review(conn, item)
                assert not await needs_ai(conn, item)
                assert len(review["candidates"]) >= 2
            await c.change(
                db, review["retailer"], review["name"], next(iter(review["candidates"]))
            )
            assert (await c.reclassify(db))["same"] == 1
        async with db.transaction() as conn:
            start = perf_counter()
            for row in sample[:200]:
                assert (await c.decide(conn, row["retailer"], row["label"]))[
                    0
                ] == "same"
            print("200 exact", perf_counter() - start)
        start = perf_counter()
        for row in sample[:20]:
            await c.search(db, {"search": row["label"][:4]}, 25, 0)
        print("20 searches", perf_counter() - start)
        await c.change(db, row["retailer"], row["label"], None)
    finally:
        await db.close()
    db = await Store.open(config, path)
    try:
        async with db.transaction() as conn:
            assert (await c.decide(conn, row["retailer"], row["label"]))[
                0
            ] == "unrecognized"
            assert (
                await conn.scalar(sa.select(sa.func.count()).select_from(s.names))
                == 4773
            )
    finally:
        await db.close()


async def test_dm_reauth_startup_and_transient_errors():
    from custom_components.basketiq.coordinator import Coordinator

    entry = MagicMock(data={"retailer": "dm"}, options={})
    hass = MagicMock(data={"basketiq": {}})
    sync = MagicMock(name="dm")
    sync.name = "dm"
    sync.client.api.reauth_required = True
    sync.sync = AsyncMock()
    coordinator = SimpleNamespace(
        sync=sync,
        entry=entry,
        hass=hass,
        enabled=True,
        automatic=False,
        read=AsyncMock(),
    )
    await Coordinator._async_update_data(coordinator)
    entry.async_start_reauth.assert_called_once_with(hass)
    sync.sync.assert_not_awaited()
    entry.async_start_reauth.reset_mock()
    for status in (429, 503, 401):
        sync.sync.return_value = {
            "errors": {
                "profile": {
                    "category": "authentication_failure",
                    "http_status": status,
                    "code": "unauthorized",
                }
            }
        }
        await Coordinator._sync_account(coordinator)
    entry.async_start_reauth.assert_called_once_with(hass)


async def test_portal_repair_resolves_same_entry():
    hass = MagicMock()
    entry = MagicMock(data={"retailer": "lidl_plus"})
    hass.config_entries.async_get_entry.return_value = entry
    flow = await repairs.async_create_fix_flow(
        hass, "portal_example", {"entry_id": "example"}
    )
    flow.hass = hass
    assert (await flow.async_step_init())["step_id"] == "portal_connection"
    hass.config_entries.async_get_entry.assert_called_once_with("example")
    assert flow.existing is entry
