import asyncio
from pathlib import Path

from aiohttp import DummyCookieJar
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import CoreState, callback
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import llm
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from . import automation, panel
from .assist import BasketAPI
from .const import DOMAIN, HOUSE, PLATFORMS
from .coordinator import Coordinator
from .core.sync import Sync
from .database.catalog import Catalog
from .database.store import Store
from .repairs import database_issue
from .retailers.adapters import adapter
from .services import register

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass, config):
    hass.data[DOMAIN] = {"accounts": {}}
    register(hass)
    await panel.register(hass)
    return True


async def _setup_account(hass, entry, runtime):
    household = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, HOUSE)
    if household is None or household.disabled_by:
        raise ConfigEntryError("Enable the BasketIQ household before loading accounts")

    # Home Assistant starts config entries concurrently. Only accounts depend on
    # the household, so the household never waits for the account's setup lock.
    async with household.setup_lock:
        if household.state is ConfigEntryState.NOT_LOADED and hass.state in (
            CoreState.not_running,
            CoreState.starting,
        ):
            # Run in a separate task to keep Home Assistant's entry context local
            # to each setup. ConfigEntry.async_setup requires its lock to be held.
            await hass.async_create_task(household.async_setup(hass))
        if household.state is ConfigEntryState.SETUP_RETRY:
            raise ConfigEntryNotReady("BasketIQ household database is unavailable")
        if household.state is not ConfigEntryState.LOADED:
            raise ConfigEntryError(
                "Load the BasketIQ household before loading accounts"
            )
        home = household.runtime_data
        db = home.db

        async def save(update):
            hass.config_entries.async_update_entry(entry, data={**entry.data, **update})

        name = entry.data["retailer"]
        client = adapter(
            async_create_clientsession(
                hass,
                **(
                    {"cookie_jar": DummyCookieJar()} if name in ("action", "dm") else {}
                ),
            ),
            entry.data,
            save,
            **(
                {"provider": hass.data.get("basketiq_zabka_provider")}
                if entry.data["retailer"] == "zabka"
                else {}
            ),
        )
        try:
            await db.account(
                entry.unique_id, name, entry.title, entry.data.get("person")
            )
        except Exception:
            database_issue(hass, True)
            raise ConfigEntryNotReady("Database unavailable") from None
        sync = Sync(
            db,
            entry.unique_id,
            name,
            client,
            lambda event, key: coordinator.emit(event, key),
        )
        coordinator = Coordinator(hass, entry, db, sync)
        coordinator.household_device_id = home.device_id
        runtime["accounts"][entry.unique_id] = coordinator
        return coordinator


async def async_setup_entry(hass, entry: ConfigEntry[Coordinator]):
    runtime = hass.data[DOMAIN]
    if entry.unique_id == HOUSE:
        try:
            db = await Store.open(
                entry.data,
                Path(hass.config.path("basketiq", "basketiq.db")),
                protected=entry.options.get("todo_destinations", {}).get(
                    "category", {}
                ),
            )
        except Exception:
            database_issue(hass, True)
            raise ConfigEntryNotReady("Database unavailable") from None
        coordinator = Coordinator(hass, entry, db)
        coordinator.ai_lock = asyncio.Lock()
        coordinator.automation_lock = asyncio.Lock()
        runtime["home"] = coordinator
    else:
        coordinator = await _setup_account(hass, entry, runtime)
        db = coordinator.db
    entry.runtime_data = coordinator
    platforms_ready = panel_visible = False
    try:
        if not coordinator.sync:
            await Catalog(db).seed_categories()
            # Register the household even if its device entities are all disabled.
            coordinator.device_id = (
                dr.async_get(hass)
                .async_get_or_create(
                    config_entry_id=entry.entry_id,
                    identifiers={(DOMAIN, HOUSE)},
                    name=entry.title,
                    manufacturer="BasketIQ",
                    model="Household",
                )
                .id
            )
        coordinator.async_set_updated_data(await coordinator.read())
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        platforms_ready = True
        if not coordinator.sync:
            await panel.show(hass)
            panel_visible = True
            automation.register(hass, coordinator, entry)
            entry.async_on_unload(llm.async_register_api(hass, BasketAPI(hass)))
    except BaseException:
        if panel_visible:
            panel.hide(hass)
        if platforms_ready:
            await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        if coordinator.sync:
            runtime["accounts"].pop(entry.unique_id, None)
        else:
            runtime.pop("home", None)
            await db.close()
        raise
    if coordinator.sync:
        if coordinator.sync.name == "dm" and not entry.data.get("web_refresh_token"):
            from time import time

            from homeassistant.helpers.event import async_call_later

            @callback
            def expire(_now):
                if coordinator.enabled:
                    entry.async_start_reauth(hass)
                coordinator.async_set_updated_data(
                    {
                        **coordinator.data,
                        "connected": False,
                        "status": "authentication_failure"
                        if coordinator.enabled
                        else "paused",
                    }
                )

            entry.async_on_unload(
                async_call_later(
                    hass, max(0, entry.data["expiry"] - time() - 3), expire
                )
            )
        entry.async_create_background_task(
            hass, coordinator.async_refresh(), "BasketIQ initial sync"
        )
    return True


async def async_unload_entry(hass, entry):
    runtime = hass.data[DOMAIN]
    coordinator = entry.runtime_data
    if not coordinator.sync and runtime["accounts"]:
        return False
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await coordinator.async_shutdown()
    if coordinator.sync:
        await coordinator.sync.stop()
        runtime["accounts"].pop(entry.unique_id, None)
    else:
        panel.hide(hass)
        runtime.pop("home", None)
        if task := getattr(coordinator, "classification_task", None):
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        if task := getattr(coordinator, "ai_request", None):
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await coordinator.db.close()
    return True
