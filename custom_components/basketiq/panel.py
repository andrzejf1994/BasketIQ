"""Authenticated Home Assistant panel transport."""

import asyncio
import json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

import probatio as vol
import sqlalchemy as sa
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .ai import classify, enqueue, explain, read_receipt_image
from .automation import LABELS
from .const import DOMAIN
from .core.receipt_document import extract, layout, pdf
from .core.reconcile import reconcile
from .database import classification
from .database import schema as s
from .database.catalog import PURPOSES, SCOPES, Catalog, line_source
from .database.finance import Finance, rational, signed_amount
from .database.imports import import_receipts, parse
from .database.offers import Offers
from .database.purchases import Purchases, normalized
from .database.shopping import Shopping
from .database.store import put, rows
from .external_todo import add as add_external
from .external_todo import destinations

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
                "retailer_product",
            )
        },
        vol.Optional("currency"): CURRENCY,
        vol.Optional("search"): TEXT,
        vol.Optional("conflicts"): vol.In(("on",)),
        vol.Optional("label"): TEXT,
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
                "name_mappings",
                "split_items",
                "split_history",
                "ai_queue",
                "shrinkflation",
                "todo_destinations",
                "overview",
                "upcoming",
                "shopping_items",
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
        vol.Optional("sort", default="newest"): vol.In(
            ("newest", "oldest", "highest", "frequent", "increase", "decrease")
        ),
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
        if msg.get("sort", "newest") not in {"newest", "highest", "oldest"} and not (
            view in ("products", "mapping")
            and msg["sort"] == "frequent"
            or view == "prices"
            and msg["sort"] in ("increase", "decrease")
        ):
            raise ValueError("Invalid sort for this view")
        if view == "name_mappings":
            result = await classification.search(db, filters, limit, offset)
        elif view == "ai_queue":
            async with db.transaction() as conn:
                queue = await rows(
                    conn,
                    sa.select(s.ai_queue, s.items.c.name)
                    .outerjoin(s.items, s.items.c.id == s.ai_queue.c.item)
                    .order_by(s.ai_queue.c.stamp.desc(), s.ai_queue.c.id)
                    .limit(limit)
                    .offset(offset),
                )
                counts = dict(
                    (
                        await conn.execute(
                            sa.select(s.ai_queue.c.status, sa.func.count()).group_by(
                                s.ai_queue.c.status
                            )
                        )
                    )
                    .tuples()
                    .all()
                )
            for row in queue:
                if row["payload"]:
                    row.update(json.loads(row["payload"]))
                row.pop("payload", None)
            result = {"rows": queue, "counts": counts}
        elif view == "shrinkflation":
            filters.setdefault(
                "start", (dt_util.now().date() - timedelta(days=366)).isoformat()
            )
            result = (await Purchases(db).shrinkflation(filters))[
                offset : offset + limit
            ]
        elif view == "split_history":
            result = await Catalog(db).split_history()
        elif view == "split_items":
            result = await Catalog(db).split_items(filters["product"], limit, offset)
        elif view == "todo_destinations":
            result = {
                "entities": destinations(hass, home),
                "settings": home.entry.options.get("todo_destinations", {}),
            }
        elif view == "directory":
            result = await Catalog(db).directory()
            for row in result["accounts"]:
                account = runtime.get("accounts", {}).get(row["id"])
                row["enabled"] = bool(account and account.enabled)
                if account:
                    row["activation"] = account.sync.client.caps.activation
                    row["sync"] = account.sync.report
                    row["busy"] = account.sync.lock.locked()
                    from .core.maintenance import statuses

                    row["jobs"] = await statuses(
                        account.sync,
                        portal_configured=bool(
                            account.entry.data.get("portal_session")
                        ),
                    )
                    from .core.actions import overview

                    row.update(await overview(account.sync))
        elif view == "shopping_items":
            async with db.transaction() as conn:
                result = {
                    "entity": getattr(home.shopping_list, "entity_id", None),
                    "items": await rows(
                        conn,
                        s.todo_items.select()
                        .order_by(
                            s.todo_items.c.status.desc(),
                            s.todo_items.c.created.desc(),
                            s.todo_items.c.id,
                        )
                        .offset(offset)
                        .limit(limit),
                    ),
                }
        elif view == "upcoming":
            today = dt_util.now().date()
            coupons = s.coupons.c
            offers = (
                sa.select(
                    coupons.account, coupons.title, coupons.end, s.accounts.c.retailer
                )
                .join(s.accounts)
                .where(
                    coupons.status.in_(("active", "available")),
                    coupons.end >= today.isoformat(),
                    coupons.end < (today + timedelta(days=8)).isoformat(),
                )
                .order_by(coupons.end)
            )
            for key, column in [
                ("account", coupons.account),
                ("retailer", s.accounts.c.retailer),
            ]:
                if key in filters:
                    offers = offers.where(column == filters[key])
            async with db.transaction() as conn:
                result = {
                    "coupons": await rows(conn, offers.limit(5)),
                    "suggestions": await rows(
                        conn,
                        sa.select(
                            s.suggestions.c.name,
                            s.suggestions.c.predicted,
                            s.suggestions.c.quantity,
                            s.suggestions.c.unit,
                        )
                        .where(s.suggestions.c.status.in_(("pending", "accepted")))
                        .order_by(s.suggestions.c.predicted)
                        .limit(5),
                    ),
                }

        elif view == "receipts":
            result = await Catalog(db).receipts(filters, limit, offset, msg["sort"])
        elif view == "receipt":
            result = await db.detail(msg["account"], msg["external"])
            if result:
                result["reconciliation"] = reconcile(result)
                async with db.transaction() as conn:
                    document = await conn.scalar(
                        sa.select(s.raw.c.payload).where(
                            s.raw.c.receipt == result["id"]
                        )
                    )
                if document and len(document) <= 3_000_000:
                    raw = await hass.async_add_executor_job(json.loads, document)
                    result["document_pdf"] = await hass.async_add_executor_job(pdf, raw)
                if (
                    document
                    and len(document) <= 500_000
                    and result["retailer"] in ("lidl_plus", "zabka")
                ):
                    result["document_text"] = await hass.async_add_executor_job(
                        extract, raw
                    )
                    result["document_html"] = await hass.async_add_executor_job(
                        layout, raw
                    )
            if result:
                async with db.transaction() as conn:
                    lines = await rows(
                        conn,
                        sa.select(
                            s.items.c.id,
                            s.canonical.c.id.label("canonical"),
                            s.canonical.c.name.label("canonical_name"),
                            signed_amount().label("paid"),
                            s.line_discounts.c.amount.label("allocated"),
                        )
                        .select_from(line_source())
                        .where(s.items.c.receipt == result["id"]),
                    )
                by_id = {row["id"]: row for row in lines}
                for item in result["items"]:
                    item.update(by_id.get(item["id"], {}))
                    try:
                        quantity = Decimal(
                            (item.get("quantity") or "0").replace(",", ".")
                        )
                    except InvalidOperation:
                        continue
                    if (
                        item.get("paid") is not None
                        and quantity.is_finite()
                        and 0 < quantity <= 1000000
                        and quantity.as_tuple().exponent >= -9
                    ):
                        item["effective_price"] = rational(
                            Fraction(item["paid"]) / Fraction(quantity)
                        )

            for item in result.get("items", ()):
                item.pop("image", None)
                item.pop("link", None)
        elif view in ("products", "mapping"):
            result = await Catalog(db).products(
                filters, limit, offset, view == "mapping", msg["sort"]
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
            years = 3 if view == "predictions" else 1
            filters.setdefault(
                "start",
                today.replace(year=max(1, today.year - years), day=1).isoformat(),
            )
            purchases = Purchases(db)
            result = await (
                purchases.prices(filters)
                if view == "prices"
                else purchases.predictions(today, filters, occurrences=True)
            )
            if view == "prices" and msg["sort"] in ("increase", "decrease"):

                def change(row):
                    value = row["change_percent"]
                    return (
                        Fraction(value["numerator"], value["denominator"])
                        if value
                        else 0
                    )

                sign = 1 if msg["sort"] == "increase" else -1
                result = sorted(
                    (r for r in result if sign * change(r) > 0),
                    key=change,
                    reverse=sign > 0,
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
            async with db.transaction() as conn:
                linked = {
                    row["suggestion"]: row
                    for row in await rows(
                        conn,
                        s.external_todo.select().where(
                            s.external_todo.c.suggestion.in_(
                                [record["id"] for record in result]
                            )
                        ),
                    )
                }
            offers = await Offers(db).for_groups(
                {record["equivalent"] for record in result}
            )
            for record in result:
                if link := linked.get(record["id"]):
                    record["destination"] = link["entity"]
                    record["write_status"] = link["status"]
                elif record["todo_id"]:
                    record["destination"] = "owned"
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
                "name_mapping",
                "category_delete",
                "review",
                "reclassify",
                "split",
                "confirm_shrinkflation",
                "queue_ai",
                "cancel_queued_ai",
                "undo_split",
                "similarity",
                "todo_destination",
                "current_price",
                "product_search",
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
                "open_gift",
                "reveal_scratch",
                "gift_status",
                "scratch_status",
                "action_search",
                "coupon_products",
                "retry_receipt",
                "repair",
                "history",
                "pause_history",
                "inbox",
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
        if operation == "name_mapping":
            data = vol.Schema(
                {
                    vol.Required("retailer"): KEY,
                    vol.Required("name"): TEXT,
                    vol.Required("category"): vol.Any(KEY, None),
                }
            )(msg["data"])
            result = await classification.change(home.db, **data)
        elif operation == "category_delete":
            data = vol.Schema({vol.Required("key"): KEY})(msg["data"])
            if data["key"] in home.entry.options.get("todo_destinations", {}).get(
                "category", {}
            ):
                raise ValueError("Category in use")
            async with home.db.transaction() as conn:
                result = await classification.remove_category(conn, data["key"])
        elif operation == "review":
            data = vol.Schema({vol.Required("item"): KEY})(msg["data"])
            async with home.db.transaction() as conn:
                result = await classification.review(conn, data["item"])
        elif operation == "reclassify":
            task = getattr(home, "classification_task", None)
            if task is None or task.done():
                home.classification_task = home.entry.async_create_background_task(
                    hass,
                    classification.run_history(home.db),
                    "BasketIQ local classification",
                )
            result = True
        elif operation == "queue_ai":
            data = vol.Schema(
                {
                    vol.Required("entity"): vol.Match(r"^ai_task\.[a-z0-9_]+$"),
                    vol.Required("items"): vol.All([KEY], vol.Length(min=1, max=100)),
                    vol.Required("batch_size"): vol.All(int, vol.Range(min=1, max=20)),
                }
            )(msg["data"])
            if not hass.states.get(data["entity"]):
                raise ValueError("AI Task entity unavailable")
            result = await enqueue(home, **data)
        elif operation == "cancel_queued_ai":
            data = vol.Schema({vol.Required("key"): KEY})(msg["data"])
            async with home.db.transaction() as conn:
                await conn.execute(
                    s.ai_queue.update()
                    .where(
                        s.ai_queue.c.id == data["key"],
                        s.ai_queue.c.status.in_(("queued", "running")),
                    )
                    .values(status="cancelled")
                )
            result = None
        elif operation == "confirm_shrinkflation":
            data = vol.Schema(
                {
                    vol.Required("key"): KEY,
                    vol.Required("confirmed"): bool,
                    vol.Optional("filters", default={}): FILTERS,
                }
            )(msg["data"])
            data["filters"].setdefault(
                "start", (dt_util.now().date() - timedelta(days=366)).isoformat()
            )
            if data["confirmed"] and not any(
                row["id"] == data["key"]
                for row in await Purchases(home.db).shrinkflation(data["filters"])
            ):
                raise ValueError("Package comparison is no longer available")
            async with home.db.transaction() as conn:
                if data["confirmed"]:
                    from .database.store import stamp

                    await put(conn, s.package_successors, data["key"], stamp=stamp())
                else:
                    await conn.execute(
                        s.package_successors.delete().where(
                            s.package_successors.c.id == data["key"]
                        )
                    )
            result = None
        elif operation == "similarity":
            data = vol.Schema({vol.Required("item"): KEY})(msg["data"])
            result = await catalog.similarity(**data)
        elif operation == "split":
            data = vol.Schema(
                {
                    vol.Required("source"): KEY,
                    vol.Required("items"): vol.All([KEY], vol.Length(min=1, max=100)),
                    vol.Optional("destination"): KEY,
                    vol.Optional("name"): TEXT,
                    vol.Optional("future", default=False): bool,
                }
            )(msg["data"])
            result = await catalog.split(**data)
        elif operation == "undo_split":
            data = vol.Schema({vol.Required("operation"): KEY})(msg["data"])
            result = await catalog.undo_split(**data)
        elif operation == "todo_destination":
            data = vol.Schema(
                {
                    vol.Required("scope"): vol.In(("default", "product", "category")),
                    vol.Optional("target"): KEY,
                    vol.Required("entity"): vol.Any(
                        "", "owned", vol.Match(r"^todo\.[a-z0-9_]+$")
                    ),
                }
            )(msg["data"])
            entity, scope = data["entity"], data["scope"]
            if entity not in ("", "owned") and not any(
                choice["id"] == entity and choice["supported"]
                for choice in destinations(hass, home)
            ):
                raise ValueError("To-do destination unavailable or unsupported")
            settings = dict(home.entry.options.get("todo_destinations", {}))
            if scope == "default":
                settings["default"] = entity or "owned"
            else:
                choices = dict(settings.get(scope, {}))
                if entity:
                    choices[data["target"]] = entity
                else:
                    choices.pop(data["target"], None)
                settings[scope] = choices
            hass.config_entries.async_update_entry(
                home.entry,
                options={**home.entry.options, "todo_destinations": settings},
            )
            result = None
        elif operation in ("current_price", "product_search"):
            fields = (
                {
                    vol.Required("store"): vol.Match(r"^[A-Za-z0-9_-]{1,24}$"),
                    vol.Required("ean"): vol.Match(r"^[0-9]{8,14}$"),
                }
                if operation == "current_price"
                else {vol.Required("query"): TEXT}
            )
            data = vol.Schema({vol.Required("account"): KEY, **fields})(msg["data"])
            account = hass.data[DOMAIN]["accounts"].get(data.pop("account"))
            capability = (
                "product_price" if operation == "current_price" else "product_search"
            )
            if (
                not account
                or not account.enabled
                or capability not in account.sync.client.caps.products
            ):
                raise HomeAssistantError("Current price unavailable for this account")
            from .retailers.price import current_price, search

            result = await (current_price if operation == "current_price" else search)(
                account.sync, **data
            )
        elif operation == "catalog":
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
                    vol.Optional("entities"): vol.All(
                        [vol.Match(r"^notify\.[a-z0-9_]+$")], vol.Length(max=20)
                    ),
                    vol.Optional("scripts"): vol.All(
                        [vol.Match(r"^script\.[a-z0-9_]+$")], vol.Length(max=20)
                    ),
                    vol.Optional("grouped", default=False): bool,
                    vol.Optional("thresholds", default={}): {
                        vol.Optional("price"): vol.All(int, vol.Range(min=1, max=1000)),
                        vol.Optional("spending"): vol.All(
                            int, vol.Range(min=1, max=1000)
                        ),
                        vol.Optional("repeat_days"): vol.All(
                            int, vol.Range(min=1, max=90)
                        ),
                        vol.Optional("coupon_days"): vol.All(
                            int, vol.Range(min=1, max=30)
                        ),
                    },
                    vol.Required("kinds"): vol.All(
                        [vol.In(tuple(LABELS))], vol.Length(max=len(LABELS))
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
        elif operation in ("repair", "history", "pause_history", "inbox"):
            from .core.maintenance import maintain, repair

            data = vol.Schema({vol.Required("account"): KEY})(msg["data"])
            account = hass.data[DOMAIN]["accounts"].get(data["account"])
            if not account or not account.enabled:
                raise ValueError("Account unavailable")
            sync = account.sync
            result = None
            if operation == "pause_history":
                sync.cancel_history = True
            elif operation == "inbox" and sync.name == "biedronka":
                sync.check_available()
                async with sync.lock:
                    from .core.models import clean
                    from .retailers.biedronka.models import localized_text

                    payload = await sync.client.api.notifications()
                    messages = (
                        payload.get("notifications", [])
                        if isinstance(payload, dict)
                        else payload
                    )
                    result = clean(
                        [
                            {
                                k: localized_text(m.get(k))
                                for k in ("title", "message", "created_at")
                            }
                            for m in messages[:50]
                            if isinstance(m, dict)
                        ]
                    )
            elif operation == "repair" and sync.name == "lidl_plus":
                account.entry.async_create_background_task(
                    hass,
                    maintain(sync, "repair", lambda: repair(sync)),
                    "BasketIQ repair",
                )
            elif operation == "history":
                account.entry.async_create_background_task(
                    hass, account.refresh(True), "BasketIQ history"
                )
            else:
                raise ValueError("Unsupported operation")
        elif operation in [
            "open_gift",
            "reveal_scratch",
            "gift_status",
            "scratch_status",
            "action_search",
            "coupon_products",
        ]:
            from .core.actions import manual

            data = vol.Schema(
                {
                    vol.Required("account"): KEY,
                    vol.Optional("external"): vol.All(str, vol.Length(min=1, max=191)),
                }
            )(msg["data"])
            account = hass.data[DOMAIN]["accounts"].get(data["account"])
            try:
                result = await manual(account, operation, data.get("external"))
            except Exception:
                raise HomeAssistantError("Retailer operation unavailable") from None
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
                    vol.Optional("destination"): vol.Any(
                        "owned", vol.Match(r"^todo\.[a-z0-9_]+$")
                    ),
                    vol.Optional("quantity"): vol.Match(r"^\d{1,8}([./]\d{1,8})?$"),
                    vol.Optional("snooze"): vol.All(
                        str, date.fromisoformat, date.isoformat
                    ),
                }
            )(msg["data"])
            today = dt_util.now().date().isoformat()
            destination = data.pop("destination", None)
            async with home.automation_lock:
                if data["status"] == "added":
                    owned = []
                    for key in dict.fromkeys(data["keys"]):
                        if not await add_external(
                            hass,
                            home,
                            key,
                            today,
                            destination=destination,
                            name=data.get("name"),
                            quantity=data.get("quantity"),
                        ):
                            owned.append(key)
                    data["keys"] = owned
                result = await Shopping(home.db).feedback(today=today, **data)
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
        KeyError,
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
                "/basketiq_static", str(Path(__file__).parent / "frontend"), False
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
