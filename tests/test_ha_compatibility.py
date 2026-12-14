"""Regression tests through Home Assistant's HTTP API and startup lifecycle."""

import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from homeassistant import bootstrap, loader
from homeassistant.auth.const import GROUP_ID_ADMIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.basketiq import config_flow
from custom_components.basketiq.core.models import Product, Receipt
from custom_components.basketiq.core.sync import Sync
from custom_components.basketiq.database.store import Store, uid
from custom_components.basketiq.retailers.rossmann.api import RossmannApi
from custom_components.basketiq.retailers.rossmann.auth import RossmannAuth

FLOW = "/api/config/config_entries/flow"


async def boot(tmp_path, *, http=False):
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
            },
            "basketiq": {},
            **({"config": {}} if http else {}),
        },
        hass,
    )
    return hass


@pytest.mark.asyncio
async def test_http_config_flow_serialization_and_names(tmp_path, monkeypatch):
    hass = await boot(tmp_path, http=True)
    monkeypatch.setattr(Sync, "sync", AsyncMock())
    monkeypatch.setattr(
        RossmannAuth, "async_login", AsyncMock(return_value=("fixture", 9999999999))
    )
    monkeypatch.setattr(RossmannApi, "get_user", AsyncMock(return_value={"id": 123}))
    monkeypatch.setattr(config_flow.Login, "begin", AsyncMock(return_value=None))
    user = await hass.auth.async_create_user(
        "Fixture admin", group_ids=[GROUP_ID_ADMIN]
    )
    token = await hass.auth.async_create_refresh_token(
        user, client_id="http://localhost"
    )
    headers = {"Authorization": f"Bearer {hass.auth.async_create_access_token(token)}"}
    try:
        async with TestClient(TestServer(hass.http.app), headers=headers) as client:

            async def post(payload, flow=None):
                path = FLOW if flow is None else f"{FLOW}/{flow['flow_id']}"
                response = await client.post(path, json=payload)
                assert response.status == 200, await response.text()
                return await response.json()

            def form(result, step):
                assert result["type"] == "form" and result["step_id"] == step
                return {field["name"]: field for field in result["data_schema"]}

            result = await post({"handler": "basketiq"})
            assert form(result, "database")["engine"]["default"] == "sqlite"
            external = await post({"engine": "postgresql"}, result)
            assert form(external, "external")["port"]["default"] == 5432
            hass.config_entries.flow.async_abort(external["flow_id"])
            result = await post({"handler": "basketiq"})
            assert (await post({"engine": "sqlite"}, result))["type"] == "create_entry"

            result = await post({"handler": "basketiq"})
            form(result, "user")
            account = await post({"retailer": "rossmann"}, result)
            name = form(account, "account")["name"]
            assert name["default"] == "Rossmann" and "text" in name["selector"]
            for invalid in ("   ", "a" * 121):
                account = await post({"name": invalid, "minutes": 25}, account)
                assert account["errors"] == {"name": "invalid_name"}
                assert form(account, "account")["minutes"]["default"] == 25
            credentials = await post(
                {"name": "  My Rossmann  ", "minutes": 25}, account
            )
            assert "text" in form(credentials, "credentials")["password"]["selector"]
            assert (
                await post({"username": "fixture", "password": "example"}, credentials)
            )["type"] == "create_entry"
            entry = hass.config_entries.async_entry_for_domain_unique_id(
                "basketiq", uid("rossmann", "123")
            )
            assert entry.title == "My Rossmann" and entry.data["name"] == entry.title

            options = hass.config_entries.options
            for configured in hass.config_entries.async_entries("basketiq"):
                assert configured.supports_options
                gear = await options.async_init(configured.entry_id)
                assert gear["step_id"] == "init"
                if configured is entry:
                    login = await options.async_configure(
                        gear["flow_id"],
                        {"login_again": True, "name": entry.title, "minutes": 25},
                    )
                    assert login["step_id"] == "credentials"
                options.async_abort(gear["flow_id"])

            reconfigure = await post(
                {"handler": "basketiq", "entry_id": entry.entry_id}
            )
            assert form(reconfigure, "reconfigure")["name"]["default"] == "My Rossmann"
            reconfigure = await post({"name": " ", "minutes": 30}, reconfigure)
            assert reconfigure["errors"] == {"name": "invalid_name"}
            updated = await post(
                {"name": " Renamed Rossmann ", "minutes": 30}, reconfigure
            )
            assert updated["reason"] == "reconfigure_successful"
            assert (
                entry.title == "Renamed Rossmann" and entry.data["name"] == entry.title
            )

            second = await post(
                {"retailer": "rossmann"}, await post({"handler": "basketiq"})
            )
            assert form(second, "account")["name"]["default"] == "Rossmann 2"
            hass.config_entries.flow.async_abort(second["flow_id"])

            reauth = await hass.config_entries.flow.async_init(
                "basketiq",
                context={"source": "reauth", "entry_id": entry.entry_id},
                data=entry.data,
            )
            response = await client.get(f"{FLOW}/{reauth['flow_id']}")
            assert response.status == 200
            form(await response.json(), "credentials")
            hass.config_entries.flow.async_abort(reauth["flow_id"])

            blocked = await post(
                {"retailer": "zabka"}, await post({"handler": "basketiq"})
            )
            assert blocked["type"] == "abort" and blocked["reason"] == "app_check"
            account = await post(
                {"retailer": "action"}, await post({"handler": "basketiq"})
            )
            assert form(account, "account")["name"]["default"] == "Action"
            credentials = await post({"name": "Action", "minutes": 30}, account)
            form(credentials, "credentials")
            monkeypatch.setattr(
                config_flow.action,
                "login",
                AsyncMock(
                    return_value={"user_id": "sample", "access_token": "fixture"}
                ),
            )
            result = await post(
                {"username": "fixture", "password": "example"}, credentials
            )
            assert result["type"] == "create_entry"
            entry = hass.config_entries.async_entry_for_domain_unique_id(
                "basketiq", uid("action", "sample")
            )
            assert "password" not in entry.data and "username" not in entry.data
            hass.config_entries.async_update_entry(
                entry, data={**entry.data, "login_required": True}
            )
            reconfigure = await post(
                {"handler": "basketiq", "entry_id": entry.entry_id}
            )
            credentials = await post({"login_again": True}, reconfigure)
            form(credentials, "credentials")
            completed = await post(
                {"username": "fixture", "password": "example"}, credentials
            )
            assert completed["type"] == "abort" and "login_required" not in entry.data
            for retailer in ("lidl_plus", "kaufland"):
                account = await post(
                    {"retailer": retailer}, await post({"handler": "basketiq"})
                )
                form(account, "account")
                regional = await post({}, account)
                fields = form(regional, "region")
                assert fields["country"]["default"] == "PL"
                if retailer == "lidl_plus":
                    assert "language" in fields
                    hass.config_entries.flow.async_abort(regional["flow_id"])
                else:
                    credentials = await post({"country": "PL"}, regional)
                    form(credentials, "credentials")
                    otp = await post(
                        {"username": "fixture", "password": "example"}, credentials
                    )
                    assert "code" in form(otp, "otp")
                    hass.config_entries.flow.async_abort(otp["flow_id"])
    finally:
        await hass.async_stop(force=True)


