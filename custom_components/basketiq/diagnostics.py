from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass, entry):
    account = hass.data.get(DOMAIN, {}).get("accounts", {}).get(entry.unique_id)
    from .core.maintenance import statuses

    authorization = "registration_required"
    if (
        entry.data.get("retailer") == "zabka"
        and account
        and (auth := getattr(account.sync.client.api, "auth", None))
        and auth.provider
    ):
        from time import time

        from .retailers.zabka import PARTNER, ZAPPKA

        now = time()
        authorization = {
            "firebase": auth.data.get("firebase_expiry", 0) > now,
            "app_check": bool(auth.check and auth.check["expires"] > now),
            "application": auth.grants.get(ZAPPKA, {}).get("expires", 0) > now,
            "partner": auth.grants.get(PARTNER, {}).get("expires", 0) > now,
        }

    return {
        "sources": await statuses(
            account.sync, portal_configured=bool(entry.data.get("portal_session"))
        )
        if account and hasattr(account.sync, "db")
        else {},
        "authorization": {
            "dm": "web_sso" if entry.data.get("sso_cookies") else "web_login",
            "action": "login_only_refresh_unverified",
            "zabka": authorization,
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
