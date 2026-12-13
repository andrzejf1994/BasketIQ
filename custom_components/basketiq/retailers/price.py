"""Store-specific current observations from the existing Biedronka price card."""

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import InvalidOperation

from homeassistant.exceptions import HomeAssistantError

from ..core.models import money
from .adapters import AUTH_ERRORS
from .transport import RateLimited


async def query_product(sync, operation, **params):
    async with sync.lock:
        now = datetime.now(UTC)
        if sync.stopped or (sync.retry and now < sync.retry):
            raise HomeAssistantError("Account unavailable or in backoff")
        try:
            async with asyncio.timeout(30):
                return await sync.client.product(operation, **params)
        except AUTH_ERRORS:
            sync.emit("sync_problem", "auth")
            raise HomeAssistantError("Retailer authentication required") from None
        except RateLimited as exc:
            sync.retry = now + timedelta(seconds=max(60, exc.wait))
            sync.retry_reason = "rate_limited"
            raise HomeAssistantError("Retailer rate limit reached") from None
        except Exception:
            raise HomeAssistantError("Retailer price lookup failed") from None


async def search(sync, query):
    data = await query_product(sync, "product_search", query=query)
    if isinstance(data, dict):
        data = data.get("results", data.get("products", data.get("data")))
    if not isinstance(data, list):
        return []
    results = []
    for row in data[:25]:
        if not isinstance(row, dict) or not isinstance(row.get("name"), str):
            continue

        def identifier(value):
            if isinstance(value, (str, int)) and not isinstance(value, bool):
                value = str(value)
                if value.isascii() and value.isdigit() and len(value) <= 24:
                    return value
            return None

        results.append(
            {
                "name": row["name"][:191],
                "ean": identifier(row.get("ean")),
                "retailer_code": identifier(row.get("sap")),
            }
        )
    return results


async def current_price(sync, store, ean):
    card = await query_product(sync, "product_price", store_code=store, ean=ean)
    data = card if isinstance(card, dict) else {}
    if isinstance(data.get("data"), dict):
        data = data["data"]

    def amount(*fields):
        for field in fields:
            value = data.get(field)
            if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                try:
                    parsed = money(value)
                except ValueError, InvalidOperation:
                    continue
                if parsed is not None and 0 <= parsed <= 10**12:
                    return parsed
        return None

    available = data.get("available")
    if not isinstance(available, bool) and "product_stock" in sync.client.caps.products:
        try:
            stock = await query_product(
                sync, "product_stock", store_code=store, ean=ean
            )
        except HomeAssistantError:
            stock = None
        if isinstance(stock, dict):
            if isinstance(stock.get("data"), dict):
                stock = stock["data"]
            available = stock.get("available")
    return {
        "store": store,
        "ean": ean,
        "currency": "PLN",
        "observed": datetime.now(UTC).isoformat(),
        "current": amount("price"),
        "regular": amount("regular_price", "regularPrice"),
        "promotional": amount("promotional_price", "promotionalPrice"),
        "available": available if isinstance(available, bool) else None,
    }
