import asyncio
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import sqlalchemy as sa

from ..database import schema as s
from ..database.offers import Offers
from ..database.store import Store, dump, put, stamp, uid
from ..retailers.adapters import AUTH_ERRORS, Adapter, Biedronka
from ..retailers.transport import RateLimited
from .models import clean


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
        self.retry = None
        self.task = None

    async def stop(self):
        self.stopped = True
        if self.task and self.task != asyncio.current_task():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        async with self.lock:
            pass

    async def sync(self, *, historical=False, automatic=False, activate=None):
        async with self.lock:
            if self.stopped:
                raise RuntimeError("Account unloaded")
            if self.retry and datetime.now(UTC) < self.retry:
                raise RateLimited(
                    int((self.retry - datetime.now(UTC)).total_seconds()) + 1
                )
            self.task = asyncio.current_task()
            run = uuid4().hex
            last = {}
            try:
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
                async with asyncio.timeout(90):
                    profile = await self.client.profile()
                    if (
                        not profile.user_id
                        or uid(self.name, profile.user_id) != self.key
                    ):
                        raise PermissionError("Account mismatch")
                initial = not last.get("success")
                cursor = 0 if historical else last.get("cursor") or 0
                if activate is None:
                    await self.receipts(
                        cursor, initial or historical, historical, last.get("success")
                    )
                async with asyncio.timeout(180):
                    if isinstance(self.client, Biedronka):
                        await self.client.loyalty(profile)
                    async with self.db.transaction() as conn:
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
                    if self.client.caps.coupons:
                        await self.coupons(automatic, activate, initial or historical)
                async with self.db.transaction() as conn:
                    await put(conn, s.runs, run, status="ok")
                    fields = (
                        {} if activate is not None else dict(success=stamp(), cursor=0)
                    )
                    await put(
                        conn,
                        s.state,
                        self.key,
                        account=self.key,
                        problem=None,
                        **fields,
                    )
                self.failures = 0
                self.retry = None
            except asyncio.CancelledError:
                async with self.db.transaction() as conn:
                    await put(
                        conn,
                        s.runs,
                        run,
                        account=self.key,
                        status="cancelled",
                        stamp=stamp(),
                    )
                raise
            except Exception as exc:
                self.failures += 1
                wait = max(
                    getattr(exc, "wait", 0), min(3600, 15 * 2 ** min(8, self.failures))
                )
                self.retry = datetime.now(UTC) + timedelta(seconds=wait)
                problem = "auth" if isinstance(exc, AUTH_ERRORS) else "sync"
                async with self.db.transaction() as conn:
                    await put(
                        conn,
                        s.runs,
                        run,
                        account=self.key,
                        status=problem,
                        stamp=stamp(),
                    )
                    await put(
                        conn, s.state, self.key, account=self.key, problem=problem
                    )
                if last.get("success") and not historical:
                    self.emit("sync_problem", problem)
                raise
            finally:
                self.task = None

    async def retry_receipt(self, external):
        """Refetch one incomplete stored receipt through the normal adapter."""
        async with self.lock:
            if self.stopped or self.retry and datetime.now(UTC) < self.retry:
                raise ValueError("Account is unavailable for retry")
            self.task = asyncio.current_task()
            try:
                old = await self.db.detail(self.key, external)
                if not old or old["complete"]:
                    raise ValueError("No matching incomplete receipt")
                async with asyncio.timeout(90):
                    profile = await self.client.profile()
                    if (
                        not profile.user_id
                        or uid(self.name, profile.user_id) != self.key
                    ):
                        raise ValueError("Account mismatch")
                    cursor = 0
                    for _ in range(100):
                        batch, next_cursor = await self.client.page(cursor)
                        for row in batch:
                            if self.client.key(row) != external:
                                continue
                            receipt = await self.client.detail(row)
                            if receipt.external != external or not receipt.items:
                                raise ValueError(
                                    "The retailer did not return complete receipt details"
                                )
                            await self.db.save(
                                self.key, self.name, receipt, uid(clean(row))
                            )
                            return
                        if next_cursor is None or next_cursor <= cursor:
                            break
                        cursor = next_cursor
                raise ValueError("Receipt unavailable in the retry window")
            finally:
                self.task = None

    async def receipts(self, cursor, silent, force, last):
        seen = set()
        while True:
            async with asyncio.timeout(60):
                batch, next_cursor = await self.client.page(cursor)
            keys = tuple(self.client.key(row) for row in batch)
            if keys and keys in seen:
                break
            seen.add(keys)
            known = await self.db.fingerprints(self.key, keys) if not force else {}
            for key, row in zip(keys, batch, strict=True):
                fingerprint = uid(clean(row))
                old = known.get(key)
                if (
                    not force
                    and old
                    and old["complete"]
                    and old["fingerprint"] == fingerprint
                ):
                    continue
                async with asyncio.timeout(60):
                    receipt = await self.client.detail(row)
                new = await self.db.save(self.key, self.name, receipt, fingerprint)
                if new and not silent and receipt.purchased and last:
                    try:
                        date = datetime.fromisoformat(receipt.purchased)
                    except ValueError:
                        continue
                    if not date.tzinfo:
                        date = date.replace(tzinfo=self.client.zone)
                    if date > datetime.fromisoformat(last):
                        self.emit("new_receipt", key)
            if next_cursor is None:
                break
            if next_cursor <= cursor:
                raise ValueError("Invalid cursor")
            cursor = next_cursor
            async with self.db.transaction() as conn:
                await put(conn, s.state, self.key, account=self.key, cursor=cursor)

    async def coupons(self, automatic, target, silent):
        async def listing():
            return {
                c.external: c.evaluate(self.client.zone)
                for c in await self.client.offers()
            }

        offers = await listing()
        created = await self.db.coupon_state(self.key, list(offers.values()))
        if not silent:
            for external in created:
                self.emit("new_coupon", external)
        if not automatic and target is None:
            return
        if target not in (None, "*") and (
            target not in offers or not offers[target].eligible
        ):
            raise ValueError("Ineligible coupon")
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
            async with self.db.transaction() as conn:
                tried = await conn.scalar(
                    sa.select(s.history.c.stamp)
                    .where(s.history.c.coupon == key, s.history.c.status == "attempt")
                    .order_by(s.history.c.stamp.desc())
                    .limit(1)
                )
                if tried and datetime.fromisoformat(tried) > datetime.now(
                    UTC
                ) - timedelta(hours=1):
                    continue
                await self.db.record(conn, key, "attempt")
            await self.client.activate(offer)
            offers = await listing()
            await self.db.coupon_state(self.key, list(offers.values()))
            verified = (
                external not in offers
                if offer.kind == "shake"
                else external in offers and offers[external].status == "active"
            )
            async with self.db.transaction() as conn:
                await self.db.record(
                    conn, key, "verified" if verified else "unconfirmed"
                )
            if not verified:
                raise ValueError("Activation not confirmed")