def entry_data(entry_id, unique_id, title, data):
    return {
        "entry_id": entry_id,
        "unique_id": unique_id,
        "title": title,
        "data": data,
        "domain": "basketiq",
        "source": "user",
        "version": 1,
        "minor_version": 1,
        "options": {},
        "discovery_keys": {},
        "subentries": [],
        "disabled_by": None,
        "pref_disable_new_entities": False,
        "pref_disable_polling": False,
        "created_at": "2026-12-01T00:00:00+00:00",
        "modified_at": "2026-12-01T00:00:00+00:00",
    }


@pytest.mark.asyncio
async def test_accounts_stored_before_household_start_and_reload(
    tmp_path, monkeypatch, caplog
):
    ids = {shop: uid(shop, "123") for shop in ("rossmann", "kaufland")}
    storage = tmp_path / ".storage"
    storage.mkdir()
    (storage / "core.config_entries").write_text(
        json.dumps(
            {
                "version": 1,
                "minor_version": 5,
                "key": "core.config_entries",
                "data": {
                    "entries": [
                        entry_data(
                            "rossmann",
                            ids["rossmann"],
                            "Rossmann",
                            {
                                "retailer": "rossmann",
                                "user_id": "123",
                                "token": "fixture",
                                "expiry": 9999999999,
                            },
                        ),
                        entry_data(
                            "kaufland",
                            ids["kaufland"],
                            "Kaufland",
                            {
                                "retailer": "kaufland",
                                "user_id": "123",
                                "country": "PL",
                                "token": "fixture",
                            },
                        ),
                        entry_data(
                            "household", "household", "Household", {"engine": "sqlite"}
                        ),
                    ]
                },
            }
        )
    )
    opened = AsyncMock(wraps=Store.open)
    monkeypatch.setattr(Store, "open", opened)
    monkeypatch.setattr(Sync, "sync", AsyncMock())
    hass = await boot(tmp_path)
    try:
        home, rossmann, kaufland = map(
            hass.config_entries.async_get_entry, ("household", "rossmann", "kaufland")
        )
        assert all(
            entry.state is ConfigEntryState.LOADED
            for entry in (home, rossmann, kaufland)
        )
        assert opened.await_count == 1
        db = home.runtime_data.db
        assert rossmann.runtime_data.db is kaufland.runtime_data.db is db
        registry = dr.async_get(hass)
        household_id = registry.async_get_device_by_identifier(
            ("basketiq", "household"), home.entry_id
        ).id
        for account in (rossmann, kaufland):
            device = registry.async_get_device_by_identifier(
                ("basketiq", account.unique_id), account.entry_id
            )
            assert device.via_device_id == household_id

        entity_reg = er.async_get(hass)
        entity_unique_id = f"{rossmann.unique_id}_status"
        entity_id = entity_reg.async_get_entity_id(
            "sensor", "basketiq", entity_unique_id
        )
        assert entity_id
        receipt = Receipt(
            "fixture", "2026-12-01", "PLN", 500, [Product("Tea", "1", total=500)], {}
        )
        await db.save(rossmann.unique_id, "rossmann", receipt, "fixture")
        assert await hass.config_entries.async_reload(rossmann.entry_id)
        assert (
            entity_reg.async_get_entity_id("sensor", "basketiq", entity_unique_id)
            == entity_id
        )
        assert rossmann.runtime_data.db is kaufland.runtime_data.db is db
        assert (await db.detail(rossmann.unique_id, "fixture"))["total"] == 500
        assert opened.await_count == 1
        assert "Configure household first" not in caplog.text
        assert "deprecated `via_device` parameter" not in caplog.text
    finally:
        for entry_id in ("rossmann", "kaufland", "household"):
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry.state is ConfigEntryState.LOADED:
                await hass.config_entries.async_unload(entry_id)
        await hass.async_stop(force=True)
