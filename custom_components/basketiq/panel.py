"""Authenticated Home Assistant panel transport."""

import asyncio
import json
from datetime import date, timedelta
from pathlib import Path

import probatio as vol
import sqlalchemy as sa
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .ai import classify, explain, read_receipt_image
from .const import DOMAIN
from .core.receipt_document import extract
from .core.reconcile import reconcile
from .database import schema as s
from .database.catalog import PURPOSES, SCOPES, Catalog
from .database.finance import Finance
from .database.imports import import_receipts, parse
from .database.offers import Offers
from .database.purchases import Purchases, normalized
from .database.shopping import Shopping
from .database.store import put, rows

RESOURCE = "/basketiq_static/panel.js"
TEXT = vol.All(str, vol.Length(min=1, max=191))
KEY = vol.Match(r"^[a-zA-Z0-9_]{1,64}$")
CURRENCY = vol.Match(r"^[A-Z]{3}$")
MONEY = vol.All(int, vol.Range(min=-(10**12), max=10**12))
FILTERS = vol.Schema(
    {
        **{
            vol.Optional(field): KEY
            for field in (
                "account",
                "retailer",
                "member",
                "category",
                "equivalent",
                "product",
            )
        },
        vol.Optional("currency"): CURRENCY,
        vol.Optional("search"): TEXT,
        vol.Optional("start"): vol.All(str, date.fromisoformat, date.isoformat),
        vol.Optional("end"): vol.All(str, date.fromisoformat, date.isoformat),
        vol.Optional("minimum"): MONEY,
        vol.Optional("maximum"): MONEY,
    }
)
ASSIGNMENT = {
    vol.Required("scope"): vol.In(("item", "retailer_product", "gtin")),
    vol.Required("target"): KEY,
    vol.Required("canonical"): vol.Any(None, KEY),
}


async def run_ai(hass, home, function, **data):
    if getattr(home, "ai_request", None):
        raise HomeAssistantError("A BasketIQ AI request is already running")
    home.ai_request = asyncio.current_task()
    try:
        return await function(hass, home, **data)
    finally:
        home.ai_request = None


