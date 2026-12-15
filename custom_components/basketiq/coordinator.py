import asyncio
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import sqlalchemy as sa
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .core.sync_errors import SyncBlocked, describe_error
from .database import schema as s
from .database.catalog import line_source
from .database.finance import Finance
from .repairs import database_issue, portal_issue
from .retailers.adapters import LIDL_HISTORY_REVISION

_LOGGER = logging.getLogger(__name__)


def sync_message(message, key, **placeholders):
    return HomeAssistantError(
        message,
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={
            key: str(value) for key, value in placeholders.items()
        },
    )


def blocked_message(error):
    if error.reason in ("backoff", "rate_limited"):
        return sync_message(
            str(error), f"sync_{error.reason}_wait", seconds=error.seconds
        )
    return sync_message(str(error), f"sync_{error.reason}")


class Coordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass, entry, db, sync=None):
        name = "BasketIQ household"
        if sync:
            retailer = entry.data["retailer"]
            peers = [
                item
                for item in hass.config_entries.async_entries(DOMAIN)
                if item.data.get("retailer") == retailer
            ]
            ordinal = next(
                (
                    index
                    for index, item in enumerate(peers, 1)
                    if item.entry_id == entry.entry_id
                ),
                1,
            )
            name = f"BasketIQ {retailer} #{ordinal}"
        super().__init__(
            hass,
            _LOGGER,
            name=name,
            config_entry=entry,
            update_interval=None
            if entry.data.get("retailer") == "dm"
            and not entry.data.get("web_refresh_token")
            else timedelta(minutes=entry.data.get("minutes", 5)),
        )
        self.db = db
        self.sync = sync
        self.entry = entry
        self.key = entry.unique_id if sync else None
        self.events = {}
        self.refresh_lock = asyncio.Lock()
        self._action_retry_cancel = None
        if sync and sync.name == "action":
            entry.async_on_unload(self._cancel_action_retry)
        self.data = {}

    @property
    def enabled(self):
        return self.entry.options.get("enabled", True)

    @property
    def automatic(self):
        # A household default is not an individual account's consent.
        return self.entry.options.get("auto") is True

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
            if self.sync:
                await self.sync.load_report()
            data = await self.summary()
        except Exception as exc:
            detail = describe_error(exc, "database", 0)
            _LOGGER.warning(
                "%s database read failed exception=%s code=%s",
                self.name,
                detail["exception"],
                detail["code"],
            )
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
        if self.sync:
            report = self.sync.report
            features = report.get("features", {})
            data["sync_features"] = features
            if self.enabled and report:
                data["status"] = (
                    "ready" if report["status"] == "success" else report["status"]
                )
                data["problems"] = data["status"] not in ("ready", "pending")
                data["connected"] = data["status"] == "ready" or (
                    data["status"] == "partial"
                    and features.get("receipts", {}).get("status") == "success"
                )
            if self.sync.name == "action" and self.enabled and data["last_sync"]:
                data["connected"] = True
            if (
                self.entry.data.get("login_required")
                or self.sync.name == "dm"
                and self.sync.client.api.reauth_required
            ):
                data.update(
                    connected=False,
                    status="authentication_failure" if self.enabled else "paused",
                    problems=self.enabled,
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
                status: sum(r["status"] == status for r in coupons)
                if last
                or coupons
                or (
                    self.sync
                    and self.sync.report.get("features", {})
                    .get("coupons", {})
                    .get("last_success")
                )
                else None
                for status in ("active", "available")
            },
        }

    async def _sync_account(self, *, historical=False, target=None):
        self.sync.options = {**self.entry.options, "auto_shake": self.automatic}
        result = await self.sync.sync(
            historical=historical,
            automatic=target is None and self.automatic,
            activate=target,
        )
        if self.sync.name == "action" and self.sync.retry_reason == "rate_limited":
            await self._schedule_action_retry()
        if result and any(
            error["category"] == "authentication_failure"
            and (error.get("http_status") or 0) < 500
            and error.get("http_status") != 429
            and error["code"]
            not in ("temporarily_unavailable", "timeout", "connection_failed")
            for error in result["errors"].values()
        ):
            if any(
                error["code"]
                in (
                    "invalid_grant",
                    "invalid_auth",
                    "unauthorized",
                    "token_rejected",
                    "account_mismatch",
                )
                for error in result["errors"].values()
            ):
                self.hass.config_entries.async_update_entry(
                    self.entry, data={**self.entry.data, "login_required": True}
                )
            self.entry.async_start_reauth(self.hass)
        if home := self.hass.data[DOMAIN].get("home"):
            try:
                home.async_set_updated_data(await home.read())
            except UpdateFailed:
                # A household statistics read is separate from the account's result.
                _LOGGER.debug("BasketIQ household statistics could not be refreshed")
        return result

    async def _async_update_data(self):
        if self.sync and self.enabled:
            if self.entry.data.get("login_required") or (
                self.sync.name == "dm" and self.sync.client.api.reauth_required
            ):
                self.entry.async_start_reauth(self.hass)
            if self.sync.name == "lidl_plus" and self.entry.data.get("country") == "PL":
                web = await self.db.job(self.key, "web")
                portal_issue(
                    self.hass,
                    self.entry,
                    bool(self.entry.data.get("portal_session"))
                    and web.get("auth") == "reauth_required",
                )

        if (
            self.sync
            and self.enabled
            and not self.entry.data.get("login_required")
            and not (self.sync.name == "dm" and self.sync.client.api.reauth_required)
        ):
            try:
                if self.sync.name == "lidl_plus":
                    from .core.maintenance import ensure_lidl_repaired

                    await ensure_lidl_repaired(self.sync)
                if self.sync.name in ("action", "zabka"):
                    history = await self.db.job(self.key, "history")
                    if history.get("status") not in ("success", "paused"):
                        await self._sync_account(historical=True)
                    if self.entry.data.get("login_required"):
                        return await self.read()
                current = await self._sync_account()
                if (
                    self.sync.name in ("biedronka", "kaufland", "rossmann", "lidl_plus")
                    and current
                    and current["features"].get("receipts", {}).get("status")
                    == "success"
                    and not self.entry.data.get("login_required")
                ):
                    history = await self.db.job(self.key, "history")
                    if history.get("status") != "paused" and (
                        history.get("status") not in ("success", "limited")
                        or self.sync.name == "lidl_plus"
                        and history.get("revision") != LIDL_HISTORY_REVISION
                    ):
                        await self._sync_account(historical=True)
            except SyncBlocked as exc:
                if self.sync.name == "action" and exc.reason == "rate_limited":
                    await self._schedule_action_retry()
                # The last completed synchronization and cached data remain visible.
                pass
        if self.enabled and self.entry.data.get("portal_session"):
            web = await self.db.job(self.key, "web")
            if web.get("auth") != "reauth_required" and web.get("status") in (
                None,
                "pending",
                "running",
                "partial_history",
                "rate_limited",
            ):
                await self._portal_history()
        return await self.read()

    def _cancel_action_retry(self):
        if self._action_retry_cancel:
            self._action_retry_cancel()
            self._action_retry_cancel = None

    async def _schedule_action_retry(self):
        retry = self.sync.retry
        if not retry or (delay := (retry - datetime.now(UTC)).total_seconds()) <= 0:
            return
        history = await self.db.job(self.key, "history")
        if history.get("status") in ("success", "paused"):
            return
        self._cancel_action_retry()

        async def resume(_now):
            self._action_retry_cancel = None
            if self.enabled and not self.sync.stopped:
                await self.async_request_refresh()

        self._action_retry_cancel = async_call_later(self.hass, delay, resume)

    async def _portal_history(self):
        from .core.maintenance import maintain
        from .retailers.web import Portal, backfill

        portal = Portal(
            async_get_clientsession(self.hass),
            self.entry.data["portal_session"],
            self.sync.name,
        )
        await maintain(
            self.sync,
            "web",
            lambda: backfill(self.sync, portal, verify_lidl=True),
            resume_on_cancel=True,
        )
        state = await self.db.job(self.key, "web")
        if state.get("auth") == "reauth_required":
            portal_issue(self.hass, self.entry, True)
        return state

    @staticmethod
    def _require_success(result):
        if result and result["status"] != "success":
            details = ", ".join(
                f"{error['stage']} ({error['code']})"
                for error in result["errors"].values()
            )
            heading = {
                "partial": "Synchronization partially completed",
                "authentication_failure": "Retailer login required",
                "database_failure": "Synchronization database error",
                "parsing_failure": "Retailer response could not be parsed",
                "rate_limited": "Retailer rate limit",
            }.get(result["status"], "Retailer synchronization failed")
            key = (
                result["status"]
                if result["status"]
                in (
                    "partial",
                    "authentication_failure",
                    "database_failure",
                    "parsing_failure",
                    "rate_limited",
                )
                else "api_failure"
            )
            raise sync_message(f"{heading} — {details}", f"sync_{key}", details=details)

    async def refresh(self, historical=False):
        if not self.sync:
            accounts = tuple(self.hass.data[DOMAIN]["accounts"].values())
            results = await asyncio.gather(
                *(a.refresh(historical) for a in accounts if a.enabled),
                return_exceptions=True,
            )
            failures = sum(isinstance(result, Exception) for result in results)
            if failures:
                raise sync_message(
                    f"{failures} account refreshes were incomplete. Check individual account status.",
                    "sync_household_partial",
                    count=failures,
                )
            return
        if not self.enabled:
            raise sync_message("Account is paused", "sync_paused")
        if self.refresh_lock.locked():
            raise blocked_message(SyncBlocked("busy"))
        async with self.refresh_lock:
            try:
                if self.sync.name == "lidl_plus":
                    from .core.maintenance import ensure_lidl_repaired

                    await ensure_lidl_repaired(self.sync)
                if (
                    historical
                    and self.entry.data.get("portal_session")
                    and self.sync.name != "lidl_plus"
                ):
                    if self.sync.lock.locked():
                        raise SyncBlocked("busy")
                    web = await self._portal_history()
                    result = None
                else:
                    web = None
                    result = await self._sync_account(historical=historical)
                self.async_set_updated_data(await self.read())
            except SyncBlocked as exc:
                raise blocked_message(exc) from None
            except UpdateFailed as exc:
                raise sync_message(
                    str(exc), "sync_database_failure", details="database"
                ) from None
        if web is not None and web.get("status") != "success":
            raise sync_message(
                "Portal import incomplete",
                "sync_api_failure",
                details=web.get("status"),
            )
        self._require_success(result)

    async def activate(self, target):
        if not self.enabled:
            raise sync_message("Account is paused", "sync_paused")
        try:
            result = await self._sync_account(target=target)
            self.async_set_updated_data(await self.read())
        except SyncBlocked as exc:
            raise blocked_message(exc) from None
        except UpdateFailed as exc:
            raise sync_message(
                str(exc), "sync_database_failure", details="database"
            ) from None
        self._require_success(result)
