"""Portable queries and source-preserving catalog operations."""

from datetime import date, timedelta
from typing import TypedDict
from uuid import uuid4

import sqlalchemy as sa

from . import schema as s
from .store import put, rows, stamp, uid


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


def line_source():
    item_map = s.assignments.alias("item_map")
    retailer_map = s.assignments.alias("retailer_map")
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
        .outerjoin(
            s.canonical,
            s.canonical.c.id
            == sa.func.coalesce(
                item_map.c.canonical, retailer_map.c.canonical, global_map.c.canonical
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
        .order_by(
            sa.case(*((match, priority) for priority, match in enumerate(matches)))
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
    if search := filters.get("search"):
        yield sa.func.lower(s.items.c.name).contains(search.lower(), autoescape=True)


LINE_FILTERS = frozenset(("category", "product", "equivalent", "search"))


class Catalog:
    def __init__(self, db):
        self.db = db

    async def seed_categories(self):
        defaults = {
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
        async with self.db.transaction() as conn:
            if await conn.scalar(sa.select(s.categories.c.id).limit(1)):
                return
            for key, (name, parent) in defaults.items():
                await put(conn, s.categories, key, name=name)
                await put(conn, s.category_options, key, parent=parent, archived=False)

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

    async def products(self, filters: Filters, limit: int, offset: int, unmapped: bool):
        columns = (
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
            )
            .select_from(line_source())
            .where(*receipt_conditions(filters), *line_conditions(filters))
        )
        if unmapped:
            query = query.where(s.canonical.c.id.is_(None))
        async with self.db.transaction() as conn:
            return await rows(
                conn,
                query.group_by(*columns).order_by(*columns).limit(limit).offset(offset),
            )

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
                    )
                    .select_from(
                        s.categories.outerjoin(
                            s.category_options,
                            s.categories.c.id == s.category_options.c.id,
                        )
                    )
                    .order_by(s.categories.c.name),
                ),
                "groups": await rows(conn, s.groups.select().order_by(s.groups.c.name)),
                "products": await rows(
                    conn, s.canonical.select().order_by(s.canonical.c.name).limit(500)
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
                    seen.add(ancestor)
                    ancestor = await conn.scalar(
                        sa.select(s.category_options.c.parent).where(
                            s.category_options.c.id == ancestor
                        )
                    )
            values = {"name": name}
            if kind == "product":
                values.update(category=category, equivalent=equivalent)
            await put(conn, table, key, **values)
            if kind == "category":
                await put(
                    conn, s.category_options, key, parent=parent, archived=archived
                )
        return key

    async def assign(self, assignments):
        async with self.db.transaction() as conn:
            for scope, target, canonical in assignments:
                resource, column = {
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
                    sa.select(s.assignments.c.canonical).where(
                        s.assignments.c.id == key
                    )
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
                await put(
                    conn,
                    s.mapping_log,
                    uuid4().hex,
                    assignment=key,
                    previous=previous,
                    current=canonical,
                    stamp=stamp(),
                )

    async def undo(self, change):
        async with self.db.transaction() as conn:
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
            await put(
                conn,
                s.mapping_log,
                uuid4().hex,
                assignment=key,
                previous=record["current"],
                current=record["previous"],
                stamp=stamp(),
            )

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
