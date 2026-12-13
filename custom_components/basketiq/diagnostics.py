async def async_get_config_entry_diagnostics(hass, entry):
    return {
        "kind": entry.data.get("retailer", "household"),
        "engine": entry.data.get("engine"),
        "loaded": entry.state.value,
        "enabled": entry.options.get("enabled", True),
        "version": entry.version,
    }
