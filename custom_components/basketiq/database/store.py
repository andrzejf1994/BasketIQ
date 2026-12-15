import asyncio
import hashlib
import json
import ssl
from contextlib import asynccontextmanager
from dataclasses import replace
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


async def reset_archive_checkpoint(conn):
    # Revision 13 used the recent feed for both jobs.
    await conn.execute(
        s.jobs.delete().where(
            s.jobs.c.source == "history",
            s.jobs.c.account.in_(
                sa.select(s.accounts.c.id).where(s.accounts.c.retailer == "biedronka")
            ),
        )
    )


async def migrate_sources(conn):
    """An old row proves a legacy import, not a particular portal login."""
    r = s.receipts.c
    await conn.execute(
        s.sources.insert().from_select(
            ["id", "receipt", "source", "external", "parser", "amount"],
            sa.select(
                r.id, r.id, sa.literal("legacy"), r.external, sa.literal(1), r.total
            )
            .select_from(s.receipts.outerjoin(s.sources, s.sources.c.receipt == r.id))
            .where(s.sources.c.id.is_(None)),
        )
    )
    await conn.execute(
        s.state.update()
        .where(
            s.state.c.account.in_(
                sa.select(s.accounts.c.id).where(
                    s.accounts.c.retailer.in_(("rossmann", "lidl_plus"))
                )
            )
        )
        .values(cursor=0)
    )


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
    async def open(cls, config: dict, path: Path, *, seed=True, protected=()):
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
            from .classification import initialize

            if seed:
                await initialize(
                    db, path.parent / "basketiq_wydatkomierz_seed.zip", protected
                )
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
                    if number == 14:
                        await reset_archive_checkpoint(conn)
                    if number == 13:
                        await migrate_sources(conn)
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
        old = await rows(conn, s.receipts.select().where(s.receipts.c.id == key))
        prior = await rows(
            conn,
            s.items.select()
            .where(s.items.c.receipt == key)
            .order_by(s.items.c.position),
        )
        original = json.loads(
            await conn.scalar(sa.select(s.raw.c.payload).where(s.raw.c.id == key))
            or "{}"
        )
        incoming = clean(r.raw)
        if r.raw.get("receiptPdf") and r.source in (
            "web",
            "ebon",
            "mobile",
            "archive",
            "partner",
        ):
            # Binary base64 may accidentally contain substrings like "auth".
            from ..core.receipt_document import pdf

            if encoded := pdf(r.raw):
                incoming["receiptPdf"] = encoded
        if retailer in ("lidl_plus", "zabka") and original.get("detail"):
            from ..retailers.lidl_plus.models import _find_html_printed_receipt

            html = _find_html_printed_receipt(original["detail"])
            if html and not _find_html_printed_receipt(incoming.get("detail") or {}):
                incoming["detail"] = {
                    **(incoming.get("detail") or {}),
                    "htmlPrintedReceipt": html,
                }
        conflict = r.conflict
        if old:
            for field in (
                ("currency", "total")
                if retailer in ("biedronka", "dm", "lidl_plus", "action", "zabka")
                else ()
            ):
                if old[0][field] is not None and getattr(r, field) not in (
                    None,
                    old[0][field],
                ):
                    conflict = field
            if (
                original.get("fiscal")
                and incoming.get("fiscal")
                and fiscal_hash(original) != fiscal_hash(incoming)
            ):
                conflict = "fiscal"
        source_id = uid(key, r.source)

        async def record():
            await put(
                conn,
                s.sources,
                source_id,
                receipt=key,
                source=r.source,
                external=r.external,
                parser=r.parser
                if r.items
                and not conflict
                and (r.source == "repair" or len(r.items) >= len(prior))
                else 0,
                conflict=conflict,
                amount=r.total,
                stamp=stamp(),
            )

        if old:
            await record()
            if conflict:
                return False
            if (
                r.source == "web"
                and original.get("summary")
                and original["summary"] != incoming.get("summary")
            ):
                incoming["web_summary"] = incoming.pop("summary", {})
            r.total = r.total if r.total is not None else old[0]["total"]
            r.purchased = r.purchased or old[0]["purchased"]
            r.currency = r.currency or old[0]["currency"]
            r.savings = r.savings if r.savings is not None else old[0]["savings"]
            if prior and (
                not r.items
                or len(r.items) < len(prior)
                and r.source != "repair"
                or original.get("fiscal")
                and not incoming.get("fiscal")
            ):
                for field in (
                    "receiptPdf",
                    "web_summary",
                    "pdf_text",
                    "json_unavailable",
                ):
                    if incoming.get(field):
                        original[field] = incoming[field]
                await put(conn, s.raw, key, payload=dump(original))
                if old[0]["total"] is None and r.total is not None:
                    await put(conn, s.receipts, key, total=r.total)
                return False
            if len(prior) == len(r.items):
                for i, (before, after) in enumerate(zip(prior, r.items, strict=True)):
                    if before["name"] == after.name and (
                        after.total is None or before["total"] in (None, after.total)
                    ):
                        r.items[i] = replace(
                            after,
                            **{
                                k: before[k]
                                for k in (
                                    "gtin",
                                    "quantity",
                                    "unit",
                                    "price",
                                    "total",
                                    "net",
                                )
                                if getattr(after, k) is None
                            },
                        )
        merged = {
            **original,
            **{k: v for k, v in incoming.items() if v is not None or k not in original},
        }
        if r.source == "web" and retailer == "biedronka" and "summary" in incoming:
            merged["web_summary"] = merged.pop("summary", {})
        store = uid(retailer, r.store) if r.store else None
        if store:
            await put(conn, s.stores, store, retailer=retailer, name=r.store)
        new = await put(
            conn,
            s.receipts,
            key,
            account=account,
            external=r.external,
            store=store or (old[0]["store"] if old else None),
            purchased=r.purchased,
            currency=r.currency,
            total=r.total,
            net=r.net,
            savings=r.savings,
            complete=bool(r.items),
            fingerprint=fingerprint,
        )
        if new:
            await record()

        def identity(line):
            return (line["product"], line["gtin"], line["name"], bool(line["refund"]))

        protected = set()
        if prior and retailer in ("lidl_plus", "dm", "biedronka", "action", "zabka"):
            for table in (s.assignments, s.rules):
                protected.update(
                    (
                        await conn.scalars(
                            sa.select(table.c.target).where(
                                table.c.scope == "item",
                                table.c.target.in_([x["id"] for x in prior]),
                            )
                        )
                    ).all()
                )
        line_ids = []
        reused = set()
        historical_ids = {line["id"] for line in prior}
        await put(conn, s.raw, key, receipt=key, payload=dump(merged))
        await conn.execute(
            s.line_discounts.delete().where(
                s.line_discounts.c.id.in_(
                    sa.select(s.items.c.id).where(s.items.c.receipt == key)
                )
            )
        )
        if prior:
            await conn.execute(
                s.classified.delete().where(s.classified.c.id.in_(historical_ids))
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
            if not matches and retailer in (
                "biedronka",
                "dm",
                "lidl_plus",
                "action",
                "zabka",
            ):
                matches = [
                    line
                    for line in prior
                    if line["id"] not in reused
                    and line["name"] == p.name
                    and (line["product"] == product or not line["product"])
                ]
            same_amount = [
                line
                for line in matches
                if (line["quantity"], line["unit"], line["total"])
                == (p.quantity, p.unit, p.total)
            ]
            if matches:
                line_id = (
                    next((x for x in matches if x["id"] in protected), None)
                    or (same_amount or matches)[0]
                )["id"]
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
        if line_ids:
            from .classification import classify_lines

            await classify_lines(conn, line_ids)
        if protected - reused:
            raise ValueError("source_conflict")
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

    async def catalog(self, retailer, observations):
        """Keep current tiles separate. Only add previously unknown identifiers."""
        from ..retailers.adapters import gtin
        from ..retailers.dm import CATALOG

        async with self.transaction() as conn:
            for dan, metadata in observations.items():
                product = uid(retailer, dan)
                await put(
                    conn,
                    s.catalog_snapshots,
                    uid(retailer, dan, metadata),
                    retailer=retailer,
                    external=dan,
                    stamp=stamp(),
                    payload=dump(clean(metadata)),
                )
                tile = (
                    metadata
                    if retailer == "action"
                    else metadata.get(CATALOG[0]) or metadata.get(CATALOG[1]) or {}
                )
                if retailer == "action" and isinstance(tile.get("name"), str):
                    await conn.execute(
                        s.products.update()
                        .where(s.products.c.id == product, s.products.c.name.is_(None))
                        .values(name=tile["name"][:191])
                    )
                    await conn.execute(
                        s.items.update()
                        .where(s.items.c.product == product, s.items.c.name.is_(None))
                        .values(name=tile["name"][:191])
                    )
                brand = tile.get("brand")
                if isinstance(brand, str):
                    await conn.execute(
                        s.products.update()
                        .where(s.products.c.id == product, s.products.c.brand.is_(None))
                        .values(brand=brand[:191])
                    )
                code = gtin(tile.get("gtin") or tile.get("ean"))
                if not code or await conn.scalar(
                    sa.select(s.identifiers.c.id)
                    .where(
                        s.identifiers.c.product == product,
                        s.identifiers.c.kind == "gtin",
                        s.identifiers.c.value != code,
                    )
                    .limit(1)
                ):
                    continue
                await put(
                    conn,
                    s.identifiers,
                    uid(product, code),
                    product=product,
                    kind="gtin",
                    value=code,
                )
                await conn.execute(
                    s.items.update()
                    .where(s.items.c.product == product, s.items.c.gtin.is_(None))
                    .values(gtin=code)
                )

    async def job(self, account, source, **updates):
        key = uid(account, source)
        async with self.transaction() as conn:
            data = json.loads(
                await conn.scalar(sa.select(s.jobs.c.payload).where(s.jobs.c.id == key))
                or "{}"
            )
            if updates:
                data.update(updates)
                await put(
                    conn,
                    s.jobs,
                    key,
                    account=account,
                    source=source,
                    payload=dump(data),
                )
            return data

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

    async def fingerprints(self, account, keys, *, with_parser=False):
        if not keys:
            return {}
        receipt = s.receipts.c
        columns = [
            receipt.external,
            receipt.complete,
            receipt.fingerprint,
            receipt.total,
        ]
        if with_parser:
            columns.append(
                sa.select(sa.func.coalesce(sa.func.max(s.sources.c.parser), 0))
                .where(s.sources.c.receipt == receipt.id)
                .scalar_subquery()
                .label("parser")
            )
        async with self.transaction() as conn:
            return {
                row["external"]: row
                for row in await rows(
                    conn,
                    sa.select(*columns).where(
                        receipt.account == account, receipt.external.in_(keys)
                    ),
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
            receipt["sources"] = await rows(
                conn, s.sources.select().where(s.sources.c.receipt == key)
            )
            document = json.loads(
                await conn.scalar(sa.select(s.raw.c.payload).where(s.raw.c.id == key))
                or "{}"
            )
            from ..retailers.lidl_plus.models import _find_html_printed_receipt

            lines = receipt["items"]
            if receipt["retailer"] == "action":
                detail = document.get("detail") or {}
                receipt["returning_period"] = detail.get("returningPeriod")
                receipt["warranty_years"] = detail.get("warrantyYears")
                from ..retailers.action import exact

                products = detail.get("products") or []
                if len(products) == len(lines):
                    for line, product in zip(lines, products, strict=True):
                        if not isinstance(product, dict):
                            continue
                        prices = (
                            product["price"]
                            if isinstance(product.get("price"), dict)
                            else product
                        )
                        if str(product.get("productCode", product.get("code"))) == str(
                            line["external"]
                        ):
                            try:
                                line["regular_price"] = exact(
                                    prices.get(
                                        "regularSalesPrice", prices.get("regularPrice")
                                    )
                                )
                            except ArithmeticError, ValueError, TypeError:
                                pass
                # One query for the receipt. No current price enters the paid fields.
                codes = {line["external"] for line in lines if line["external"]}
                catalog = s.catalog_snapshots
                latest = {}
                if codes:
                    for observation in await rows(
                        conn,
                        catalog.select()
                        .where(
                            catalog.c.retailer == "action",
                            catalog.c.external.in_(codes),
                        )
                        .order_by(catalog.c.stamp.desc())
                        .limit(500),
                    ):
                        code = observation["external"]
                        if code not in latest:
                            tile = json.loads(observation["payload"])
                            latest[code] = {
                                "stamp": observation["stamp"],
                                "price": tile.get("price"),
                                "currency": tile.get("currency"),
                            }
                for line in lines:
                    line["catalog"] = latest.get(line["external"])
            if receipt["retailer"] == "dm":
                receipt["receipt_points"] = (document.get("detail") or {}).get(
                    "totalPaybackPoints"
                )
            if receipt["retailer"] == "biedronka":
                from ..retailers.biedronka.models import slim_receipt_lines

                fiscal = slim_receipt_lines(document.get("fiscal"))
                receipt["fiscal_total"] = next(
                    (
                        line["sumInCurrency"].get("fiscalTotal")
                        for line in fiscal
                        if "sumInCurrency" in line
                    ),
                    None,
                )
                receipt["extraction"] = document.get("extraction")
            receipt["coverage"] = {
                "amount_known": receipt["total"] is not None,
                "identified": bool(lines)
                and all(x["name"] or x["product"] for x in lines),
                "quantities": bool(lines)
                and all(x["quantity"] is not None for x in lines),
                "known_unit_prices": bool(lines)
                and all(x["price"] is not None for x in lines),
                "metadata": bool(lines) and all(x["gtin"] for x in lines),
                "html": bool(_find_html_printed_receipt(document.get("detail") or {}))
                if receipt["retailer"] in ("lidl_plus", "zabka")
                else False,
                "pdf": bool(document.get("receiptPdf")),
                "fiscal_json": bool(document.get("fiscal")),
                "source_conflict": any(x["conflict"] for x in receipt["sources"]),
            }
            return receipt

    async def coupon_state(
        self, account: str, offers: list[Coupon], *, portal=False
    ) -> list[str]:
        created = []
        async with self.transaction() as conn:
            old = {
                row["id"]: row
                for row in await rows(
                    conn,
                    s.coupons.select().where(
                        s.coupons.c.account == account,
                        s.coupons.c.kind == "web_offer"
                        if portal
                        else sa.or_(
                            s.coupons.c.kind != "web_offer", s.coupons.c.kind.is_(None)
                        ),
                    ),
                )
            }
            for offer in offers:
                key = uid(account, offer.external)
                previous = old.pop(key, None)
                products = offer.products
                if previous and not products:
                    # List refreshes can omit associations fetched from details.
                    products = json.loads(previous["products"])
                if await put(
                    conn,
                    s.coupons,
                    key,
                    account=account,
                    **{
                        **{k: v for k, v in vars(offer).items() if k != "metadata"},
                        "products": dump(products),
                    },
                ):
                    created.append(offer.external)
                await put(
                    conn,
                    s.offer_details,
                    key,
                    coupon=key,
                    payload=dump(clean(offer.metadata)),
                )
                if previous is None or previous["status"] != offer.status:
                    await self.record(conn, key, offer.status)
            for key, previous in old.items():
                if previous["status"] not in ("used", "expired", "unavailable"):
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
            if s.actions.name in missing:
                await reset_archive_checkpoint(conn)
            if s.sources.name in missing:
                await migrate_sources(conn)
            if s.line_discounts.name in missing:
                await backfill_discounts(conn)


def fiscal_hash(raw):
    fiscal = raw.get("fiscal")
    if not fiscal:
        return None
    return uid(fiscal.get("data", fiscal) if isinstance(fiscal, dict) else fiscal)
