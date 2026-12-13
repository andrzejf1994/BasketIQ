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
            if revision is None:
                await conn.run_sync(s.meta.create_all)
                await put(conn, s.version, "schema", revision=1)
                revision = 1
            if revision == 1:
                for table in s.meta.sorted_tables:
                    for index in table.indexes:
                        await conn.run_sync(index.create, checkfirst=True)
                await put(conn, s.version, "schema", revision=2)
            elif revision != 2:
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
        key = uid(account, r.external)
        async with self.transaction() as conn:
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
            await put(conn, s.raw, key, receipt=key, payload=dump(clean(r.raw)))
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
                await put(
                    conn,
                    s.items,
                    uid(key, index),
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
                s.receipts.select().where(
                    s.receipts.c.id == key, s.receipts.c.account == account
                ),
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
        if set(data) != set(s.meta.tables) or data[s.version.name] != [
            {"id": "schema", "revision": 2}
        ]:
            raise ValueError("Invalid snapshot")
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
