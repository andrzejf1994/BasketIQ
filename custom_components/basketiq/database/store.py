import asyncio
import hashlib
import json
import ssl
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine

from ..core.models import Coupon, Receipt, clean
from ..core.reconcile import reconcile, signed_line
from . import schema as s


def stamp():
    return datetime.now(UTC).isoformat()


def dump(value):
    return json.dumps(value, default=str, sort_keys=True, ensure_ascii=False)


def uid(*keys):
    return hashlib.sha256(dump(keys).encode()).hexdigest()


async def put(conn, table, key, **data):
    where = table.c.id == key
    exists = await conn.scalar(sa.select(table.c.id).where(where))
    query = table.update().where(where) if exists else table.insert().values(id=key)
    await conn.execute(query.values(**data))
    return not exists


async def rows(conn, query):
    return [dict(row) for row in (await conn.execute(query)).mappings()]


async def allocate_receipt(conn, receipt, items, adjustments):
    check = reconcile({**receipt, "items": items, "adjustments": adjustments})
    if not check["allocated_discount"]:
        return
    for item, analyzed in zip(items, check["analyzed_lines"], strict=True):
        amount = signed_line(item) - analyzed
        if amount:
            await put(conn, s.line_discounts, item["id"], amount=amount)


async def backfill_discounts(conn):
    latest = ""
    while True:
        batch = await rows(
            conn,
            sa.select(s.receipts)
            .where(
                s.receipts.c.id > latest,
                sa.select(s.adjustments.c.id)
                .where(
                    s.adjustments.c.receipt == s.receipts.c.id,
                    s.adjustments.c.kind == "discount",
                )
                .exists(),
            )
            .order_by(s.receipts.c.id)
            .limit(100),
        )
        if not batch:
            break
        for receipt in batch:
            key = receipt["id"]
            items = await rows(
                conn,
                s.items.select()
                .where(s.items.c.receipt == key)
                .order_by(s.items.c.position),
            )
            adjustments = await rows(
                conn, s.adjustments.select().where(s.adjustments.c.receipt == key)
            )
            await allocate_receipt(conn, receipt, items, adjustments)
        latest = batch[-1]["id"]


