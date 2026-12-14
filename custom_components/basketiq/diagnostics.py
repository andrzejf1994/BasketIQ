from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass, entry):
    account = hass.data.get(DOMAIN, {}).get("accounts", {}).get(entry.unique_id)
    from .core.maintenance import statuses

    return {
        "sources": await statuses(
            account.sync, portal_configured=bool(entry.data.get("portal_session"))
        )
        if account and hasattr(account.sync, "db")
        else {},
        "authorization": {
            "dm": "on_demand_attestation_unavailable",
            "action": "login_only_refresh_unverified",
            "zabka": "app_check_unavailable",
            "rossmann": "primary_jwt_only",
            "lidl_plus": "refresh_acceptance_pending",
            "biedronka": "rotating_refresh",
        }.get(entry.data.get("retailer")),
        "login_required": bool(entry.data.get("login_required")),
        "kind": entry.data.get("retailer", "household"),
        "engine": entry.data.get("engine"),
        "loaded": entry.state.value,
        "enabled": entry.options.get("enabled", True),
        "version": entry.version,
        "synchronization": account.sync.report if account else None,
    }