@websocket_api.websocket_command(
    {
        vol.Required("type"): "basketiq/query",
        vol.Required("view"): vol.In(
            (
                "overview",
                "directory",
                "receipts",
                "receipt",
                "products",
                "mapping",
                "coupons",
                "loyalty",
                "budgets",
                "prices",
                "price_index",
                "predictions",
                "rules",
                "notification_settings",
                "mapping_history",
                "suggestions",
            )
        ),
        vol.Optional("filters", default={}): FILTERS,
        vol.Optional("account"): KEY,
        vol.Optional("external"): TEXT,
        vol.Optional("sort", default="newest"): vol.In(("newest", "oldest", "highest")),
        vol.Optional("limit", default=25): vol.All(int, vol.Range(min=1, max=100)),
        vol.Optional("offset", default=0): vol.All(
            int, vol.Range(min=0, max=1_000_000)
        ),
        vol.Optional("month"): vol.Match(r"^\d{4}-(0[1-9]|1[0-2])$"),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def query(hass, connection, msg):
    runtime = hass.data[DOMAIN]
    if not (home := runtime.get("home")):
        connection.send_error(msg["id"], "unavailable", "Household unavailable")
        return
    db = home.db
    view = msg["view"]
    filters = msg["filters"]
    limit, offset = msg["limit"], msg["offset"]
    try:
        if view == "directory":
            result = await Catalog(db).directory()
        elif view == "receipts":
            result = await Catalog(db).receipts(filters, limit, offset, msg["sort"])
        elif view == "receipt":
            result = await db.detail(msg["account"], msg["external"])
            if result:
                result["reconciliation"] = reconcile(result)
                async with db.transaction() as conn:
                    document = await conn.scalar(
                        sa.select(s.raw.c.payload)
                        .select_from(s.raw.join(s.receipts).join(s.accounts))
                        .where(
                            s.raw.c.receipt == result["id"],
                            s.accounts.c.retailer == "lidl_plus",
                        )
                    )
                if document and len(document) <= 500_000:
                    result["document_text"] = await hass.async_add_executor_job(
                        extract, json.loads(document)
                    )
            for item in result.get("items", ()):
                item.pop("image", None)
                item.pop("link", None)
        elif view in ("products", "mapping"):
            result = await Catalog(db).products(
                filters, limit, offset, view == "mapping"
            )
        elif view == "overview":
            finance = Finance(db)
            result = await finance.summary(filters)
            today = dt_util.now().date()
            end = date.fromisoformat(filters.get("end", today.isoformat()))
            start = date.fromisoformat(
                filters.get("start", end.replace(day=1).isoformat())
            )
            result["comparison"] = (
                await finance.compare(filters, start, end)
                if 0 <= (end - start).days <= 366
                else []
            )
        elif view == "budgets":
            today = dt_util.now().date()
            result = await Finance(db).budgets(
                msg.get("month", today.strftime("%Y-%m")), today
            )
        elif view == "price_index":
            end = date.fromisoformat(
                filters.get("end", dt_util.now().date().isoformat())
            )
            start = date.fromisoformat(
                filters.get("start", (end - timedelta(days=29)).isoformat())
            )
            if not 0 <= (end - start).days <= 365:
                raise ValueError("Invalid comparison period")
            reference_end = start - timedelta(days=1)
            reference_start = reference_end - (end - start)
            result = await Purchases(db).price_index(
                {**filters, "start": start.isoformat(), "end": end.isoformat()},
                reference_start.isoformat(),
                reference_end.isoformat(),
            )
        elif view in ("prices", "predictions"):
            today = dt_util.now().date()
            filters.setdefault(
                "start", today.replace(year=max(1, today.year - 1), day=1).isoformat()
            )
            purchases = Purchases(db)
            result = await (
                purchases.prices(filters)
                if view == "prices"
                else purchases.predictions(today, filters)
            )
            result = result[offset : offset + limit]
        elif view == "loyalty":
            result = await db.loyalty(msg["account"])
        elif view == "notification_settings":
            result = home.entry.options.get("notifications", {})
        elif view == "coupons":
            result = await Offers(db).list(msg["account"], limit, offset)
        else:
            table = {
                "rules": s.rules,
                "mapping_history": s.mapping_log,
                "suggestions": s.suggestions,
            }[view]
            async with db.transaction() as conn:
                result = await rows(
                    conn,
                    table.select()
                    .order_by(
                        *(
                            (table.c.stamp.desc(), table.c.id)
                            if view == "mapping_history"
                            else (table.c.id,)
                        )
                    )
                    .limit(limit)
                    .offset(offset),
                )
        if view == "suggestions":
            offers = await Offers(db).for_groups(
                {record["equivalent"] for record in result}
            )
            for record in result:
                record["coupons"] = [
                    offer
                    for offer in offers
                    if offer["equivalent"] == record["equivalent"]
                ]
    except ValueError, OverflowError, KeyError:
        connection.send_error(
            msg["id"], "invalid_format", "Check the selected filters and inputs"
        )
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "basketiq/edit",
        vol.Required("operation"): vol.In(
            (
                "catalog",
                "assign",
                "rule",
                "budget",
                "suggestions",
                "generate",
                "classify",
                "cancel_ai",
                "explain",
                "receipt_image",
                "import",
                "retry_receipt",
                "automation",
                "notification_settings",
                "undo",
                "merge_product",
                "merge_category",
                "effective_rule",
                "package",
                "stock_override",
                "coupon_link",
            )
        ),
        vol.Required("data"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def edit(hass, connection, msg):
    if not (home := hass.data[DOMAIN].get("home")):
        connection.send_error(msg["id"], "unavailable", "Household unavailable")
        return
    catalog = Catalog(home.db)
    operation = msg["operation"]
    try:
        if operation == "catalog":
            data = vol.Schema(
                {
                    vol.Required("kind"): vol.In(("category", "group", "product")),
                    vol.Required("name"): TEXT,
                    **{
                        vol.Optional(field): vol.Any(None, KEY)
                        for field in ("key", "parent", "category", "equivalent")
                    },
                    vol.Optional("archived"): bool,
                }
            )(msg["data"])
            result = await catalog.edit(**data)
        elif operation == "assign":
            data = vol.Schema(
                {
                    vol.Required("assignments"): vol.All(
                        [ASSIGNMENT], vol.Length(min=1, max=100)
                    ),
                }
            )(msg["data"])
            result = await catalog.assign(
                (row["scope"], row["target"], row["canonical"])
                for row in data["assignments"]
            )
        elif operation == "effective_rule":
            data = vol.Schema(
                {
                    vol.Required("item"): KEY,
                    vol.Required("purpose"): vol.In(PURPOSES),
                }
            )(msg["data"])
            result = await catalog.effective_rule(**data)
        elif operation == "rule":
            data = vol.Schema(
                {
                    vol.Required("scope"): vol.In((*SCOPES, "household", "group")),
                    vol.Required("target"): KEY,
                    vol.Required("purpose"): vol.In(
                        (*PURPOSES, "coupon_auto", "todo_complete")
                    ),
                    vol.Required("enabled"): vol.Any(None, bool),
                }
            )(msg["data"])
            result = await catalog.rule(**data)
        elif operation == "coupon_link":
            data = vol.Schema(
                {
                    vol.Required("coupon"): KEY,
                    vol.Required("scope"): vol.In(("product", "group", "category")),
                    vol.Required("target"): KEY,
                    vol.Required("enabled"): bool,
                }
            )(msg["data"])
            result = await Offers(home.db).link(**data)
        elif operation == "stock_override":
            data = vol.Schema(
                {
                    vol.Required("equivalent"): KEY,
                    vol.Required("unit"): vol.In(("kg", "l", "piece")),
                    vol.Optional("quantity", default=None): vol.Any(
                        None, vol.Match(r"^\d{1,8}([./]\d{1,8})?$")
                    ),
                    vol.Optional(
                        "observed", default=dt_util.now().date().isoformat()
                    ): vol.All(str, date.fromisoformat, date.isoformat),
                    vol.Optional("interval", default=None): vol.Any(
                        None, vol.All(int, vol.Range(min=1, max=366))
                    ),
                }
            )(msg["data"])
            result = await Purchases(home.db).stock_override(**data)
        elif operation == "package":
            data = vol.Schema(
                {
                    vol.Required("product"): KEY,
                    vol.Required("size"): TEXT,
                    vol.Required("unit"): vol.In(("g", "kg", "ml", "l", "piece")),
                    vol.Required("count"): vol.All(int, vol.Range(min=1, max=1000)),
                }
            )(msg["data"])
            if not normalized(data["size"], data["unit"]):
                raise ValueError("Invalid package size")
            key = data.pop("product")
            async with home.db.transaction() as conn:
                if not await conn.scalar(
                    sa.select(s.products.c.id).where(s.products.c.id == key)
                ):
                    raise ValueError("Unknown retailer product")
                await put(conn, s.packages, key, **data)
            result = None
        elif operation == "undo":
            data = vol.Schema({vol.Required("change"): KEY})(msg["data"])
            result = await catalog.undo(**data)
        elif operation in ("merge_product", "merge_category"):
            data = vol.Schema(
                {vol.Required("source"): KEY, vol.Required("destination"): KEY}
            )(msg["data"])
            merge = (
                catalog.merge_product
                if operation == "merge_product"
                else catalog.merge_category
            )
            result = await merge(**data)
        elif operation == "notification_settings":
            time = vol.Any("", vol.Match(r"^([01][0-9]|2[0-3]):[0-5][0-9]$"))
            data = vol.Schema(
                {
                    vol.Optional("entity", default=""): vol.Any(
                        "", vol.Match(r"^notify\.[a-z0-9_]+$")
                    ),
                    vol.Optional("cooldown", default=0): vol.All(
                        int, vol.Range(min=0, max=1440)
                    ),
                    vol.Optional("quiet_start", default=""): time,
                    vol.Optional("quiet_end", default=""): time,
                    vol.Optional("snooze_until", default=""): vol.Any(
                        "", vol.All(str, date.fromisoformat, date.isoformat)
                    ),
                    vol.Required("kinds"): vol.All(
                        [
                            vol.In(
                                (
                                    "budget_threshold",
                                    "budget_exceeded",
                                    "predicted_overspending",
                                    "unmapped_product",
                                    "restricted_purchase",
                                    "auth_failure",
                                    "sync_failure",
                                    "expiring_coupon",
                                    "new_receipt",
                                    "new_coupon",
                                )
                            )
                        ],
                        vol.Length(max=10),
                    ),
                }
            )(msg["data"])
            hass.config_entries.async_update_entry(
                home.entry, options={**home.entry.options, "notifications": data}
            )
            result = None
        elif operation == "automation":
            data = vol.Schema(
                {
                    vol.Required("equivalent"): KEY,
                    vol.Required("add_enabled"): bool,
                    vol.Required("lead_days"): vol.All(int, vol.Range(min=0, max=3)),
                    vol.Required("minimum_confidence"): vol.All(
                        int, vol.Range(min=1, max=100)
                    ),
                }
            )(msg["data"])
            async with home.db.transaction() as conn:
                await put(conn, s.automation, data["equivalent"], **data)
            result = None
        elif operation == "retry_receipt":
            data = vol.Schema(
                {
                    vol.Required("account"): KEY,
                    vol.Required("external"): TEXT,
                }
            )(msg["data"])
            account = hass.data[DOMAIN]["accounts"].get(data["account"])
            if not account or not account.enabled:
                raise ValueError("Account unavailable")
            try:
                await account.sync.retry_receipt(data["external"])
            except Exception as exc:
                raise HomeAssistantError("Receipt retry failed") from exc
            result = None
        elif operation == "import":
            data = vol.Schema(
                {
                    vol.Required("source"): vol.All(
                        str, vol.Length(min=1, max=500_000)
                    ),
                    vol.Required("format"): vol.In(("json", "csv")),
                }
            )(msg["data"])
            purchases = await hass.async_add_executor_job(
                parse, data["source"], data["format"]
            )
            result = await import_receipts(home.db, purchases)
        elif operation == "generate":
            vol.Schema({})(msg["data"])
            result = await Shopping(home.db).generate(dt_util.now().date())
        elif operation == "suggestions":
            data = vol.Schema(
                {
                    vol.Required("keys"): vol.All([KEY], vol.Length(min=1, max=100)),
                    vol.Required("status"): vol.In(
                        ("added", "accepted", "rejected", "snoozed")
                    ),
                    vol.Optional("name"): TEXT,
                    vol.Optional("quantity"): vol.Match(r"^\d{1,8}([./]\d{1,8})?$"),
                    vol.Optional("snooze"): vol.All(
                        str, date.fromisoformat, date.isoformat
                    ),
                }
            )(msg["data"])
            result = await Shopping(home.db).feedback(
                today=dt_util.now().date().isoformat(), **data
            )
            if data["status"] == "added":
                await home.shopping_list.async_refresh_list()
        elif operation == "cancel_ai":
            vol.Schema({})(msg["data"])
            if task := getattr(home, "ai_request", None):
                task.cancel()
            result = None
        elif operation == "receipt_image":
            data = vol.Schema(
                {
                    vol.Required("entity"): vol.Match(r"^ai_task\.[a-z0-9_]+$"),
                    vol.Required("source"): vol.All(str, vol.Length(min=1, max=512)),
                }
            )(msg["data"])
            result = await run_ai(
                hass, home, read_receipt_image, context=connection.context(msg), **data
            )
        elif operation == "explain":
            data = vol.Schema(
                {
                    vol.Required("entity"): vol.Match(r"^ai_task\.[a-z0-9_]+$"),
                    vol.Required("period"): vol.In(("week", "month")),
                }
            )(msg["data"])
            result = await run_ai(
                hass, home, explain, context=connection.context(msg), **data
            )
        elif operation == "classify":
            data = vol.Schema(
                {
                    vol.Required("entity"): vol.Match(r"^ai_task\.[a-z0-9_]+$"),
                    vol.Required("item"): KEY,
                }
            )(msg["data"])
            result = await run_ai(
                hass, home, classify, context=connection.context(msg), **data
            )
        else:
            data = vol.Schema(
                {
                    vol.Required("name"): TEXT,
                    vol.Required("currency"): CURRENCY,
                    vol.Required("scope"): vol.In(
                        (
                            "household",
                            "category",
                            "equivalent",
                            "product",
                            "member",
                            "retailer",
                        )
                    ),
                    vol.Optional("target", default=""): vol.Any("", KEY),
                    vol.Optional("period", default=""): vol.Any(
                        "", vol.Match(r"^\d{4}-(0[1-9]|1[0-2])$")
                    ),
                    vol.Required("amount"): vol.All(MONEY, vol.Range(min=1)),
                    vol.Optional("threshold", default=80): vol.All(
                        int, vol.Range(min=1, max=100)
                    ),
                }
            )(msg["data"])
            result = await Finance(home.db).budget(**data)
    except asyncio.CancelledError:
        connection.send_error(msg["id"], "cancelled", "Request cancelled")
        raise
    except (
        ValueError,
        ZeroDivisionError,
        TimeoutError,
        HomeAssistantError,
        sa.exc.IntegrityError,
    ):
        connection.send_error(
            msg["id"], "invalid_format", "Invalid input or missing catalog entry"
        )
        return
    connection.send_result(msg["id"], result)


async def register(hass):
    websocket_api.async_register_command(hass, query)
    websocket_api.async_register_command(hass, edit)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                RESOURCE, str(Path(__file__).parent / "frontend" / "panel.js"), False
            )
        ]
    )


async def show(hass):
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=DOMAIN,
        webcomponent_name="basketiq-panel",
        sidebar_title="BasketIQ",
        sidebar_icon="mdi:basket",
        module_url=RESOURCE,
        require_admin=True,
    )


def hide(hass):
    frontend.async_remove_panel(hass, DOMAIN)
