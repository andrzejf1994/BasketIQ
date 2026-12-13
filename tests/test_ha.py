from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from homeassistant import bootstrap, loader
from homeassistant.components.todo.const import DATA_COMPONENT as TODO_COMPONENT
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.basketiq.assist import BasketTool
from custom_components.basketiq.database import schema as s
from custom_components.basketiq.database.catalog import Catalog
from custom_components.basketiq.database.store import Store, put
from custom_components.basketiq.external_todo import items
from custom_components.basketiq.panel import edit, query
from custom_components.basketiq.retailers.rossmann.api import RossmannApi
from custom_components.basketiq.retailers.rossmann.auth import RossmannAuth
from custom_components.basketiq.retailers.transport import RateLimited
from custom_components.basketiq.todo import ShoppingList


@pytest.mark.asyncio
async def test_lifecycle(tmp_path):
    (tmp_path / "custom_components").symlink_to(Path("custom_components").absolute())
    hass = HomeAssistant(str(tmp_path))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict(
        {
            "homeassistant": {
                "country": "PL",
                "currency": "PLN",
                "time_zone": "Europe/Warsaw",
                "unit_system": "metric",
                "latitude": 52,
                "longitude": 21,
                "elevation": 100,
            }
        },
        hass,
    )
    try:
        flow = hass.config_entries.flow

        async def start():
            return await flow.async_init("basketiq", context={"source": "user"})

        result = await start()
        assert result["step_id"] == "database", result
        result = await flow.async_configure(result["flow_id"], {"engine": "sqlite"})
        await hass.async_block_till_done()
        home = result["result"]
        assert home.state == ConfigEntryState.LOADED
        assert any("household" in e for e in hass.states.async_entity_ids("sensor"))
        assert hass.states.async_entity_ids("todo")
        non_admin = SimpleNamespace(user=SimpleNamespace(is_admin=False))
        with pytest.raises(Unauthorized):
            query(hass, non_admin, {"id": 1})
        with pytest.raises(Unauthorized):
            edit(hass, non_admin, {"id": 2})
        tool = BasketTool("basketiq_spending", "Read spending")
        with pytest.raises(
            HomeAssistantError, match="Administrator authorization required"
        ):
            await tool.async_call(
                hass, None, SimpleNamespace(context=SimpleNamespace(user_id=None))
            )
        admin = Mock(user=SimpleNamespace(is_admin=True))
        query(
            hass,
            admin,
            {"id": 3, "view": "directory", "filters": {}, "limit": 25, "offset": 0},
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert admin.send_result.call_args.args[0] == 3
        assert admin.send_result.call_args.args[1]["categories"]
        external_store = await Store.open(
            {"engine": "sqlite"}, tmp_path / "external.db"
        )
        external = ShoppingList(external_store)
        external._attr_unique_id = "basketiq_external_fixture"
        external._attr_name = "Acceptance external list"
        await hass.data[TODO_COMPONENT].async_add_entities(
            [external], update_before_add=True
        )
        try:
            db = home.runtime_data.db
            group = await Catalog(db).edit("group", "Acceptance tea")
            async with db.transaction() as conn:
                await put(
                    conn,
                    s.suggestions,
                    "fixture",
                    equivalent=group,
                    unit="piece",
                    name="Acceptance tea",
                    quantity="2",
                    status="pending",
                )
            edit(
                hass,
                admin,
                {
                    "id": 4,
                    "operation": "suggestions",
                    "data": {
                        "keys": ["fixture"],
                        "status": "added",
                        "destination": external.entity_id,
                    },
                },
            )
            await hass.async_block_till_done(wait_background_tasks=True)
            assert admin.send_result.call_args.args[0] == 4, admin.send_error.call_args
            (task,) = await items(hass, external.entity_id)
            (link,) = await db.list_rows(s.external_todo)
            assert task["uid"] == link["item_uid"]
            assert task["summary"] == "Acceptance tea"
        finally:
            await external.async_remove()
            await external_store.close()
        with (
            patch.object(
                RossmannAuth,
                "async_login",
                AsyncMock(return_value=("token", 9999999999)),
            ),
            patch.object(RossmannApi, "get_user", AsyncMock(return_value={"id": 123})),
            patch.object(
                RossmannApi, "get_orders", AsyncMock(return_value={"orders": []})
            ),
            patch.object(
                RossmannApi,
                "get_loyalty_card",
                AsyncMock(return_value={"LoyaltyPointsAmount": 7}),
            ),
            patch.object(RossmannApi, "get_coupons", AsyncMock(return_value=[])),
        ):
            result = await start()
            result = await flow.async_configure(
                result["flow_id"], {"retailer": "rossmann"}
            )
            assert result["step_id"] == "account"
            assert result["data_schema"]({})["name"] == "Rossmann"
            result = await flow.async_configure(
                result["flow_id"], {"name": "Sample", "minutes": 30}
            )
            result = await flow.async_configure(
                result["flow_id"], {"username": "test", "password": "example"}
            )
            await hass.async_block_till_done()
            account = result["result"]
            assert "password" not in account.data
            assert account.state == ConfigEntryState.LOADED
            await hass.async_block_till_done(wait_background_tasks=True)
            await account.runtime_data.refresh()
            assert account.runtime_data.data["balance"] == "7"
            response = await hass.services.async_call(
                "basketiq",
                "receipts",
                {"account": account.unique_id},
                blocking=True,
                return_response=True,
            )
            assert response == {"receipts": []}

            async def panel_read(view, **kwargs):
                admin.reset_mock()
                query(
                    hass,
                    admin,
                    dict(
                        id=20,
                        view=view,
                        filters={},
                        sort="newest",
                        limit=25,
                        offset=0,
                        **kwargs,
                    ),
                )
                await hass.async_block_till_done(wait_background_tasks=True)
                admin.send_error.assert_not_called()
                return admin.send_result.call_args.args[1]

            directory = await panel_read("directory")
            row = next(
                row for row in directory["accounts"] if row["id"] == account.unique_id
            )
            assert row["sync"]["features"]["receipts"]["last_success"]
            assert "password" not in str(directory)
            assert (await panel_read("shopping_items"))["entity"].startswith("todo.")
            assert (await panel_read("upcoming"))["coupons"] == []
            from custom_components.basketiq.database.imports import (
                MANUAL,
                import_receipts,
                parse,
            )

            await import_receipts(
                home.runtime_data.db,
                parse(
                    '[{"external":"panel-test","purchased":"2026-07-12","currency":"PLN","total":698,"items":[{"name":"MLEKO","quantity":"2","unit":"l","total":698}]}]',
                    "json",
                ),
            )
            receipt = await panel_read("receipt", account=MANUAL, external="panel-test")
            assert receipt["items"][0]["paid"] == 698
            assert receipt["items"][0]["effective_price"] == {
                "numerator": 349,
                "denominator": 1,
            }
            assert (await panel_read("products"))[0]["amount"] == 698
            assert (await panel_read("overview"))["currency_totals"][0][
                "actual_paid"
            ] == 698
            refresh_id = er.async_get(hass).async_get_entity_id(
                "button", "basketiq", f"{account.unique_id}_refresh"
            )
            with patch.object(
                RossmannApi, "get_orders", AsyncMock(side_effect=RateLimited(120))
            ) as orders:
                for message in ("Retailer rate limit", "Retry in .* seconds"):
                    with pytest.raises(HomeAssistantError, match=message):
                        await hass.services.async_call(
                            "button", "press", {"entity_id": refresh_id}, blocking=True
                        )
                orders.assert_awaited_once()
            with patch.object(
                RossmannApi, "get_user", AsyncMock(return_value={"id": 456})
            ):
                auth = await flow.async_init(
                    "basketiq",
                    context={"source": "reauth", "entry_id": account.entry_id},
                    data=account.data,
                )
                result = await flow.async_configure(
                    auth["flow_id"], {"username": "other", "password": "example"}
                )
                assert result["reason"] == "wrong_account"
                second = await start()
                second = await flow.async_configure(
                    second["flow_id"], {"retailer": "rossmann"}
                )
                assert second["data_schema"]({})["name"] == "Rossmann 2"
                second = await flow.async_configure(
                    second["flow_id"], {"name": "Other", "minutes": 30}
                )
                second = await flow.async_configure(
                    second["flow_id"], {"username": "other", "password": "example"}
                )
                await hass.async_block_till_done()
                other = second["result"]
                assert other.unique_id != account.unique_id
                assert other.runtime_data.db is account.runtime_data.db
                key = account.unique_id
                registry = dr.async_get(hass)
                device = registry.async_get_device_by_identifier(
                    ("basketiq", key), account.entry_id
                )
                assert device.name == "Sample"
                edit_name = await flow.async_init(
                    "basketiq",
                    context={
                        "source": "reconfigure",
                        "entry_id": account.entry_id,
                    },
                )
                assert edit_name["data_schema"]({})["name"] == "Sample"
                edit_name = await flow.async_configure(
                    edit_name["flow_id"], {"name": "Custom Rossmann", "minutes": 30}
                )
                assert edit_name["reason"] == "reconfigure_successful"
                await hass.async_block_till_done()
                assert account.title == "Custom Rossmann" and account.unique_id == key
                renamed_device = registry.async_get_device_by_identifier(
                    ("basketiq", key), account.entry_id
                )
                assert (
                    renamed_device.id == device.id
                    and renamed_device.name == account.title
                )
                assert await hass.config_entries.async_unload(other.entry_id)
            assert await hass.config_entries.async_unload(account.entry_id)
        assert await hass.config_entries.async_unload(home.entry_id)
    finally:
        await hass.async_stop(force=True)


def test_marketplace_manifest():
    import json

    from homeassistant.components.marketplace.repositories.base import (
        RepositoryManifest,
    )

    manifest = json.loads(Path("hacs.json").read_text())
    parsed = RepositoryManifest.from_dict(manifest)
    assert parsed.name == "BasketIQ" and parsed.homeassistant == "2026.12.2"


@pytest.mark.asyncio
async def test_browser_cleanup(tmp_path):
    import asyncio

    from custom_components.basketiq.auth.browser import callback_value
    from custom_components.basketiq.config_flow import Flow

    hass = HomeAssistant(str(tmp_path))
    flow = Flow()
    flow.hass = hass
    flow.data = {"retailer": "lidl_plus", "country": "PL", "language": "pl-PL"}
    hass.data["basketiq_browser"] = flow.flow_id
    with patch(
        "custom_components.basketiq.config_flow.async_get_clientsession",
        return_value=object(),
    ):
        start = await flow.async_companion_start()
    assert "code_challenge=" in start.start_url
    assert callback_value({"url": "app://callback?code=ok"}, "code") == "ok"
    result = await flow.async_companion_finish(
        {"query": {"code": "sample", "state": "wrong"}}
    )
    assert result["reason"] == "invalid_auth"
    flow._companion_task = asyncio.create_task(asyncio.sleep(300))
    flow.async_remove()
    await hass.async_block_till_done()
    assert flow._companion_task.cancelled()
    assert "basketiq_browser" not in hass.data
