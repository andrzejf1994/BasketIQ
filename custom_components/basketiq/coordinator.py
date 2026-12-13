import asyncio
import logging
from datetime import datetime, timedelta
from decimal import Decimal

import sqlalchemy as sa
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .database import schema as s
from .database.catalog import line_source
from .database.finance import Finance
from .repairs import database_issue
from .retailers.adapters import AUTH_ERRORS


class Coordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass, entry, db, sync=None):
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=entry.data.get("minutes", 5)),
        )
        self.db = db
        self.sync = sync
        self.entry = entry
        self.key = entry.unique_id if sync else None
        self.events = {}
        self.refresh_lock = asyncio.Lock()
        self.data = {}
        self.backfill = False

    @property
    def enabled(self):
        return self.entry.options.get("enabled", True)

    @property
    def automatic(self):
        default = self.hass.data[DOMAIN]["home"].entry.data.get(
            "auto_" + self.entry.data["retailer"], False
        )
        return self.entry.options.get("auto", default)

    @property
    def currency(self):
        if self.sync:
            retailer = self.entry.data["retailer"]
            if retailer == "lidl_plus":
                return self.sync.client.country.currency
            if retailer != "kaufland":
                return "PLN"
        return self.hass.config.currency

    def emit(self, event, external):
        data = {"account": self.key, "external": external}
        self.hass.bus.async_fire(DOMAIN + "_" + event, data)
        if event in self.events:
            self.events[event](data)

    async def read(self):
        try:
            data = await self.summary()
        except Exception:
            database_issue(self.hass, True)
            raise UpdateFailed("Database unavailable") from None
        database_issue(self.hass, False)
        return data

    async def summary(self):
        receipts = await self.db.list_rows(s.receipts, self.key)
        states = await self.db.list_rows(s.state, self.key)
        coupons = await self.db.list_rows(s.coupons, self.key)
        loyalty = await self.db.list_rows(s.loyalty, self.key)
        connected = self.hass.data[DOMAIN]["accounts"]
        if not self.sync:
            states = [row for row in states if row["account"] in connected]
            coupons = [row for row in coupons if row["account"] in connected]
        data = await self.hass.async_add_executor_job(
            self.calculate, receipts, states, coupons, loyalty
        )
        if not self.sync:
            today = dt_util.now().date()
            async with self.db.transaction() as conn:
                unmapped = await conn.scalar(
                    sa.select(sa.func.count()).select_from(
                        sa.select(s.items.c.product, s.items.c.name)
                        .select_from(line_source())
                        .where(s.canonical.c.id.is_(None))
                        .distinct()
                        .subquery()
                    )
                )
                pending = await conn.scalar(
                    sa.select(sa.func.count())
                    .select_from(s.suggestions)
                    .where(s.suggestions.c.status == "pending")
                )
                paid, count = (
                    await conn.execute(
                        sa.select(
                            sa.func.sum(s.receipts.c.total),
                            sa.func.count(s.receipts.c.total),
                        ).where(s.receipts.c.currency == self.currency)
                    )
                ).one()
            month = today.strftime("%Y-%m")
            budgets = await Finance(self.db).budgets(month, today)
            budget = next(
                (
                    row
                    for row in budgets
                    if row["scope"] == "household" and row["currency"] == self.currency
                ),
                None,
            )
            data.update(
                average_basket=Decimal(paid) / (100 * count) if count else None,
                unmapped_products=unmapped,
                pending_suggestions=pending,
                budget_remaining=Decimal(budget["remaining"]) / 100 if budget else None,
                budget_utilization=Decimal(budget["utilized_percent"]["numerator"])
                / budget["utilized_percent"]["denominator"]
                if budget
                else None,
                forecast_spending=Decimal(budget["forecast"]["numerator"])
                / (100 * budget["forecast"]["denominator"])
                if budget and budget["forecast"]
                else None,
                analytics_available=True,
            )
        return data

    def calculate(self, receipts, states, coupons, loyalty):
        now = dt_util.now()
        today = now.date()
        starts = {
            "today": today,
            "week": today - timedelta(days=today.weekday()),
            "month": today.replace(day=1),
            "year": today.replace(month=1, day=1),
            "spending": None,
        }
        dates = []
        currency = self.currency
        amounts = {key: [] for key in starts}
        savings = []
        for row in receipts:
            date = None
            if row["purchased"]:
                try:
                    date = datetime.fromisoformat(row["purchased"])
                    if not date.tzinfo:
                        date = date.replace(
                            tzinfo=self.sync.client.zone
                            if self.sync
                            else dt_util.DEFAULT_TIME_ZONE
                        )
                    date = date.astimezone(now.tzinfo)
                    dates.append(date)
                except ValueError:
                    pass
            if row["currency"] != currency:
                continue
            if row["savings"] is not None:
                savings.append(row["savings"])
            for key, start in starts.items():
                if not start or date and start <= date.date() <= today:
                    amounts[key].append(row["total"])
        last = max((x["success"] for x in states if x["success"]), default=None)
        problem = any(x["problem"] for x in states)

        return {
            **{
                k: Decimal(sum(v)) / 100
                if None not in v
                and (
                    v
                    or last
                    and (
                        not receipts or any(r["currency"] == currency for r in receipts)
                    )
                )
                else None
                for k, v in amounts.items()
            },
            "receipts": len(receipts),
            "last_purchase": max(dates, default=None),
            "last_sync": datetime.fromisoformat(last) if last else None,
            "savings": Decimal(sum(savings)) / 100 if savings else None,
            "problems": problem,
            "connected": bool(last) and not problem,
            "status": "paused"
            if not self.enabled
            else "error"
            if problem
            else "ready"
            if last
            else "pending",
            "balance": loyalty[0]["balance"] if loyalty else None,
            **{
                status: sum(r["status"] == status for r in coupons) if last else None
                for status in ("active", "available")
            },
        }

    async def _async_update_data(self):
        if self.sync and self.enabled:
            try:
                await self.sync.sync(historical=self.backfill, automatic=self.automatic)
            except AUTH_ERRORS:
                raise ConfigEntryAuthFailed("Login required") from None
            except Exception:
                raise UpdateFailed("Account update failed") from None
            finally:
                self.backfill = False
                home = self.hass.data[DOMAIN].get("home")
                if home:
                    home.async_set_updated_data(await home.read())
        return await self.read()

    async def refresh(self, historical=False):
        if not self.sync:
            await asyncio.gather(
                *(
                    a.refresh(historical)
                    for a in list(self.hass.data[DOMAIN]["accounts"].values())
                ),
                return_exceptions=True,
            )
        async with self.refresh_lock:
            self.backfill = historical
            await self.async_refresh()
        if not self.last_update_success:
            raise HomeAssistantError("Synchronization failed")

    async def activate(self, target):
        if not self.enabled:
            raise HomeAssistantError("Paused")
        try:
            await self.sync.sync(activate=target)
        except AUTH_ERRORS:
            self.entry.async_start_reauth(self.hass)
            raise HomeAssistantError("Login required") from None
        except Exception:
            raise HomeAssistantError("Activation failed or not confirmed") from None
        self.async_set_updated_data(await self.read())
        home = self.hass.data[DOMAIN]["home"]
        home.async_set_updated_data(await home.read())
