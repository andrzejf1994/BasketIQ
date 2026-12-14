"""Portable queries and source-preserving catalog operations."""

import json
import re
from datetime import date, timedelta
from typing import TypedDict
from uuid import uuid4

import sqlalchemy as sa

from . import schema as s
from .store import dump, put, rows, stamp, uid


class Filters(TypedDict, total=False):
    account: str
    retailer: str
    member: str
    start: str
    end: str
    currency: str
    category: str
    equivalent: str
    product: str
    minimum: int
    maximum: int
    search: str
    retailer_product: str
    label: str


PURPOSES = (
    "spending",
    "budgets",
    "frequency",
    "inventory",
    "predictions",
    "todo",
    "prices",
    "index",
    "notifications",
    "restricted",
    "ai",
)
SCOPES = ("item", "receipt", "product", "equivalent", "category", "account", "retailer")


def line_source(*, manual_only=False):
    item_map = s.assignments.alias("item_map")
    retailer_map = s.assignments.alias("retailer_map")
    named = s.assignments.alias("named")
    global_map = s.assignments.alias("global_map")
    verified = (
        sa.select(s.identifiers.c.id)
        .where(
            s.identifiers.c.product == s.items.c.product,
            s.identifiers.c.kind == "gtin",
            s.identifiers.c.value == s.items.c.gtin,
        )
        .correlate(s.items)
        .exists()
    )
    return (
        s.items.join(s.receipts)
        .join(s.accounts)
        .outerjoin(s.line_discounts, s.line_discounts.c.id == s.items.c.id)
        .outerjoin(
            item_map,
            sa.and_(item_map.c.scope == "item", item_map.c.target == s.items.c.id),
        )
        .outerjoin(
            retailer_map,
            sa.and_(
                retailer_map.c.scope == "retailer_product",
                retailer_map.c.target == s.items.c.product,
            ),
        )
        .outerjoin(
            global_map,
            sa.and_(
                global_map.c.scope == "gtin",
                global_map.c.target == s.items.c.gtin,
                verified,
            ),
        )
        .outerjoin(s.classified, s.classified.c.id == s.items.c.id)
        .outerjoin(
            named,
            sa.and_(named.c.scope == "name", named.c.target == s.classified.c.target),
        )
        .outerjoin(
            s.canonical,
            s.canonical.c.id
            == sa.func.coalesce(
                item_map.c.canonical,
                retailer_map.c.canonical,
                global_map.c.canonical,
                None if manual_only else named.c.canonical,
            ),
        )
    )


def descendants(category):
    base = sa.select(s.categories.c.id).where(s.categories.c.id == category)
    tree = base.cte(recursive=True)
    return tree.union_all(
        sa.select(s.category_options.c.id).join(
            tree, s.category_options.c.parent == tree.c.id
        )
    )


def winning_rule(purpose, field="included"):
    rules = s.rules.alias()
    targets = (
        s.items.c.id,
        s.receipts.c.id,
        s.canonical.c.id,
        s.canonical.c.equivalent,
        s.canonical.c.category,
        s.accounts.c.id,
        s.accounts.c.retailer,
    )
    matches = [
        sa.and_(rules.c.scope == scope, rules.c.target == target)
        for scope, target in zip(SCOPES, targets, strict=True)
    ]
    return (
        sa.select(rules.c[field])
        .where(rules.c.purpose == purpose, sa.or_(*matches))
        # Older SQLite releases cannot resolve outer columns in ORDER BY.
        # The WHERE clause already verifies the matching target for each scope.
        .order_by(
            sa.case(
                {scope: rank for rank, scope in enumerate(SCOPES)}, value=rules.c.scope
            )
        )
        .limit(1)
        .correlate(s.items, s.receipts, s.accounts, s.canonical)
        .scalar_subquery()
    )


def included(purpose):
    return sa.func.coalesce(winning_rule(purpose), sa.true())