class Store:
    def __init__(self, url, **options):
        self.engine = create_async_engine(
            url, pool_pre_ping=True, hide_parameters=True, **options
        )
        self.lock = asyncio.Lock()
        if self.engine.dialect.name == "sqlite":

            @sa.event.listens_for(self.engine.sync_engine, "connect")
            def enable(db, record):
                db.execute("PRAGMA foreign_keys=ON")

    @classmethod
    async def open(cls, config: dict, path: Path):
        kind = config["engine"]
        args = {}
        if kind not in ("sqlite", "postgresql", "mariadb", "mysql"):
            raise ValueError("Invalid database engine")
        if kind == "sqlite":
            await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
            url = sa.URL.create("sqlite+aiosqlite", database=str(path))
        else:
            driver = "postgresql+asyncpg" if kind == "postgresql" else "mysql+asyncmy"
            url = sa.URL.create(
                driver,
                **{
                    k: config[k]
                    for k in ("username", "password", "host", "port", "database")
                },
            )
            if config.get("tls", True):
                args["ssl"] = await asyncio.to_thread(ssl.create_default_context)
        db = cls(url, connect_args=args)
        try:
            await db.migrate()
            return db
        except BaseException:
            await db.close()
            raise

    @asynccontextmanager
    async def transaction(self):
        async with self.lock, self.engine.begin() as conn:
            yield conn

    async def close(self):
        async with self.lock:
            await self.engine.dispose()

    async def migrate(self):
        async with self.transaction() as conn:
            await conn.run_sync(s.version.create, checkfirst=True)
            revision = await conn.scalar(sa.select(s.version.c.revision))
            extensions = {table for tables in s.MIGRATIONS.values() for table in tables}
            if revision is None:
                await conn.run_sync(
                    s.meta.create_all,
                    tables=[
                        table
                        for table in s.meta.sorted_tables
                        if table not in extensions
                    ],
                )
                await put(conn, s.version, "schema", revision=1)
                revision = 1
            if revision == 1:
                for table in s.meta.sorted_tables:
                    if table not in extensions:
                        for index in table.indexes:
                            await conn.run_sync(index.create, checkfirst=True)
                await put(conn, s.version, "schema", revision=2)
                revision = 2
            for number, tables in s.MIGRATIONS.items():
                if revision == number - 1:
                    await conn.run_sync(s.meta.create_all, tables=tables)
                    if number == 3:
                        await conn.run_sync(s.purchase_date.create, checkfirst=True)
                    if number == 7:
                        await backfill_discounts(conn)
                    await put(conn, s.version, "schema", revision=number)
                    revision = number
            if revision != s.REVISION:
                raise ValueError("Unsupported database revision")
            for table in s.meta.sorted_tables:
                await conn.execute(table.select().limit(0))

    async def account(self, key: str, retailer: str, name: str, person: str | None):
        async with self.transaction() as conn:
            await put(conn, s.retailers, retailer, name=retailer)
            if person:
                await put(conn, s.members, uid(person), person=person)
            await put(
                conn,
                s.accounts,
                key,
                retailer=retailer,
                name=name,
                member=uid(person) if person else None,
            )
            await put(
                conn, s.audit, uuid4().hex, account=key, stamp=stamp(), action="connect"
            )

    async def save(
        self, account: str, retailer: str, r: Receipt, fingerprint: str
    ) -> bool:
        async with self.transaction() as conn:
            return await self.save_receipt(conn, account, retailer, r, fingerprint)

    async def save_receipt(self, conn, account, retailer, r, fingerprint):
        key = uid(account, r.external)
        if not r.items and await conn.scalar(
            sa.select(s.receipts.c.complete).where(s.receipts.c.id == key)
        ):
            return False
        store = uid(retailer, r.store) if r.store else None
        if store:
            await put(conn, s.stores, store, retailer=retailer, name=r.store)
        new = await put(
            conn,
            s.receipts,
            key,
            account=account,
            external=r.external,
            store=store,
            purchased=r.purchased,
            currency=r.currency,
            total=r.total,
            net=r.net,
            savings=r.savings,
            complete=bool(r.items),
            fingerprint=fingerprint,
        )
        prior = await rows(
            conn,
            s.items.select()
            .where(s.items.c.receipt == key)
            .order_by(s.items.c.position),
        )

        def identity(line):
            return (line["product"], line["gtin"], line["name"], bool(line["refund"]))

        line_ids = []
        reused = set()
        historical_ids = {line["id"] for line in prior}
        await put(conn, s.raw, key, receipt=key, payload=dump(clean(r.raw)))
        await conn.execute(
            s.line_discounts.delete().where(
                s.line_discounts.c.id.in_(
                    sa.select(s.items.c.id).where(s.items.c.receipt == key)
                )
            )
        )
        for table in (s.items, s.adjustments):
            await conn.execute(table.delete().where(table.c.receipt == key))
        for index, p in enumerate(r.items):
            product = None
            if p.external or p.gtin:
                product = uid(retailer, p.external or f"gtin:{p.gtin}")
                await put(
                    conn,
                    s.products,
                    product,
                    retailer=retailer,
                    external=p.external,
                    name=p.name,
                    brand=p.brand,
                    image=p.image,
                    link=p.link,
                    package=p.package,
                )
                if p.gtin:
                    await put(
                        conn,
                        s.identifiers,
                        uid(product, p.gtin),
                        product=product,
                        kind="gtin",
                        value=p.gtin,
                    )
            identity_key = (product, p.gtin, p.name, bool(p.refund))
            matches = [
                line
                for line in prior
                if line["id"] not in reused and identity(line) == identity_key
            ]
            same_amount = [
                line
                for line in matches
                if (line["quantity"], line["unit"], line["total"])
                == (p.quantity, p.unit, p.total)
            ]
            if matches:
                line_id = (same_amount or matches)[0]["id"]
            elif new:
                line_id = uid(key, index)
            else:
                line_id = uid(key, "line", identity_key, index)
                suffix = 0
                while line_id in historical_ids or line_id in reused:
                    suffix += 1
                    line_id = uid(key, "line", identity_key, index, suffix)
            reused.add(line_id)
            line_ids.append(line_id)
            await put(
                conn,
                s.items,
                line_id,
                receipt=key,
                product=product,
                name=p.name,
                quantity=p.quantity,
                unit=p.unit,
                price=p.price,
                total=p.total,
                net=p.net,
                refund=p.refund,
                gtin=p.gtin,
                position=index,
            )
        for i, (kind, name, amount) in enumerate(r.adjustments):
            await put(
                conn,
                s.adjustments,
                uid(key, i),
                receipt=key,
                kind=kind,
                name=name,
                amount=amount,
            )
        if any(kind == "discount" for kind, _, _ in r.adjustments):
            await allocate_receipt(
                conn,
                {"complete": bool(r.items), "total": r.total},
                [
                    {"id": line_id, **vars(item)}
                    for line_id, item in zip(line_ids, r.items, strict=True)
                ],
                [{"kind": kind, "amount": amount} for kind, _, amount in r.adjustments],
            )
        return new

    async def list_rows(
        self,
        table,
        account: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict]:
        query = table.select()
        if account:
            query = query.where(table.c.account == account)
        if table is s.receipts:
            query = query.order_by(table.c.purchased.desc(), table.c.id)
        if limit:
            query = query.limit(limit).offset(offset)
        async with self.transaction() as conn:
            return await rows(conn, query)

    async def fingerprints(self, account, keys):
        if not keys:
            return {}
        receipt = s.receipts.c
        async with self.transaction() as conn:
            return {
                row["external"]: row
                for row in await rows(
                    conn,
                    sa.select(
                        receipt.external,
                        receipt.complete,
                        receipt.fingerprint,
                        receipt.total,
                    ).where(receipt.account == account, receipt.external.in_(keys)),
                )
            }

    async def receipts(
        self, account: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict]:
        if not 1 <= limit <= 500 or offset < 0:
            raise ValueError("Invalid page")
        return await self.list_rows(s.receipts, account, limit, offset)

    async def coupons(self, account: str) -> list[dict]:
        return await self.list_rows(s.coupons, account)

    async def loyalty(self, account: str) -> dict | None:
        records = await self.list_rows(s.loyalty, account)
        return json.loads(records[0]["payload"]) if records else None

    async def detail(self, account: str, external: str) -> dict:
        key = uid(account, external)
        async with self.transaction() as conn:
            result = await rows(
                conn,
                sa.select(
                    s.receipts,
                    s.accounts.c.name.label("account_name"),
                    s.accounts.c.retailer,
                    s.stores.c.name.label("store_name"),
                )
                .select_from(
                    s.receipts.join(s.accounts).outerjoin(
                        s.stores, s.stores.c.id == s.receipts.c.store
                    )
                )
                .where(s.receipts.c.id == key, s.receipts.c.account == account),
            )
            if not result:
                return {}
            receipt = result[0]
            receipt["items"] = await rows(
                conn,
                sa.select(
                    s.items,
                    s.products.c.external,
                    s.products.c.brand,
                    s.products.c.image,
                    s.products.c.link,
                )
                .select_from(s.items.outerjoin(s.products))
                .where(s.items.c.receipt == key)
                .order_by(s.items.c.position),
            )
            receipt["adjustments"] = await rows(
                conn, s.adjustments.select().where(s.adjustments.c.receipt == key)
            )
            return receipt

    async def coupon_state(self, account: str, offers: list[Coupon]) -> list[str]:
        created = []
        async with self.transaction() as conn:
            old = {
                row["id"]: row["status"]
                for row in await rows(
                    conn, s.coupons.select().where(s.coupons.c.account == account)
                )
            }
            for offer in offers:
                key = uid(account, offer.external)
                if await put(
                    conn,
                    s.coupons,
                    key,
                    account=account,
                    **{**vars(offer), "products": dump(offer.products)},
                ):
                    created.append(offer.external)
                if old.pop(key, None) != offer.status:
                    await self.record(conn, key, offer.status)
            for key, status in old.items():
                if status not in ("used", "expired", "unavailable"):
                    await put(conn, s.coupons, key, status="unavailable", free=False)
                    await self.record(conn, key, "unavailable")
        return created

    async def record(self, conn, key, status):
        await put(
            conn, s.history, uuid4().hex, coupon=key, status=status, stamp=stamp()
        )

    async def snapshot(self) -> dict:
        async with self.transaction() as conn:
            return {
                t.name: await rows(conn, t.select().order_by(t.c.id))
                for t in s.meta.sorted_tables
            }

    async def restore(self, data: dict):
        version = data.get(s.version.name)
        absent = {
            rev: tuple(
                table
                for number, tables in s.MIGRATIONS.items()
                if number > rev
                for table in tables
            )
            for rev in range(2, s.REVISION + 1)
        }
        revision = next(
            (rev for rev in absent if version == [{"id": "schema", "revision": rev}]),
            None,
        )
        if revision is None:
            raise ValueError("Invalid snapshot")
        missing = {table.name for table in absent[revision]}
        if set(data) != set(s.meta.tables) - missing:
            raise ValueError("Invalid snapshot")
        data = {**data, **{name: [] for name in missing}}
        async with self.transaction() as conn:
            for t in s.meta.sorted_tables:
                if t is s.version:
                    continue
                if await conn.scalar(sa.select(t.c.id).limit(1)):
                    raise ValueError("Destination must be empty")
                if data[t.name]:
                    await conn.execute(t.insert(), data[t.name])
                if await rows(conn, t.select().order_by(t.c.id)) != data[t.name]:
                    raise ValueError("Verification failed")
            if s.line_discounts.name in missing:
                await backfill_discounts(conn)
