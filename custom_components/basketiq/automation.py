"""Incremental, persisted Home Assistant notifications and owned To-do automation."""

import logging
from datetime import datetime, timedelta
from fractions import Fraction
from functools import partial

import sqlalchemy as sa
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .ai import process_queue
from .const import DOMAIN
from .database import schema as s
from .database.catalog import included, line_source, winning_rule
from .database.finance import Finance
from .database.shopping import Shopping
from .database.store import put, stamp, uid
from .external_todo import add as add_external
from .external_todo import complete as complete_external
from .purchase_alerts import purchase_alerts

_LOGGER = logging.getLogger(__name__)

LABELS = {
    "budget_threshold": ("Budget threshold reached", "Osiągnięto próg budżetu"),
    "budget_exceeded": ("Budget exceeded", "Przekroczono budżet"),
    "predicted_overspending": (
        "Budget overrun expected",
        "Prognozowane przekroczenie budżetu",
    ),
    "unmapped_product": (
        "New purchase needs product mapping",
        "Nowy zakup wymaga mapowania",
    ),
    "expiring_coupon": ("Coupon expires soon", "Kupon wkrótce wygasa"),
    "restricted_purchase": (
        "Restricted product purchased",
        "Kupiono produkt objęty ograniczeniem",
    ),
    "auth_failure": ("Retailer sign-in required", "Wymagane logowanie do sieci"),
    "sync_failure": (
        "Retailer synchronization failed",
        "Synchronizacja z siecią nie powiodła się",
    ),
    "new_receipt": ("New receipt", "Nowy paragon"),
    "new_coupon": ("New coupon", "Nowy kupon"),
    "price_increase": ("Significant price increase", "Znaczący wzrost ceny"),
    "price_decrease": ("Significant price decrease", "Znaczący spadek ceny"),
    "unusual_spending": ("Unusual spending", "Nietypowy wydatek"),
    "premature_repeat": ("Early repeat purchase", "Przedwczesny ponowny zakup"),
    "replenishment": ("Replenishment predicted", "Prognozowana potrzeba uzupełnienia"),
}


async def account_notices(db, account):
    async with db.transaction() as conn:
        retailer = await conn.scalar(
            sa.select(s.accounts.c.retailer).where(s.accounts.c.id == account)
        )
        account_rule = sa.and_(
            s.rules.c.scope == "account", s.rules.c.target == account
        )
        retailer_rule = sa.and_(
            s.rules.c.scope == "retailer", s.rules.c.target == retailer
        )
        household_rule = s.rules.c.scope == "household"
        allowed = await conn.scalar(
            sa.select(s.rules.c.included)
            .where(
                s.rules.c.purpose == "notifications",
                sa.or_(account_rule, retailer_rule, household_rule),
            )
            .order_by(sa.case((account_rule, 0), (retailer_rule, 1), else_=2))
            .limit(1)
        )
    return allowed is not False


async def once(hass, db, kind, key, payload):
    """Claim the notification before emitting it to prevent replay on restart."""
    async with db.transaction() as conn:
        record = uid(kind, key)
        fresh = not await conn.scalar(
            sa.select(s.notification_log.c.id).where(s.notification_log.c.id == record)
        )
        if fresh:
            await put(conn, s.notification_log, record, kind=kind, stamp=stamp())
    if fresh:
        hass.bus.async_fire(
            f"{DOMAIN}_notification", {"kind": kind, **payload, "claim": record}
        )


def muted(now, settings):
    if settings.get("snooze_until", "") >= now.date().isoformat():
        return True
    start, end = settings.get("quiet_start"), settings.get("quiet_end")
    if not start or not end or start == end:
        return False
    current = now.strftime("%H:%M")
    return start <= current < end if start < end else current >= start or current < end


async def deliver(hass, home, kind, claim):
    """Send immediately or claim a durable entry for the hourly digest."""
    settings = home.entry.options.get("notifications", {})
    if kind not in settings.get("kinds", ()) or kind not in LABELS:
        return
    if settings.get("grouped"):
        async with home.db.transaction() as conn:
            await put(
                conn,
                s.notification_log,
                uid("digest", claim),
                kind=f"queued_{kind}",
                stamp=stamp(),
            )
    elif not muted(dt_util.now(), settings):
        await send(hass, home, settings, {kind: 1})