def receipt_conditions(filters: Filters, receipt=s.receipts.c):
    account = s.accounts.c
    for field in ("account", "currency"):
        if field in filters:
            yield receipt[field] == filters[field]
    for field in ("retailer", "member"):
        if field in filters:
            yield account[field] == filters[field]
    if "start" in filters:
        yield receipt.purchased >= filters["start"]
    if "end" in filters:
        end = date.fromisoformat(filters["end"])
        if end < date.max:
            yield receipt.purchased < (end + timedelta(days=1)).isoformat()
    if "minimum" in filters:
        yield receipt.total >= filters["minimum"]
    if "maximum" in filters:
        yield receipt.total <= filters["maximum"]


def line_conditions(filters: Filters):
    for field, column in (
        ("category", s.canonical.c.category),
        ("product", s.canonical.c.id),
        ("equivalent", s.canonical.c.equivalent),
    ):
        if field == "category" and field in filters:
            yield column.in_(sa.select(descendants(filters[field]).c.id))
        elif field in filters:
            yield column == filters[field]
    if "retailer_product" in filters:
        yield s.items.c.product == filters["retailer_product"]
    if "label" in filters:
        yield s.items.c.name == filters["label"]
    if search := filters.get("search"):

        def folded(column):
            value = sa.func.lower(column)
            # SQLite lower() is ASCII-only by default.
            for upper in "ĄĆĘŁŃÓŚŹŻ":
                if upper.lower() in search.lower():
                    value = sa.func.replace(value, upper, upper.lower())
            return value

        yield sa.or_(
            *(
                folded(column).contains(search.lower(), autoescape=True)
                for column in (s.items.c.name, s.canonical.c.name)
            )
        )


LINE_FILTERS = frozenset(
    ("category", "product", "equivalent", "search", "retailer_product", "label")
)


def default_categories():
    return {
        "food": ("Żywność", None),
        "dairy": ("Nabiał i jaja", "food"),
        "meat": ("Mięso i wędliny", "food"),
        "bakery": ("Pieczywo", "food"),
        "vegetables": ("Warzywa", "food"),
        "fruit": ("Owoce", "food"),
        "dry_goods": ("Produkty sypkie", "food"),
        "prepared": ("Produkty gotowe", "food"),
        "snacks": ("Przekąski", "food"),
        "sweets": ("Słodycze", "food"),
        "beverages": ("Napoje", None),
        "alcohol": ("Alkohol", "beverages"),
        "hygiene": ("Higiena osobista", None),
        "cosmetics": ("Kosmetyki", None),
        "cleaning": ("Chemia gospodarcza", None),
        "laundry": ("Pranie", None),
        "paper": ("Artykuły papierowe", None),
        "pets": ("Zwierzęta", None),
        "other": ("Inne", None),
        "fish": ("Ryby i owoce morza", "food"),
        "frozen": ("Mrożonki", "food"),
        "seasoning": ("Przyprawy i sosy", "food"),
        "housekeeping": ("Sprzątanie", "cleaning"),
        "dishes": ("Mycie naczyń", "cleaning"),
        "care": ("Pielęgnacja", None),
        "home": ("Dom i ogród", None),
        "clothing": ("Odzież i obuwie", None),
        "health": ("Zdrowie", None),
        "electronics": ("Elektronika", None),
        "unclassified": ("Niesklasyfikowane", None),
    }


