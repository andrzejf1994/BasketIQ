"""Browser Companion login shared by two retailers."""

import asyncio
import re
from urllib.parse import parse_qs, urlsplit

from ha_browser_companion import captured_query
from ha_browser_companion.client import (
    API_PORT,
    CompanionEndpoint,
    CompanionError,
    addon_is_available,
    async_health_ok,
    base_url_from_slug,
)
from homeassistant.helpers.hassio import is_hassio


def callback_value(captured: dict, key: str) -> str | None:
    value = captured_query(captured, key)
    if value:
        return value
    url = urlsplit(str(captured.get("url") or ""))
    return (parse_qs(url.query or url.fragment).get(key) or [None])[0]


class DiscoveryError(Exception):
    """A safe translated reason for a discovery failure."""


async def discover(hass, session):
    """Discover the installed add-on using Core's Supervisor client."""
    if not is_hassio(hass):
        raise DiscoveryError("requires_supervisor")
    from aiohasupervisor.exceptions import SupervisorError
    from homeassistant.components.hassio import get_supervisor_client

    try:
        async with asyncio.timeout(10):
            addons = get_supervisor_client(hass).addons
            installed = await addons.list()
    except (SupervisorError, TimeoutError, OSError, KeyError) as exc:
        raise DiscoveryError("supervisor_unavailable") from exc

    companions = [
        addon
        for addon in installed
        if re.fullmatch(r"[a-z0-9_]+", addon.slug)
        and addon.slug.endswith("browser_companion")
    ]
    if not companions:
        raise DiscoveryError("requires_companion")
    running = [addon for addon in companions if addon_is_available(addon)]
    if not running:
        raise DiscoveryError("companion_stopped")
    for addon in running:
        hosts = []
        try:
            async with asyncio.timeout(5):
                info = await addons.addon_info(addon.slug)
            if info.hostname and re.fullmatch(r"[a-zA-Z0-9.-]+", info.hostname):
                hosts.append(f"http://{info.hostname}:{API_PORT}")
        except SupervisorError, TimeoutError, OSError:
            pass  # Supervisor's standard slug-to-DNS mapping also works without details.
        hosts.append(base_url_from_slug(addon.slug))
        for base_url in dict.fromkeys(hosts):
            if await async_health_ok(session, base_url):
                return CompanionEndpoint(base_url, addon.slug)
    raise DiscoveryError("companion_unreachable")


def session_failure(error):
    """Translate known failure classes without exposing browser or retailer payloads."""
    if isinstance(error, DiscoveryError):
        return str(error)
    if isinstance(error, TimeoutError) or (
        isinstance(error, CompanionError) and error.code in ("timeout", "expired")
    ):
        return "companion_timeout"
    if isinstance(error, CompanionError):
        if error.code == "cannot_connect":
            return "companion_unreachable"
        if error.code == "browser_unavailable":
            return "companion_browser_unavailable"
        if error.code in ("not_found", "get_failed_404"):
            return "companion_session_lost"
    return "companion_session_failed"
