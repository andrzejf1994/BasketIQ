from datetime import timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

import probatio as vol
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .database.finance import Finance
from .database.purchases import Purchases
from .database.shopping import Shopping
from .database.store import dump
from .panel import FILTERS, KEY


def export(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", dir=path.parent, encoding="utf-8", delete=False
    ) as file:
        tmp = Path(file.name)
        try:
            file.write(dump(data))
            file.flush()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def register(hass):
    async def handle(call):
        runtime = hass.data[DOMAIN]
        home = runtime.get("home")
        if not home:
            raise ServiceValidationError("Household unavailable")
        name = call.service
        data = call.data
        key = data.get("account")
        account = runtime["accounts"].get(key) if key else home
        if name == "activate" and data.get("external") == "*":
            raise ServiceValidationError("Use the bulk action")
        if name == "export":
            path = Path(hass.config.path("basketiq", "export.json"))
            await hass.async_add_executor_job(export, path, await home.db.snapshot())
            return
        if name == "receipts":
            return {
                "receipts": await home.db.receipts(
                    key, data.get("limit", 50), data.get("offset", 0)
                )
            }
        if name == "receipt":
            return await home.db.detail(key, data["external"])
        if not account:
            raise ServiceValidationError("Unknown account")
        if name in ("refresh", "historical"):
            await account.refresh(name == "historical")
            return
        if name in [
            "open_gift",
            "reveal_scratch",
            "gift_status",
            "scratch_status",
            "action_search",
            "coupon_products",
        ]:
            from .core.actions import manual

            try:
                return await manual(account, name, data.get("external"))
            except Exception:
                raise ServiceValidationError("Retailer operation unavailable") from None
        caps = account.sync.client.caps
        if name == "coupons" and caps.coupons:
            return {"coupons": await home.db.coupons(key)}
        if (name == "shake" and caps.shake) or (
            name in ("activate", "activate_all") and caps.activation
        ):
            await account.activate(data.get("external", "*"))
            return
        raise ServiceValidationError("Unsupported operation")

    for name in (
        "refresh",
        "historical",
        "receipts",
        "receipt",
        "coupons",
        "open_gift",
        "reveal_scratch",
        "gift_status",
        "scratch_status",
        "action_search",
        "coupon_products",
        "activate",
        "activate_all",
        "shake",
        "export",
    ):
        fields = {}
        if name != "export":
            marker = (
                vol.Optional
                if name in ("refresh", "historical", "receipts")
                else vol.Required
            )
            fields[marker("account")] = vol.Match("^[a-f0-9]{64}$")
        if name == "scratch_status":
            fields[vol.Optional("external")] = vol.All(str, vol.Length(min=1, max=191))
        if name in (
            "activate",
            "receipt",
            "action_search",
            "open_gift",
            "reveal_scratch",
            "coupon_products",
        ):
            fields[vol.Required("external")] = vol.All(str, vol.Length(min=1, max=191))
        if name == "receipts":
            fields.update(
                {
                    vol.Optional("limit"): vol.All(int, vol.Range(min=1, max=500)),
                    vol.Optional("offset"): vol.All(int, vol.Range(min=0)),
                }
            )
        response = (
            SupportsResponse.ONLY
            if name
            in (
                "receipts",
                "receipt",
                "coupons",
                "open_gift",
                "reveal_scratch",
                "gift_status",
                "scratch_status",
                "action_search",
                "coupon_products",
            )
            else SupportsResponse.NONE
        )
        async_register_admin_service(
            hass,
            DOMAIN,
            name,
            handle,
            schema=vol.Schema(fields),
            supports_response=response,
        )

    async def advanced(call):
        if not (home := hass.data[DOMAIN].get("home")):
            raise ServiceValidationError("Household unavailable")
        today = dt_util.now().date()
        filters = dict(call.data.get("filters", {}))
        try:
            if call.service == "nearby_stock":
                from .retailers.adapters import gtin
                from .retailers.price import query_product

                account = hass.data[DOMAIN]["accounts"].get(call.data["account"])
                if (
                    not account
                    or not account.enabled
                    or account.sync.name != "biedronka"
                    or not gtin(call.data["ean"])
                ):
                    raise ServiceValidationError("Invalid account or EAN")
                return {
                    "stores": await query_product(
                        account.sync,
                        "product_stock_nearby",
                        ean=call.data["ean"],
                        latitude=call.data["latitude"],
                        longitude=call.data["longitude"],
                        user_store=call.data.get("user_store"),
                    )
                }
            if call.service == "analytics":
                return await Finance(home.db).summary(filters)
            if call.service == "budgets":
                month = call.data.get("month", today.strftime("%Y-%m"))
                return {"budgets": await Finance(home.db).budgets(month, today)}
            if call.service == "predictions":
                filters.setdefault("start", (today - timedelta(days=366)).isoformat())
                return {
                    "predictions": await Purchases(home.db).predictions(
                        today, filters, occurrences=True
                    )
                }
            shopping = Shopping(home.db)
            if call.service == "generate_suggestions":
                await shopping.generate(today)
            else:
                await shopping.feedback(
                    call.data["suggestions"], "added", today.isoformat()
                )
                await home.shopping_list.async_refresh_list()
            home.async_set_updated_data(await home.read())
        except (ValueError, KeyError) as exc:
            raise ServiceValidationError(str(exc)) from exc

    for name, fields, response in (
        (
            "nearby_stock",
            {
                vol.Required("account"): KEY,
                vol.Required("ean"): str,
                vol.Required("latitude"): vol.All(
                    vol.Coerce(float), vol.Range(min=-90, max=90)
                ),
                vol.Required("longitude"): vol.All(
                    vol.Coerce(float), vol.Range(min=-180, max=180)
                ),
                vol.Optional("user_store"): vol.Match(r"^\d{1,12}$"),
            },
            SupportsResponse.ONLY,
        ),
        ("analytics", {vol.Optional("filters"): FILTERS}, SupportsResponse.ONLY),
        (
            "budgets",
            {vol.Optional("month"): vol.Match(r"^\d{4}-(0[1-9]|1[0-2])$")},
            SupportsResponse.ONLY,
        ),
        ("predictions", {vol.Optional("filters"): FILTERS}, SupportsResponse.ONLY),
        ("generate_suggestions", {}, SupportsResponse.NONE),
        (
            "add_suggestions",
            {vol.Required("suggestions"): vol.All([KEY], vol.Length(min=1, max=100))},
            SupportsResponse.NONE,
        ),
    ):
        async_register_admin_service(
            hass,
            DOMAIN,
            name,
            advanced,
            schema=vol.Schema(fields),
            supports_response=response,
        )