class Catalog:
    def __init__(self, db):
        self.db = db

    async def seed_categories(self):
        legacy = {
            "food": ("Food", None),
            "dairy": ("Dairy", "food"),
            "meat": ("Meat and cold cuts", "food"),
            "bakery": ("Bakery", "food"),
            "vegetables": ("Vegetables", "food"),
            "fruit": ("Fruit", "food"),
            "dry_goods": ("Dry goods", "food"),
            "prepared": ("Prepared meals", "food"),
            "snacks": ("Snacks", "food"),
            "sweets": ("Sweets", "food"),
            "beverages": ("Beverages", None),
            "alcohol": ("Alcohol", "beverages"),
            "hygiene": ("Personal hygiene", None),
            "cosmetics": ("Cosmetics", None),
            "cleaning": ("Household cleaning", None),
            "laundry": ("Laundry", None),
            "paper": ("Paper products", None),
            "pets": ("Pets", None),
            "other": ("Other", None),
        }
        defaults = default_categories()
        groups = dict(
            milk="Mleko",
            bread="Chleb",
            eggs="Jaja",
            butter="Masło",
            cheese="Ser żółty",
            cold_cuts="Wędlina",
            toilet_paper="Papier toaletowy",
            washing_powder="Proszek do prania",
        )
        async with self.db.transaction() as conn:
            if await conn.scalar(
                sa.select(s.catalog_state.c.id).where(
                    s.catalog_state.c.id.in_(("defaults", "seed-v1"))
                )
            ):
                return
            await put(conn, s.catalog_state, "defaults", payload=dump(defaults))
            from .imports import MANUAL

            for table, generated_id in ((s.accounts, MANUAL), (s.retailers, "manual")):
                await conn.execute(
                    table.update()
                    .where(table.c.id == generated_id, table.c.name == "Manual")
                    .values(name="Zakupy ręczne")
                )
            current = {
                row["id"]: row
                for row in await rows(
                    conn,
                    sa.select(
                        s.categories,
                        s.category_options.c.parent,
                        s.category_options.c.archived,
                    ).outerjoin(
                        s.category_options, s.category_options.c.id == s.categories.c.id
                    ),
                )
            }
            names = {
                row["name"].strip().casefold(): key for key, row in current.items()
            }
            # Generated IDs are stable. Never rename UUID records or reparent an existing tree.
            migrate = not any(key in current for key in defaults.keys() - legacy.keys())
            if not current:
                defaults.update(
                    beverages=("Napoje", "food"), laundry=("Pranie", "cleaning")
                )
            for key, (name, parent) in defaults.items():
                if name.casefold() in names:
                    continue
                if key in current:
                    row = current[key]
                    if (
                        migrate
                        and row["archived"] is False
                        and legacy.get(key) == (row["name"], row["parent"])
                    ):
                        await put(conn, s.categories, key, name=name)
                    continue
                if parent and parent not in current:
                    parent = names.get(defaults[parent][0].casefold())
                await put(conn, s.categories, key, name=name)
                await put(conn, s.category_options, key, parent=parent, archived=False)
                names[name.casefold()] = key
            existing = await rows(conn, s.groups.select())
            for key, name in groups.items():
                if not any(
                    row["id"] == key
                    or row["name"].strip().casefold() == name.casefold()
                    for row in existing
                ):
                    await put(conn, s.groups, key, name=name)

    async def receipts(self, filters: Filters, limit: int, offset: int, sort: str):
        listing = s.receipts.alias("receipt_listing")
        receipt = listing.c
        columns = {
            "newest": receipt.purchased.desc(),
            "oldest": receipt.purchased,
            "highest": receipt.total.desc(),
        }
        query = (
            sa.select(
                listing,
                sa.select(sa.func.count())
                .select_from(s.items)
                .where(s.items.c.receipt == receipt.id)
                .scalar_subquery()
                .label("item_count"),
                sa.select(s.stores.c.name)
                .where(s.stores.c.id == receipt.store)
                .scalar_subquery()
                .label("store_name"),
                s.accounts.c.name.label("account_name"),
                s.accounts.c.retailer,
                s.accounts.c.member,
            )
            .select_from(listing.join(s.accounts))
            .where(*receipt_conditions(filters, receipt))
            .order_by(columns[sort], receipt.id)
        )
        if LINE_FILTERS.intersection(filters):
            query = query.where(
                sa.select(s.items.c.id)
                .select_from(line_source())
                .where(s.items.c.receipt == receipt.id, *line_conditions(filters))
                .correlate(listing)
                .exists()
            )
        async with self.db.transaction() as conn:
            return await rows(conn, query.limit(limit).offset(offset))

    async def products(
        self, filters: Filters, limit: int, offset: int, unmapped: bool, sort="newest"
    ):
        from .finance import signed_amount

        columns = (
            s.receipts.c.currency,
            s.items.c.product,
            s.items.c.name,
            s.items.c.gtin,
            s.accounts.c.retailer,
            s.canonical.c.id.label("canonical"),
            s.canonical.c.name.label("canonical_name"),
            s.canonical.c.category,
            s.canonical.c.equivalent,
        )
        query = (
            sa.select(
                *columns,
                sa.func.min(s.items.c.id).label("sample_item"),
                sa.func.count().label("occurrences"),
                sa.func.count(
                    sa.distinct(sa.case((included("frequency"), s.receipts.c.id)))
                ).label("visits"),
                sa.func.max(s.receipts.c.purchased).label("last_purchase"),
                sa.func.max(
                    sa.case(
                        (
                            sa.func.length(s.products.c.image) <= 150000,
                            s.products.c.image,
                        )
                    )
                ).label("image"),
                sa.func.sum(sa.case((included("spending"), signed_amount()))).label(
                    "amount"
                ),
            )
            .select_from(
                line_source().outerjoin(
                    s.products, s.items.c.product == s.products.c.id
                )
            )
            .where(*receipt_conditions(filters), *line_conditions(filters))
        )
        if unmapped:
            query = query.where(s.canonical.c.id.is_(None))
        async with self.db.transaction() as conn:
            records = await rows(
                conn,
                query.group_by(*columns)
                .order_by(
                    {
                        "newest": sa.desc("last_purchase"),
                        "oldest": sa.asc("last_purchase"),
                        "frequent": sa.desc("visits"),
                        "highest": sa.desc("amount"),
                    }[sort],
                    *columns,
                )
                .limit(limit)
                .offset(offset),
            )

        for row in records:
            # Never initiate a remote image request from purchase history.
            if not re.fullmatch(
                r"data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+",
                row.get("image") or "",
            ):
                row.pop("image", None)
            if row["amount"] is not None:
                row["amount"] = int(row["amount"])
        return records

    async def directory(self):
        async with self.db.transaction() as conn:
            return {
                "members": await rows(
                    conn, sa.select(s.members.c.id, s.members.c.person.label("name"))
                ),
                "accounts": await rows(
                    conn, s.accounts.select().order_by(s.accounts.c.name)
                ),
                "categories": await rows(
                    conn,
                    sa.select(
                        s.categories,
                        s.category_options.c.parent,
                        s.category_options.c.archived,
                        s.category_labels.c.english,
                    )
                    .select_from(
                        s.categories.outerjoin(
                            s.category_options,
                            s.categories.c.id == s.category_options.c.id,
                        ).outerjoin(
                            s.category_labels,
                            s.categories.c.id == s.category_labels.c.id,
                        )
                    )
                    .order_by(s.categories.c.name),
                ),
                "groups": await rows(conn, s.groups.select().order_by(s.groups.c.name)),
                "products": await rows(
                    conn,
                    s.canonical.select()
                    .where(
                        ~s.canonical.c.id.in_(
                            sa.select(s.assignments.c.canonical).where(
                                s.assignments.c.scope == "name",
                                s.assignments.c.canonical.is_not(None),
                            )
                        )
                    )
                    .order_by(s.canonical.c.name)
                    .limit(500),
                ),
                "freshness": await rows(conn, s.state.select()),
            }

    async def edit(
        self,
        kind,
        name,
        key=None,
        parent=None,
        category=None,
        equivalent=None,
        archived=False,
    ):
        table = {"category": s.categories, "group": s.groups, "product": s.canonical}[
            kind
        ]
        key = key or uuid4().hex
        async with self.db.transaction() as conn:
            if kind == "category":
                ancestor = parent
                seen = {key}
                while ancestor:
                    if ancestor in seen:
                        raise ValueError("Category cycle")
                    if not await conn.scalar(
                        sa.select(s.categories.c.id).where(
                            s.categories.c.id == ancestor
                        )
                    ):
                        raise ValueError("Missing parent")
                    seen.add(ancestor)
                    ancestor = await conn.scalar(
                        sa.select(s.category_options.c.parent).where(
                            s.category_options.c.id == ancestor
                        )
                    )
            values = {"name": name}
            if kind == "product":
                values.update(category=category, equivalent=equivalent)
            if kind == "category":
                if name != await conn.scalar(
                    sa.select(s.categories.c.name).where(s.categories.c.id == key)
                ):
                    await conn.execute(
                        s.category_labels.update()
                        .where(s.category_labels.c.id == key)
                        .values(english=None)
                    )
            await put(conn, table, key, **values)
            if kind == "category":
                await put(
                    conn, s.category_options, key, parent=parent, archived=archived
                )
        return key

    async def assign(self, assignments):
        async with self.db.transaction() as conn:
            return await self._assign(conn, assignments)

    async def _assign(self, conn, assignments):
        changes = []
        for scope, target, canonical in assignments:
            resource, column = {
                "name": (s.names, s.names.c.id),
                "item": (s.items, s.items.c.id),
                "retailer_product": (s.products, s.products.c.id),
                "gtin": (s.identifiers, s.identifiers.c.value),
            }[scope]
            query = sa.select(column).select_from(resource).where(column == target)
            if scope == "gtin":
                query = query.where(s.identifiers.c.kind == "gtin")
            if not await conn.scalar(query.limit(1)):
                raise ValueError("Mapping target unavailable")
            key = uid(scope, target)
            previous = await conn.scalar(
                sa.select(s.assignments.c.canonical).where(s.assignments.c.id == key)
            )
            if previous == canonical:
                continue
            await put(
                conn,
                s.assignments,
                key,
                scope=scope,
                target=target,
                canonical=canonical,
            )
            change = uuid4().hex
            changes.append(change)
            await put(
                conn,
                s.mapping_log,
                change,
                assignment=key,
                previous=previous,
                current=canonical,
                stamp=stamp(),
            )
        return changes

    async def undo(self, change):
        async with self.db.transaction() as conn:
            await self._undo(conn, change)

    async def _undo(self, conn, change):
        history = await rows(
            conn, s.mapping_log.select().where(s.mapping_log.c.id == change)
        )
        if not history:
            raise ValueError("Unknown mapping change")
        record = history[0]
        key = record["assignment"]
        latest = await conn.scalar(
            sa.select(s.mapping_log.c.id)
            .where(s.mapping_log.c.assignment == key)
            .order_by(s.mapping_log.c.stamp.desc(), s.mapping_log.c.id.desc())
            .limit(1)
        )
        if latest != change:
            raise ValueError("A newer mapping supersedes this change")
        await put(conn, s.assignments, key, canonical=record["previous"])
        if target := await conn.scalar(
            sa.select(s.assignments.c.target).where(
                s.assignments.c.id == key, s.assignments.c.scope == "name"
            )
        ):
            from .classification import refresh_name

            await refresh_name(conn, target)
        await put(
            conn,
            s.mapping_log,
            uuid4().hex,
            assignment=key,
            previous=record["current"],
            current=record["previous"],
            stamp=stamp(),
        )

    async def similarity(self, item):
        import unicodedata
        from fractions import Fraction

        def tokens(name):
            return set(
                re.findall(
                    r"[^\W_]+", unicodedata.normalize("NFKC", name or "").casefold()
                )
            )

        source = (
            line_source()
            .outerjoin(s.products, s.products.c.id == s.items.c.product)
            .outerjoin(s.packages, s.packages.c.id == s.items.c.product)
        )
        fields = (
            s.items.c.name,
            s.items.c.product,
            s.items.c.unit,
            s.products.c.brand,
            s.products.c.external,
            s.accounts.c.retailer,
            s.packages.c.size,
            s.packages.c.unit.label("package_unit"),
            s.packages.c.count,
            s.canonical.c.id.label("canonical"),
        )
        query = sa.select(*fields).select_from(source)
        async with self.db.transaction() as conn:
            samples = await rows(conn, query.where(s.items.c.id == item))
            if not samples:
                raise ValueError("Unknown receipt item")
            sample = samples[0]
            candidates = await rows(
                conn,
                query.where(s.canonical.c.id.is_not(None))
                .distinct()
                .order_by(s.canonical.c.id, s.items.c.name, s.items.c.product)
                .limit(5000),
            )
            products = await rows(
                conn, s.canonical.select().order_by(s.canonical.c.id).limit(5000)
            )
            identifiers = await rows(
                conn,
                sa.select(s.identifiers.c.product, s.identifiers.c.value).where(
                    s.identifiers.c.kind == "gtin"
                ),
            )
        from .purchases import normalized

        verified = {}
        for identifier in identifiers:
            verified.setdefault(identifier["product"], set()).add(identifier["value"])
        names = {row["id"]: row["name"] for row in products}
        ranked = {}

        def pack(row):
            size = normalized(row.get("size"), row.get("package_unit"))
            return (size[0] * row["count"], size[1]) if size and row["count"] else None

        for candidate in [
            *candidates,
            *({"canonical": key, "name": name} for key, name in names.items()),
        ]:
            reasons = []
            key = candidate["canonical"]
            left, right = tokens(sample["name"]), tokens(candidate["name"])
            score = (
                int(50 * Fraction(len(left & right), len(left | right)))
                if left | right
                else 0
            )
            if score:
                reasons.append("name_match")
            if verified.get(sample["product"], set()) & verified.get(
                candidate.get("product"), set()
            ):
                reasons.append("verified_identifier")
                score += 100
            if (
                sample["external"]
                and sample["external"] == candidate.get("external")
                and sample["retailer"] == candidate.get("retailer")
            ):
                reasons.append("retailer_code")
                score += 70
            if tokens(sample["brand"]) and tokens(sample["brand"]) == tokens(
                candidate.get("brand")
            ):
                reasons.append("brand_match")
                score += 15
            if pack(sample) and pack(candidate):
                if pack(sample) == pack(candidate):
                    reasons.append("package_match")
                    score += 15
                else:
                    reasons.append("package_differs")
                    score -= 20
            if sample["unit"] and sample["unit"] == candidate.get("unit"):
                reasons.append("unit_match")
                score += 5
            if key == sample["canonical"]:
                reasons.append("approved_mapping")
                score += 25
            if score > ranked.get(key, {}).get("score", 0):
                ranked[key] = {
                    "id": key,
                    "name": names.get(key, candidate["name"]),
                    "score": score,
                    "reasons": ", ".join(reasons),
                }
        return sorted(ranked.values(), key=lambda row: (-row["score"], row["id"]))[:8]

    async def split_items(self, source, limit, offset):
        async with self.db.transaction() as conn:
            return await rows(
                conn,
                self._split_lines(source)
                .order_by(s.receipts.c.purchased.desc(), s.items.c.id)
                .limit(limit)
                .offset(offset),
            )

    @staticmethod
    def _split_lines(source):
        from .finance import signed_amount

        return (
            sa.select(
                s.items.c.id,
                s.items.c.name,
                s.items.c.product,
                s.items.c.quantity,
                s.items.c.unit,
                s.items.c.total,
                signed_amount().label("charge"),
                s.receipts.c.currency,
                s.receipts.c.purchased,
                s.accounts.c.name.label("account_name"),
            )
            .select_from(line_source())
            .where(s.canonical.c.id == source)
        )

    async def split(self, source, items, destination=None, name=None, future=False):
        if not items or destination == source or bool(destination) == bool(name):
            raise ValueError("Choose a different destination or a new product name")
        items = set(items)
        async with self.db.transaction() as conn:
            selected = await rows(
                conn, self._split_lines(source).where(s.items.c.id.in_(items))
            )
            if len(selected) != len(items):
                raise ValueError("Selected lines no longer belong to this product")
            if name:
                destination = uuid4().hex
                category = await conn.scalar(
                    sa.select(s.canonical.c.category).where(s.canonical.c.id == source)
                )
                await put(conn, s.canonical, destination, name=name, category=category)
            assignments = [("item", item, destination) for item in sorted(items)]
            if future:
                products = {row["product"] for row in selected}
                if None in products:
                    raise ValueError("A selected line has no retailer product")
                conflicts = await conn.scalar(
                    sa.select(s.items.c.id)
                    .select_from(line_source())
                    .where(
                        s.items.c.product.in_(products),
                        sa.or_(s.canonical.c.id.is_(None), s.canonical.c.id != source),
                    )
                    .limit(1)
                )
                if conflicts:
                    raise ValueError("A retailer code also belongs to another mapping")
                selected = await rows(
                    conn,
                    self._split_lines(source).where(s.items.c.product.in_(products)),
                )
                overrides = await conn.scalars(
                    sa.select(s.assignments.c.target)
                    .join(s.items, s.items.c.id == s.assignments.c.target)
                    .where(
                        s.assignments.c.scope == "item",
                        s.assignments.c.canonical == source,
                        s.items.c.product.in_(products),
                    )
                    .order_by(s.assignments.c.target)
                )
                assignments = [("item", item, destination) for item in overrides]
                assignments.extend(
                    ("retailer_product", product, destination)
                    for product in sorted(products)
                )
            impact = {}
            for row in selected:
                totals = impact.setdefault(
                    row["currency"] or "", {"amount": 0, "unknown": 0}
                )
                if row["charge"] is None:
                    totals["unknown"] += 1
                else:
                    totals["amount"] += row["charge"]
            changes = await self._assign(conn, assignments)
            operation = uuid4().hex
            record = {
                "operation": operation,
                "source": source,
                "destination": destination,
                "lines": len(selected),
                "impact": impact,
                "stamp": stamp(),
                "changes": changes,
            }
            await put(conn, s.product_splits, operation, changes=dump(record))
            return {key: value for key, value in record.items() if key != "changes"}

    async def undo_split(self, operation):
        async with self.db.transaction() as conn:
            changes = await conn.scalar(
                sa.select(s.product_splits.c.changes).where(
                    s.product_splits.c.id == operation
                )
            )
            if not changes:
                raise ValueError("Unknown split")
            record = json.loads(changes)
            if isinstance(record, list):
                record = {"changes": record}
            if record.get("undone"):
                raise ValueError("This split has already been undone")
            for change in reversed(record["changes"]):
                await self._undo(conn, change)
            await put(
                conn,
                s.product_splits,
                operation,
                changes=dump({**record, "undone": True}),
            )

    async def split_history(self):
        operations = await self.db.list_rows(s.product_splits)
        history = [json.loads(row["changes"]) for row in operations]
        return sorted(
            (
                {key: value for key, value in row.items() if key != "changes"}
                for row in history
                if isinstance(row, dict)
            ),
            key=lambda row: row.get("stamp", ""),
            reverse=True,
        )[:25]

    async def merge_category(self, source, destination):
        if source == destination:
            raise ValueError("Select distinct categories")
        async with self.db.transaction() as conn:
            keys = await conn.scalars(
                sa.select(s.categories.c.id).where(
                    s.categories.c.id.in_((source, destination))
                )
            )
            if len(keys.all()) != 2:
                raise ValueError("Unknown category")
            tree = descendants(source)
            if await conn.scalar(sa.select(tree.c.id).where(tree.c.id == destination)):
                raise ValueError("Choose a destination outside the source subtree")
            await conn.execute(
                s.canonical.update()
                .where(s.canonical.c.category == source)
                .values(category=destination)
            )
            await conn.execute(
                s.category_options.update()
                .where(s.category_options.c.parent == source)
                .values(parent=destination)
            )
            await put(conn, s.category_options, source, archived=True)

    async def merge_product(self, source, destination):
        if source == destination:
            raise ValueError("Select distinct products")
        async with self.db.transaction() as conn:
            for key in (source, destination):
                if not await conn.scalar(
                    sa.select(s.canonical.c.id).where(s.canonical.c.id == key)
                ):
                    raise ValueError("Unknown product")
            mappings = await conn.scalars(
                sa.select(s.assignments.c.id).where(s.assignments.c.canonical == source)
            )
            for key in mappings:
                await put(conn, s.assignments, key, canonical=destination)
                await put(
                    conn,
                    s.mapping_log,
                    uuid4().hex,
                    assignment=key,
                    previous=source,
                    current=destination,
                    stamp=stamp(),
                )

    async def effective_rule(self, item, purpose):
        async with self.db.transaction() as conn:
            rule_id = await conn.scalar(
                sa.select(winning_rule(purpose, "id"))
                .select_from(line_source())
                .where(s.items.c.id == item)
            )
            if rule_id:
                rule = await rows(conn, s.rules.select().where(s.rules.c.id == rule_id))
                return rule[0]
            return {"purpose": purpose, "included": True, "scope": "default"}

    async def rule(self, scope, target, purpose, enabled):
        async with self.db.transaction() as conn:
            key = uid(scope, target, purpose)
            if enabled is None:
                await conn.execute(s.rules.delete().where(s.rules.c.id == key))
            else:
                await put(
                    conn,
                    s.rules,
                    key,
                    scope=scope,
                    target=target,
                    purpose=purpose,
                    included=enabled,
                )
