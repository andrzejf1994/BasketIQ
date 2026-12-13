"""Incremental, persisted Home Assistant notifications and owned To-do automation."""

import logging
from datetime import datetime, timedelta
from fractions import Fraction

import sqlalchemy as sa
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .database import schema as s
from .database.catalog import included, line_source, winning_rule
from .database.finance import Finance
from .database.shopping import Shopping
from .database.store import put, stamp, uid

_LOGGER = logging.getLogger(__name__)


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
        hass.bus.async_fire(f"{DOMAIN}_notification", {"kind": kind, **payload})


async def deliver(hass, home, kind):
    """Send only to the native notification entity chosen by an administrator."""
    settings = home.entry.options.get("notifications", {})
    entity = settings.get("entity")
    if (
        not entity
        or kind not in settings.get("kinds", ())
        or not hass.states.get(entity)
    ):
        return
    now = dt_util.now()
    if settings.get("snooze_until", "") >= now.date().isoformat():
        return
    quiet_start, quiet_end = settings.get("quiet_start"), settings.get("quiet_end")
    local_time = now.strftime("%H:%M")
    if quiet_start and quiet_end and quiet_start != quiet_end:
        quiet = (
            quiet_start <= local_time < quiet_end
            if quiet_start < quiet_end
            else local_time >= quiet_start or local_time < quiet_end
        )
        if quiet:
            return
    cooldown = settings.get("cooldown", 0)
    if cooldown:
        async with home.db.transaction() as conn:
            key = uid("delivery", entity, kind)
            previous = await conn.scalar(
                sa.select(s.notification_log.c.stamp).where(
                    s.notification_log.c.id == key
                )
            )
            if previous and now - datetime.fromisoformat(previous) < timedelta(
                minutes=cooldown
            ):
                return
            await put(
                conn, s.notification_log, key, kind=f"delivery_{kind}", stamp=stamp()
            )
    labels = {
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
    }
    await hass.services.async_call(
        "notify",
        "send_message",
        {
            "message": "BasketIQ · "
            + labels[kind][hass.config.language.startswith("pl")]
        },
        target={"entity_id": entity},
    )


async def automate_shopping(home, today):
    db = home.db
    policies = await db.list_rows(s.automation)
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
            await shopping.feedback(qualifying, "added", today.isoformat())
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
            changed |= await Shopping(db).complete_purchased(group, today)
        if changed:
            await home.shopping_list.async_refresh_list()

    async def on_notice(event):
        try:
            await deliver(hass, home, event.data["kind"])
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ notification action failed (%s)", type(exc).__name__
            )

    async def on_coupon(event):
        try:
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
                if permitted:
                    await once(
                        hass,
                        db,
                        "new_receipt",
                        key,
                        {"account": account, "external": external},
                    )
                    today = dt_util.now().date()
                    receipt = await db.detail(account, external)
                    if (receipt.get("purchased") or "")[:7] == today.strftime("%Y-%m"):
                        for budget in await Finance(db).budgets(
                            today.strftime("%Y-%m"), today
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
            if problem in ("auth", "sync"):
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
            if coordinator is None:
                continue
            try:
                expiry = datetime.fromisoformat(end)
            except ValueError:
                continue
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=coordinator.sync.client.zone)
            if timedelta() < expiry - now <= timedelta(days=1):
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
        except Exception as exc:
            _LOGGER.warning(
                "BasketIQ shopping automation failed (%s)", type(exc).__name__
            )

    entry.async_on_unload(
        async_track_time_change(hass, daily_check, hour=8, minute=0, second=0)
    )
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_notification", on_notice))
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_new_receipt", on_purchase))
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_new_coupon", on_coupon))
    entry.async_on_unload(hass.bus.async_listen(f"{DOMAIN}_sync_problem", on_problem))
