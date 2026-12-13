import asyncio
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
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


async def async_setup_entry(hass, entry: ConfigEntry[Coordinator]):
    runtime = hass.data[DOMAIN]
    if entry.unique_id == HOUSE:
        try:
            db = await Store.open(
                entry.data, Path(hass.config.path("basketiq", "basketiq.db"))
            )
        except Exception:
            database_issue(hass, True)
            raise ConfigEntryNotReady("Database unavailable") from None
        coordinator = Coordinator(hass, entry, db)
        coordinator.ai_lock = asyncio.Lock()
        coordinator.automation_lock = asyncio.Lock()
        runtime["home"] = coordinator
    else:
        if not (home := runtime.get("home")):
            raise ConfigEntryNotReady("Configure household first")
        db = home.db

        async def save(update):
            hass.config_entries.async_update_entry(entry, data={**entry.data, **update})

        client = adapter(async_create_clientsession(hass), entry.data, save)
        name = entry.data["retailer"]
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
        runtime["accounts"][entry.unique_id] = coordinator
    entry.runtime_data = coordinator
    platforms_ready = panel_visible = False
    try:
        if not coordinator.sync:
            await Catalog(db).seed_categories()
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
        if task := getattr(coordinator, "ai_request", None):
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await coordinator.db.close()
    return True
