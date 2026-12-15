import asyncio
import json
import logging
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from time import perf_counter
from uuid import uuid4

import sqlalchemy as sa

from ..database import schema as s
from ..database.offers import Offers
from ..database.store import Store, dump, put, stamp, uid
from ..retailers.adapters import LIDL_HISTORY_REVISION, Adapter
from ..retailers.graphql import InvalidCursor
from ..retailers.transport import RateLimited
from .models import clean
from .sync_errors import StageFailure, SyncBlocked, describe_error

_LOGGER = logging.getLogger(__name__)


class Sync:
    def __init__(self, db: Store, key: str, name: str, client: Adapter, emit):
        self.db = db
        self.key = key
        self.name = name
        self.client = client
        self.emit = emit
        self.lock = asyncio.Lock()
        self.stopped = False
        self.failures = 0
        self.retry: datetime | None = None
        self.retry_reason = "backoff"
        self.report: dict = {}
        self.task: asyncio.Task | None = None
        self.cancel_history = False
        self.options: dict = {}

    async def stop(self):
        self.stopped = True
        if self.task and self.task != asyncio.current_task():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        async with self.lock:
            pass

    def check_available(self):
        if self.stopped:
            raise SyncBlocked("unloaded")
        if self.lock.locked():
            raise SyncBlocked("busy")
        if (
            self.retry
            and (seconds := (self.retry - datetime.now(UTC)).total_seconds()) > 0
        ):
            raise SyncBlocked(self.retry_reason, seconds)

    @asynccontextmanager
    async def step(self, stage):
        start = perf_counter()
        try:
            yield
        except StageFailure:
            raise
        except Exception as exc:
            detail = describe_error(exc, stage, round((perf_counter() - start) * 1000))
            _LOGGER.warning(
                "BasketIQ %s sync failed stage=%s category=%s exception=%s code=%s http_status=%s duration_ms=%s",
                self.name,
                stage,
                detail["category"],
                detail["exception"],
                detail["code"],
                detail["http_status"],
                detail["duration_ms"],
            )
            raise StageFailure(
                detail, exc.wait if isinstance(exc, RateLimited) else 0
            ) from None
        else:
            _LOGGER.debug(
                "BasketIQ %s sync stage=%s outcome=ok duration_ms=%d",
                self.name,
                stage,
                (perf_counter() - start) * 1000,
            )

    async def load_report(self):
        if self.report:
            return
        saved = await self.db.list_rows(s.sync_reports, self.key)
        if saved:
            self.report = json.loads(saved[0]["payload"])
            if self.report.get("retry_deadline"):
                self.retry = datetime.fromisoformat(self.report["retry_deadline"])
                self.retry_reason = self.report.get("retry_reason") or "backoff"
        if self.name == "action":
            history = await self.db.job(self.key, "history")
            if deadline := history.get("retry_deadline"):
                retry = datetime.fromisoformat(deadline)
                if self.retry is None or self.retry < retry:
                    self.retry, self.retry_reason = retry, "rate_limited"

    async def sync(self, *, historical=False, automatic=False, activate=None):
        self.check_available()
        async with self.lock:
            self.task = asyncio.current_task()
            run = uuid4().hex
            errors = {}
            successes = set()
            server_wait = 0
            started = perf_counter()
            last: dict = {}
            features = dict(self.report.get("features", {}))
            try:
                async with self.step("database"):
                    await self.load_report()
                # Persisted Retry-After also applies on the first attempt after restart.
                if (
                    self.retry
                    and (seconds := (self.retry - datetime.now(UTC)).total_seconds())
                    > 0
                ):
                    raise SyncBlocked(self.retry_reason, seconds)
                features = dict(self.report.get("features", {}))

                async def run_feature(feature, work):
                    nonlocal server_wait
                    try:
                        async with self.step(feature):
                            result = await work()
                    except StageFailure as failure:
                        errors[feature] = failure.error
                        server_wait = max(server_wait, failure.wait)
                        features[feature] = {
                            **features.get(feature, {}),
                            "status": failure.error["category"],
                            "last_error": failure.error,
                        }
                        return None
                    successes.add(feature)
                    features[feature] = {"status": "success", "last_success": stamp()}
                    return result

                async with self.step("database"):
                    state = await self.db.list_rows(s.state, self.key)
                    last = state[0] if state else {}
                    async with self.db.transaction() as conn:
                        await put(
                            conn,
                            s.runs,
                            run,
                            account=self.key,
                            stamp=stamp(),
                            status="running",
                        )

                previous_status = self.report.get("status", "pending")
                initial = not last.get("success")
                silent = initial or historical
                profile = await run_feature("profile", self.profile)
                if profile is not None:
                    if activate is None:
                        action_codes: set[str] = set()
                        self.client.historical = historical
                        self.cancel_history = False
                        job = await self.db.job(
                            self.key, "history" if historical else "current"
                        )
                        cursor = job.get("cursor") or 0 if historical else 0
                        await run_feature(
                            "history" if historical else "receipts",
                            lambda: self.receipts(
                                cursor,
                                silent,
                                historical,
                                last.get("success"),
                                action_codes,
                            ),
                        )
                        if not historical and "receipts" in successes:
                            async with (
                                self.step("database"),
                                self.db.transaction() as conn,
                            ):
                                await put(
                                    conn,
                                    s.state,
                                    self.key,
                                    account=self.key,
                                    success=features["receipts"]["last_success"],
                                    cursor=0,
                                )
                        if self.name == "action":
                            pending = await self.db.job(self.key, "action_catalog")
                            action_codes.update(pending.get("codes", []))
                            if action_codes:
                                await self.db.job(
                                    self.key,
                                    "action_catalog",
                                    codes=sorted(action_codes),
                                )
                                if self._can_continue(errors):
                                    await run_feature(
                                        "catalog", lambda: self.catalog(action_codes)
                                    )
                                    if "catalog" in successes:
                                        await self.db.job(
                                            self.key, "action_catalog", codes=[]
                                        )
                    if (
                        self.name == "action"
                        and not historical
                        and activate is None
                        and self._can_continue(errors)
                    ):

                        async def weekly():
                            data = await self.client.api.weekly()
                            await self.db.job(
                                self.key,
                                "weekly",
                                **data,
                                stamp=stamp(),
                            )

                        await run_feature("weekly", weekly)
                    caps = self.client.caps
                    if (
                        self._can_continue(errors)
                        and activate is None
                        and not historical
                        and (caps.card or caps.balance or caps.transactions)
                    ):
                        await run_feature("loyalty", lambda: self.loyalty(profile))
                    if (
                        not historical
                        and self._can_continue(errors)
                        and self.client.caps.coupons
                    ):
                        offers = await run_feature(
                            "coupons", lambda: self.coupons(silent)
                        )
                        if offers is not None and (
                            automatic is True
                            or self.name == "biedronka"
                            and self.options.get("auto_shakeomarka") is True
                            or activate is not None
                        ):
                            await run_feature(
                                "activation",
                                lambda: self.activate_offers(offers, activate),
                            )

                if (
                    profile
                    and not historical
                    and activate is None
                    and self.name == "lidl_plus"
                    and self.client.api.country == "PL"
                ):
                    from .actions import rewards

                    for kind in ("gift", "scratch"):
                        enabled = self.options.get("auto_" + kind) is True
                        identifier = getattr(
                            self.client.api,
                            "reward_user" if kind == "gift" else "lottery",
                            None,
                        )
                        if self._can_continue(errors) and (
                            isinstance(identifier, (str, int))
                            and identifier
                            or (
                                kind == "scratch"
                                and (await self.db.job(self.key, "scratch_offers")).get(
                                    "lottery"
                                )
                            )
                        ):
                            await run_feature(
                                kind, lambda: rewards(self, kind, automatic=enabled)
                            )
                result = self.finish_report(
                    features, errors, successes, server_wait, started, activate
                )
                if activate is None:
                    job_name = "history" if historical else "current"
                    auth = (
                        "reauth_required"
                        if self._problem(errors) == "auth"
                        else ("connected" if profile is not None else "pending")
                    )
                    if (
                        self.name == "action"
                        and auth == "connected"
                        and ("history" if historical else "receipts") in errors
                        and not features.get(
                            "history" if historical else "receipts", {}
                        ).get("last_success")
                    ):
                        auth = "pending"
                    await self.db.job(
                        self.key,
                        job_name,
                        auth=auth,
                        **(
                            {
                                "status": "paused"
                                if historical and self.cancel_history
                                else "rate_limited"
                                if self.name == "action" and historical and server_wait
                                else "partial_history"
                                if historical
                                else result["status"]
                            }
                            if profile is None
                            or ("history" if historical else "receipts") in errors
                            or self.name == "action"
                            and not historical
                            and errors
                            else {}
                        ),
                        **(
                            {
                                "retry_deadline": result["retry_deadline"]
                                if server_wait
                                else None
                            }
                            if self.name == "action" and historical
                            else {}
                        ),
                    )
                if historical:
                    self.report = {**self.report, "status": previous_status}
                async with self.step("database"), self.db.transaction() as conn:
                    await put(conn, s.runs, run, status=result["status"])
                    problem = self._problem(errors)
                    if not historical:
                        await put(
                            conn, s.state, self.key, account=self.key, problem=problem
                        )
                    await put(
                        conn,
                        s.sync_reports,
                        self.key,
                        account=self.key,
                        payload=dump(self.report),
                    )
                if errors and last.get("success") and not historical:
                    self.emit("sync_problem", problem)
                return result
            except StageFailure as failure:
                errors["database"] = failure.error
                return self.finish_report(
                    features,
                    errors,
                    successes,
                    server_wait,
                    started,
                    activate,
                )
            except asyncio.CancelledError:
                try:
                    async with self.step("database"), self.db.transaction() as conn:
                        await put(
                            conn,
                            s.runs,
                            run,
                            account=self.key,
                            status="cancelled",
                            stamp=stamp(),
                        )
                except StageFailure:
                    pass
                raise
            finally:
                self.task = None

    @staticmethod
    def _can_continue(errors):
        return not any(
            error["category"]
            in ("authentication_failure", "rate_limited", "database_failure")
            for error in errors.values()
        )

    @staticmethod
    def _problem(errors):
        if any(
            error["category"] == "authentication_failure" for error in errors.values()
        ):
            return "auth"
        return "sync" if errors else None

    def finish_report(
        self, features, errors, successes, server_wait, started, activate
    ):
        primary = next(
            (
                error
                for category in (
                    "authentication_failure",
                    "database_failure",
                    "rate_limited",
                )
                for error in errors.values()
                if error["category"] == category
            ),
            None,
        )
        if primary is None and errors:
            primary = next(iter(errors.values()))
        status = "success"
        if primary:
            useful = successes & {"receipts", "loyalty", "coupons"}
            status = (
                "partial"
                if useful
                and activate is None
                and primary["category"]
                not in ("authentication_failure", "database_failure")
                else primary["category"]
            )
        if server_wait:
            self.retry_reason = "rate_limited"
            self.retry = datetime.now(UTC) + timedelta(seconds=server_wait)
        elif {"profile", "receipts", "database"} & errors.keys():
            self.failures += 1
            self.retry_reason = "backoff"
            self.retry = datetime.now(UTC) + timedelta(
                seconds=min(3600, 15 * 2 ** min(8, self.failures))
            )
        else:
            self.failures = 0
            self.retry = None
        result = {
            "status": status,
            "features": features,
            "errors": errors,
            "last_error": list(errors.values())[-1]
            if errors
            else self.report.get("last_error"),
            "retry_deadline": self.retry.isoformat() if self.retry else None,
            "retry_reason": self.retry_reason if self.retry else None,
            "duration_ms": round((perf_counter() - started) * 1000),
            "attempted_at": stamp(),
        }
        # A manual activation does not turn a previous incomplete receipt sync into a success.
        self.report = (
            {**result, "status": self.report.get("status", "pending")}
            if activate is not None
            else result
        )
        _LOGGER.debug(
            "BasketIQ %s sync outcome=%s duration_ms=%d",
            self.name,
            status,
            result["duration_ms"],
        )
        return result

    async def profile(self):
        async with asyncio.timeout(90):
            profile = await self.client.profile()
        if not profile.user_id or uid(self.name, profile.user_id) != self.key:
            raise PermissionError("account_mismatch")
        return profile

    async def loyalty(self, profile):
        if self.name == "biedronka":
            saved = await self.db.job(self.key, "wallet")
            self.client.wallet_retry = {
                k: datetime.fromisoformat(v) for k, v in saved.items()
            }
        async with asyncio.timeout(180):
            await self.client.loyalty(profile)
        if self.name == "biedronka" and self.client.wallet_retry:
            await self.db.job(
                self.key,
                "wallet",
                **{k: v.isoformat() for k, v in self.client.wallet_retry.items()},
            )
        async with self.step("database"), self.db.transaction() as conn:
            await put(
                conn,
                s.loyalty,
                self.key,
                account=self.key,
                balance=profile.balance,
                payload=dump(clean(asdict(profile))),
            )
            for move in profile.transactions:
                external = uid(move)
                await put(
                    conn,
                    s.moves,
                    uid(self.key, external),
                    account=self.key,
                    external=external,
                    stamp=move["when"],
                    amount=str(move["delta"]),
                    payload=dump(clean(move)),
                )

    async def retry_receipt(self, external):
        """Refetch one incomplete stored receipt through the normal adapter."""
        self.check_available()
        async with self.lock:
            self.task = asyncio.current_task()
            try:
                old = await self.db.detail(self.key, external)
                if not old or old["complete"]:
                    raise ValueError("No matching incomplete receipt")
                async with asyncio.timeout(90):
                    async with self.step("profile"):
                        await self.profile()
                    self.client.historical = self.name != "biedronka"
                    cursor = 0
                    for _ in range(100):
                        batch, next_cursor = await self.client.page(cursor)
                        for row in batch:
                            if self.client.key(row) != external:
                                continue
                            async with self.step("receipt_details"):
                                receipt = await self.client.detail(row)
                                if (
                                    receipt.external != external
                                    or not receipt.items
                                    or receipt.total is None
                                ):
                                    raise ValueError("incomplete_receipt")
                            await self.db.save(
                                self.key, self.name, receipt, uid(clean(row))
                            )
                            return
                        if next_cursor is None or next_cursor == cursor:
                            if self.name == "biedronka" and not self.client.historical:
                                self.client.historical = True
                                cursor = 0
                                continue
                            break
                        cursor = next_cursor
                raise ValueError("Receipt unavailable in the retry window")
            except StageFailure as failure:
                if failure.wait:
                    self.retry = datetime.now(UTC) + timedelta(seconds=failure.wait)
                    self.retry_reason = "rate_limited"
                raise ValueError(failure.error["code"]) from None
            finally:
                self.task = None

    async def catalog(self, codes):
        async with asyncio.timeout(60):
            await self.client.api.enrich(codes)
            await self.db.catalog(
                self.name,
                {
                    code: self.client.api.cache[code]
                    for code in codes
                    if code in self.client.api.cache
                },
            )

    async def receipts(self, cursor, silent, force, last, action_codes):
        seen: set[frozenset[str]] = set()
        incomplete = False
        detail_failure = None
        duplicates = saved_duplicates = 0
        job = "history" if force else "current"
        saved = await self.db.job(self.key, job)
        native_lidl = force and self.name == "lidl_plus"
        if native_lidl and saved.get("revision") != LIDL_HISTORY_REVISION:
            cursor = 0
            saved = await self.db.job(
                self.key,
                job,
                revision=LIDL_HISTORY_REVISION,
                cursor=None,
                count=0,
                duplicates=0,
            )
        head = None
        count = saved.get("count", 0) if cursor else 0
        if cursor:
            saved_duplicates = saved.get("duplicates", 0)
        await self.db.job(self.key, job, status="running", count=count)
        processed: set[str] = set()
        cursors = {cursor}
        recovered = False
        for _ in range(250):
            if force and self.cancel_history:
                await self.db.job(self.key, job, status="paused")
                raise ValueError("partial_history")
            async with asyncio.timeout(60):
                try:
                    batch, next_cursor = await self.client.page(cursor)
                except InvalidCursor:
                    if not (
                        force
                        and self.name in ("action", "zabka")
                        and cursor
                        and not recovered
                    ):
                        raise
                    recovered = True
                    cursor = count = duplicates = saved_duplicates = 0
                    seen.clear()
                    processed.clear()
                    cursors = {0}
                    head = None
                    await self.db.job(self.key, job, cursor=None, count=0, duplicates=0)
                    continue
            if self.name == "zabka":
                await self.db.job(self.key, "savings", total=self.client.api.savings)
            keys = tuple(self.client.key(row) for row in batch)
            if head is None and keys:
                head = keys[0]
            page_ids = frozenset(keys)
            duplicates += len(keys) - len(page_ids - processed)
            if page_ids and page_ids in seen:
                await self.db.job(
                    self.key, job, duplicates=saved_duplicates + duplicates
                )
                raise ValueError("invalid_pagination")
            seen.add(page_ids)
            async with self.step("database"):
                known = await self.db.fingerprints(
                    self.key,
                    keys,
                    **({"with_parser": True} if self.name == "lidl_plus" else {}),
                )
                if self.name == "action":
                    from ..retailers import action

                    # Preserve every receipt in the page even if a detail hits 429.
                    for key, row in zip(keys, batch, strict=True):
                        if key not in known:
                            await self.db.save(
                                self.key,
                                self.name,
                                action.parse(row, {}),
                                uid(clean(row)),
                            )
            dans: set[str] = set()
            for key, row in zip(keys, batch, strict=True):
                if force and self.cancel_history:
                    raise ValueError("partial_history")
                if key in processed:
                    continue
                processed.add(key)
                count += 1
                fingerprint = uid(clean(row))
                old = known.get(key)
                previous_complete = old and old["complete"] and old["total"] is not None
                if (
                    (not force or self.name in ("action", "lidl_plus"))
                    and previous_complete
                    and old["fingerprint"] == fingerprint
                    and (not native_lidl or old["parser"] >= self.client.parser_version)
                ):
                    continue
                async with self.step("receipt_details"), asyncio.timeout(60):
                    if self.name == "biedronka":
                        from ..retailers.web import original

                        try:
                            receipt = await self.client.detail(
                                row,
                                await original(self.db, self.key, key) if old else {},
                            )
                        except Exception as exc:
                            # Keep a verified summary even if authorization or a
                            # rate limit interrupts the independent document reads.
                            receipt = self.client.parse(
                                row, {"summary": row}, [], False, {}, {}
                            )
                            receipt.source = "archive" if force else "mobile"
                            if str(exc) == "source_conflict":
                                receipt.conflict = "identity"
                            if receipt.total is not None:
                                await self.db.save(
                                    self.key, self.name, receipt, fingerprint
                                )
                            raise
                    elif self.name == "action":
                        # Summary is already committed. Keep the checkpoint at
                        # this page until all required detail reads succeed.
                        receipt = await self.client.detail(row)
                    elif self.name == "zabka":
                        from ..retailers import zabka

                        try:
                            receipt = await self.client.detail(row)
                        except Exception as exc:
                            receipt = zabka.parse(row, {})
                            if detail_failure is None:
                                detail_failure = describe_error(
                                    exc, "receipt_details", 0
                                )
                            if str(exc) == "source_conflict":
                                receipt.conflict = "identity"
                            if not isinstance(
                                exc, (ValueError, KeyError, TimeoutError)
                            ) or str(exc) in (
                                "operation_unavailable",
                                "source_conflict",
                            ):
                                await self.db.save(
                                    self.key, self.name, receipt, fingerprint
                                )
                                raise
                    elif self.name == "lidl_plus":
                        try:
                            receipt = await self.client.detail(row)
                        except Exception:
                            summary = self.client.parse(row, {})
                            if summary.total is not None:
                                await self.db.save(
                                    self.key, self.name, summary, fingerprint
                                )
                            raise
                    else:
                        receipt = await self.client.detail(row)
                    if receipt.external != key:
                        raise ValueError("invalid_response")
                detail_missing = (
                    not receipt.items
                    and self.name not in ("lidl_plus", "dm", "biedronka")
                ) or receipt.total is None
                # Summary-only upstream records are valid checkpoints. Per-source
                # parser=0 keeps them individually retryable without blocking older pages.
                if detail_missing and self.name == "action":
                    async with self.step("receipt_details"):
                        raise ValueError("incomplete_receipt")
                incomplete |= detail_missing and self.name not in ("action", "zabka")
                if detail_missing and previous_complete:
                    continue
                async with self.step("database"):
                    if (
                        native_lidl
                        and previous_complete
                        and receipt.items
                        and old["parser"] < self.client.parser_version
                        and receipt.total == old["total"]
                    ):
                        from ..retailers.web import original
                        from .maintenance import reconciles

                        raw = await original(self.db, self.key, key)
                        if not raw.get("detail") and reconciles(receipt):
                            receipt.source = "repair"
                    try:
                        new = await self.db.save(
                            self.key, self.name, receipt, fingerprint
                        )
                    except ValueError as exc:
                        if receipt.source != "repair" or str(exc) != "source_conflict":
                            raise
                        await self.db.job(self.key, "repair", status="source_conflict")
                        continue
                    if self.name in ("dm", "action") and not receipt.conflict:
                        dans.update(p.external for p in receipt.items if p.external)
                if force:
                    await asyncio.sleep(0.1)
                if (
                    new
                    and not detail_missing
                    and not silent
                    and receipt.purchased
                    and last
                ):
                    try:
                        date = datetime.fromisoformat(receipt.purchased)
                    except ValueError:
                        continue
                    if not date.tzinfo:
                        date = date.replace(tzinfo=self.client.zone)
                    if date > datetime.fromisoformat(last):
                        self.emit("new_receipt", key)
            if self.name == "action":
                action_codes.update(dans)
            elif dans:
                async with self.step("catalog"):
                    await self.catalog(dans)
            if getattr(self.client, "partial", False):
                raise ValueError("partial_history")
            if next_cursor is None or (
                not force
                and (
                    self.name == "rossmann"
                    and saved.get("head") in keys
                    or self.client.caps.history == "opaque"
                    and saved.get("head") in keys
                )
            ):
                break
            if next_cursor in cursors or (
                self.client.caps.history != "opaque"
                and isinstance(cursor, int)
                and isinstance(next_cursor, int)
                and next_cursor <= cursor
            ):
                raise ValueError("invalid_pagination")
            cursor = next_cursor
            cursors.add(cursor)
            if not incomplete and force:
                await self.db.job(
                    self.key,
                    job,
                    status="running",
                    cursor=cursor,
                    count=count,
                    duplicates=saved_duplicates + duplicates,
                )
            if force:
                await asyncio.sleep(0.2)
        else:
            raise ValueError("partial_history")
        if not incomplete:
            await self.db.job(
                self.key,
                job,
                status="limited"
                if self.name == "lidl_plus"
                or (self.name in ("biedronka", "action", "zabka") and not force)
                else "success",
                cursor=None,
                count=count,
                duplicates=saved_duplicates + duplicates,
                head=head,
            )
        if detail_failure is not None:
            raise StageFailure(detail_failure)
        if incomplete:
            async with self.step("receipt_details"):
                raise ValueError("incomplete_receipt")

    async def coupons(self, silent=True):
        async with asyncio.timeout(180):
            offers = {
                c.external: c.evaluate(self.client.zone)
                for c in await self.client.offers()
            }
        async with self.step("database"):
            created = await self.db.coupon_state(self.key, list(offers.values()))
        from .actions import recover_coupons

        await recover_coupons(self, offers)
        if not silent:
            for external in created:
                self.emit("new_coupon", external)
        return offers

    async def activate_offers(self, offers, target):
        if target not in (None, "*") and (
            target not in offers or not offers[target].eligible
        ):
            raise ValueError("ineligible_coupon")
        for external in list(offers):
            if target not in (None, "*", external):
                continue
            offer = offers.get(external)
            if not offer or not offer.evaluate(self.client.zone).eligible:
                continue
            key = uid(self.key, external)
            if target is None and not await Offers(self.db).permits_automatic(
                self.key, key
            ):
                continue
            from .actions import confirm, reserve
            from .policy import decision

            if target is None and offer.kind == "shake":
                enabled = (
                    self.options.get("auto_shakeomarka", False)
                    if offer.source == "SHAKEOMARKA"
                    else self.options.get("auto_shake", False)
                )
                if enabled is not True:
                    continue
            if self.name in ("lidl_plus", "rossmann"):
                before = offer.metadata.get("blocked")
                async with asyncio.timeout(30):
                    await self.client.check_offer(offer)
                    if before:
                        offer.metadata["blocked"] = before
                async with self.db.transaction() as conn:
                    await put(
                        conn,
                        s.offer_details,
                        key,
                        coupon=key,
                        payload=dump(clean(offer.metadata)),
                    )
                    await put(
                        conn,
                        s.coupons,
                        key,
                        free=offer.eligible
                        and offer.metadata.get("verified_zero") is True,
                        products=dump(offer.products),
                    )
            why = decision(self.name, offer, automatic=target is None)
            identity = uid(external, offer.start, offer.end)
            async with self.db.transaction() as conn:
                last = await conn.scalar(
                    sa.select(s.history.c.status)
                    .where(
                        s.history.c.coupon == key,
                        s.history.c.status.in_(("attempt", "verified", "unconfirmed")),
                    )
                    .order_by(s.history.c.stamp.desc())
                    .limit(1)
                )
            if last in ("attempt", "unconfirmed"):
                continue
            action = await reserve(self, offer.kind, external, identity, why)
            if not action:
                if why and target == external:
                    raise ValueError("ineligible_coupon")
                continue
            async with self.step("database"), self.db.transaction() as conn:
                await self.db.record(conn, key, "attempt")
            async with asyncio.timeout(60):
                await self.client.activate(offer)
            offers = await self.coupons()
            verified = (
                "personal_" + external.removeprefix("shake_") in offers
                and external not in offers
                if offer.kind == "shake"
                else external in offers and offers[external].status == "active"
            )
            async with self.db.transaction() as conn:
                await self.db.record(
                    conn, key, "verified" if verified else "unconfirmed"
                )
            if verified:
                await confirm(self, action, external, {"status": "verified"})
            if not verified:
                raise ValueError("activation_unconfirmed")