async def send(hass, home, settings, counts):
    now = dt_util.now()
    language = hass.config.language.startswith("pl")
    entities = settings.get("entities") or [settings.get("entity")]
    for entity in dict.fromkeys([*entities, *settings.get("scripts", [])]):
        if not entity or not hass.states.get(entity):
            continue
        lines = []
        async with home.db.transaction() as conn:
            for kind, count in counts.items():
                key = uid("delivery", entity, kind)
                previous = await conn.scalar(
                    sa.select(s.notification_log.c.stamp).where(
                        s.notification_log.c.id == key
                    )
                )
                if previous and now - datetime.fromisoformat(previous) < timedelta(
                    minutes=settings.get("cooldown", 0)
                ):
                    continue
                await put(
                    conn,
                    s.notification_log,
                    key,
                    kind=f"delivery_{kind}",
                    stamp=stamp(),
                )
                lines.append(
                    LABELS[kind][language] + (f" ({count})" if count > 1 else "")
                )
        if lines:
            message = "BasketIQ · " + "\n".join(lines)
            domain = entity.split(".")[0]
            service = "send_message" if domain == "notify" else "turn_on"
            data = (
                {"message": message}
                if domain == "notify"
                else {"variables": {"message": message}}
            )
            await hass.services.async_call(
                domain, service, data, target={"entity_id": entity}
            )


async def digest(hass, home, now):
    from collections import Counter

    from .database.store import rows

    settings = home.entry.options.get("notifications", {})
    if muted(now, settings):
        return
    async with home.db.transaction() as conn:
        queued = await rows(
            conn,
            s.notification_log.select()
            .where(s.notification_log.c.kind.in_([f"queued_{kind}" for kind in LABELS]))
            .order_by(s.notification_log.c.stamp, s.notification_log.c.id)
            .limit(500),
        )
        for row in queued:
            await conn.execute(
                s.notification_log.delete().where(s.notification_log.c.id == row["id"])
            )
    counts = Counter(row["kind"].removeprefix("queued_") for row in queued)
    await send(
        hass,
        home,
        settings,
        {
            kind: count
            for kind, count in counts.items()
            if kind in settings.get("kinds", ())
        },
    )


async def automate_shopping(home, today):
    db = home.db
    policies = await db.list_rows(s.automation)
    for link in await db.list_rows(s.external_todo):
        if link["status"] != "attempted":
            continue
        try:
            await add_external(home.hass, home, link["suggestion"], today.isoformat())
        except ValueError, KeyError, HomeAssistantError:
            _LOGGER.debug("BasketIQ external list write still awaiting confirmation")
    if not any(row["add_enabled"] for row in policies):
        return
    shopping = Shopping(db)
    await shopping.generate(today)
    for policy in policies:
        if not policy["add_enabled"]:
            continue
        async with db.transaction() as conn:
            group = policy["equivalent"]
            allowed = await conn.scalar(
                sa.select(sa.func.count())
                .select_from(line_source())
                .where(s.canonical.c.equivalent == group, sa.not_(included("todo")))
            )
            if allowed:
                continue
            keys = (
                await conn.execute(
                    sa.select(s.suggestions.c.id, s.suggestions.c.confidence).where(
                        s.suggestions.c.equivalent == group,
                        s.suggestions.c.status == "pending",
                        s.suggestions.c.predicted
                        <= (today + timedelta(days=policy["lead_days"])).isoformat(),
                    )
                )
            ).all()
        qualifying = [
            key
            for key, confidence in keys
            if Fraction(confidence) * 100 >= policy["minimum_confidence"]
        ]
        if qualifying:
            for key in qualifying:
                try:
                    if not await add_external(
                        home.hass, home, key, today.isoformat(), automatic=True
                    ):
                        await shopping.feedback([key], "added", today.isoformat())
                except ValueError, KeyError, HomeAssistantError:
                    _LOGGER.debug("BasketIQ automatic list addition was unavailable")
    await home.shopping_list.async_refresh_list()


