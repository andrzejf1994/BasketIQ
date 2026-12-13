from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass, entry):
    account = hass.data.get(DOMAIN, {}).get("accounts", {}).get(entry.unique_id)
    return {
        "kind": entry.data.get("retailer", "household"),
        "engine": entry.data.get("engine"),
        "loaded": entry.state.value,
        "enabled": entry.options.get("enabled", True),
        "version": entry.version,
        "synchronization": account.sync.report if account else None,
    }
