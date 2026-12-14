from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass, entry):
    account = hass.data.get(DOMAIN, {}).get("accounts", {}).get(entry.unique_id)
    from .core.maintenance import statuses

    return {
        "sources": await statuses(account.sync)
        if account and hasattr(account.sync, "db")
        else {},
        "kind": entry.data.get("retailer", "household"),
        "engine": entry.data.get("engine"),
        "loaded": entry.state.value,
        "enabled": entry.options.get("enabled", True),
        "version": entry.version,
        "synchronization": account.sync.report if account else None,
    }