def register(hass, home, entry):
    async def complete_shopping(today):
        db = home.db
        async with db.transaction() as conn:
            groups = (
                await conn.scalars(
                    sa.select(s.rules.c.target).where(
                        s.rules.c.scope == "equivalent",
                        s.rules.c.purpose == "todo_complete",
                        s.rules.c.included.is_(True),
                    )
                )
            ).all()
        changed = False
        for group in groups:
            try:
                changed |= await Shopping(db).complete_purchased(
                    group, today, partial(complete_external, hass)
                )
            except ValueError, KeyError, TimeoutError, HomeAssistantError:
                _LOGGER.debug(
                    "BasketIQ list completion is awaiting provider availability"
                )
        if changed:
            await home.shopping_list.async_refresh_list()

    async def on_notice(event):
        try:
            if claim := event.data.get("claim"):
                await deliver(hass, home, event.data["kind"], claim)
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ notification action failed (%s)", type(exc).__name__
            )

    async def on_coupon(event):
        try:
            if not await account_notices(home.db, event.data["account"]):
                return
            await once(
                hass,
                home.db,
                "new_coupon",
                uid(event.data["account"], event.data["external"]),
                dict(event.data),
            )
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ coupon notification failed (%s)", type(exc).__name__
            )

    async def on_purchase(event):
        try:
            async with home.automation_lock:
                db = home.db
                account, external = event.data["account"], event.data["external"]
                key = uid(account, external)
                async with db.transaction() as conn:
                    permitted = await conn.scalar(
                        sa.select(sa.func.count())
                        .select_from(line_source())
                        .where(s.receipts.c.id == key, included("notifications"))
                    )
                receipt = await db.detail(account, external)
                if permitted or (
                    receipt
                    and not receipt["items"]
                    and await account_notices(db, account)
                ):
                    await once(
                        hass,
                        db,
                        "new_receipt",
                        key,
                        {"account": account, "external": external},
                    )
                    today = dt_util.now().date()
                    settings = home.entry.options.get("notifications", {})
                    try:
                        async for kind, claim, payload in purchase_alerts(
                            db, receipt, settings
                        ):
                            await once(hass, db, kind, claim, payload)
                    except ValueError, OverflowError:
                        _LOGGER.debug(
                            "BasketIQ price or spending evidence was unavailable"
                        )
                    if (receipt.get("purchased") or "")[:7] == today.strftime("%Y-%m"):
                        for budget in await Finance(db).budgets(
                            today.strftime("%Y-%m"), today, purpose="notifications"
                        ):
                            used = Fraction(**budget["utilized_percent"])
                            kinds = []
                            if used >= budget["threshold"]:
                                kinds.append("budget_threshold")
                            if used > 100:
                                kinds.append("budget_exceeded")
                            if budget["expected_overspending"]:
                                kinds.append("predicted_overspending")
                            for kind in kinds:
                                await once(
                                    hass,
                                    db,
                                    kind,
                                    uid(today.strftime("%Y-%m"), budget["id"]),
                                    {
                                        "budget": budget["id"],
                                        "name": budget["name"],
                                        "currency": budget["currency"],
                                        "actual": budget["actual"],
                                        "remaining": budget["remaining"],
                                    },
                                )
                    async with db.transaction() as conn:
                        restricted = await conn.scalar(
                            sa.select(sa.func.count())
                            .select_from(line_source())
                            .where(
                                s.receipts.c.id == key,
                                s.items.c.refund.is_not(True),
                                included("notifications"),
                                winning_rule("restricted").is_(True),
                            )
                        )
                    if restricted:
                        await once(
                            hass,
                            db,
                            "restricted_purchase",
                            key,
                            {
                                "account": account,
                                "external": external,
                                "count": restricted,
                                "timing": "post_purchase",
                            },
                        )
                    if receipt.get("purchased"):
                        async with db.transaction() as conn:
                            unmapped = await conn.scalar(
                                sa.select(sa.func.count())
                                .select_from(line_source())
                                .where(
                                    s.receipts.c.id == key,
                                    s.canonical.c.id.is_(None),
                                    included("notifications"),
                                )
                            )
                        if unmapped:
                            await once(
                                hass,
                                db,
                                "unmapped_product",
                                key,
                                {
                                    "account": account,
                                    "external": external,
                                    "count": unmapped,
                                },
                            )
                today = dt_util.now().date()
                await complete_shopping(today)
                await automate_shopping(home, today)
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ purchase automation failed (%s)", type(exc).__name__
            )

    async def on_problem(event):
        try:
            account = event.data["account"]
            problem = event.data["external"]
            if problem in ("auth", "sync") and await account_notices(home.db, account):
                await once(
                    hass,
                    home.db,
                    f"{problem}_failure",
                    uid(account, dt_util.now().date().isoformat()),
                    {"account": account},
                )
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ sync notification failed (%s)", type(exc).__name__
            )

    async def expiring_coupons(now):
        db = home.db
        connected = hass.data[DOMAIN]["accounts"]
        async with db.transaction() as conn:
            offers = (
                await conn.execute(
                    sa.select(
                        s.coupons.c.id,
                        s.coupons.c.account,
                        s.coupons.c.external,
                        s.coupons.c.end,
                    ).where(
                        s.coupons.c.account.in_(list(connected)),
                        s.coupons.c.status.in_(("available", "active")),
                        s.coupons.c.end.is_not(None),
                    )
                )
            ).all()
        for key, account, external, end in offers:
            coordinator = connected.get(account)
            if coordinator is None or not await account_notices(db, account):
                continue
            try:
                expiry = datetime.fromisoformat(end)
            except ValueError:
                continue
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=coordinator.sync.client.zone)
            if (
                timedelta()
                < expiry - now
                <= timedelta(
                    days=home.entry.options.get("notifications", {})
                    .get("thresholds", {})
                    .get("coupon_days", 1)
                )
            ):
                await once(
                    hass,
                    db,
                    "expiring_coupon",
                    uid(key, end),
                    {"account": account, "external": external, "valid_until": end},
                )

    async def daily_check(now):
        try:
            async with home.automation_lock:
                await automate_shopping(home, now.date())
                await expiring_coupons(now)
                await complete_shopping(now.date())
                await Shopping(home.db).generate(now.date())
                today = now.date().isoformat()
                async with home.db.transaction() as conn:
                    permitted_groups = set(
                        (
                            await conn.scalars(
                                sa.select(s.canonical.c.equivalent)
                                .select_from(line_source())
                                .where(
                                    s.canonical.c.equivalent.is_not(None),
                                    included("notifications"),
                                )
                                .distinct()
                            )
                        ).all()
                    )
                for suggestion in await home.db.list_rows(s.suggestions):
                    if (
                        suggestion["status"] in ("pending", "accepted", "added")
                        and suggestion["equivalent"] in permitted_groups
                        and suggestion["predicted"] <= today
                    ):
                        await once(
                            hass,
                            home.db,
                            "replenishment",
                            suggestion["id"],
                            {
                                "group": suggestion["equivalent"],
                                "predicted": suggestion["predicted"],
                            },
                        )
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ shopping automation failed (%s)", type(exc).__name__
            )

    async def run_queue(_now):
        try:
            await process_queue(hass, home)
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ classification processing failed (%s)", type(exc).__name__
            )

    async def run_digest(now):
        try:
            await digest(hass, home, now)
        except Exception as exc:
            _LOGGER.warning("BasketIQ digest delivery failed (%s)", type(exc).__name__)

    entry.async_on_unload(async_track_time_change(hass, run_digest, minute=0, second=0))
    entry.async_on_unload(async_track_time_change(hass, run_queue, second=15))
    entry.async_on_unload(
        async_track_time_change(hass, daily_check, hour=8, minute=0, second=0)
    )
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_notification", on_notice))
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_new_receipt", on_purchase))
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_new_coupon", on_coupon))
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_sync_problem", on_problem))
