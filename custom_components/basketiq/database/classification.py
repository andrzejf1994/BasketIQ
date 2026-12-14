"""Retailer name targets for catalog assignments and local classification."""

import asyncio
import json
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from uuid import uuid4
from zipfile import ZipFile

import sqlalchemy as sa

from . import schema as s
from .catalog import Catalog, default_categories, descendants, line_source
from .store import dump, put, rows, uid

ALIASES = {"lidl": "lidl_plus", "zappka": "zabka"}
EXPECTED = {
    "lidl_plus": 3127,
    "kaufland": 729,
    "rossmann": 524,
    "biedronka": 186,
    "zabka": 156,
}
RETAILERS = set(EXPECTED) | {"action", "dm", "manual"}
SEED = "seed-v1"


def normalize(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def target(retailer, name):
    retailer = ALIASES.get(retailer, retailer)
    label = normalize(name)
    if retailer not in RETAILERS or not 1 <= len(label) <= 191:
        raise ValueError("Invalid name target")
    return dict(
        id=uid(retailer, label),
        retailer=retailer,
        label=label,
        digest=uid(label),
        prefix=uid(label[:3]),
    )


def read_package(path):
    with ZipFile(path) as archive:

        def read(name, key):
            if archive.getinfo(name).file_size > 10_000_000:
                raise ValueError("Oversized package")
            doc = json.loads(archive.read(name))
            if doc["schema_version"] != 1:
                raise ValueError("Unknown schema")
            return doc[key]

        nodes = read("categories.json", "categories")
        mappings = read("product_mappings.json", "mappings")
        conflicts = read("mapping_conflicts.json", "conflicts")
    ids = {node["id"]: node for node in nodes}
    leaves = set(ids) - {n["parent_id"] for n in nodes}
    if (len(ids), len(nodes), len(leaves), len(mappings), len(conflicts)) != (
        324,
        324,
        222,
        4722,
        51,
    ):
        raise ValueError("Unexpected seed counts")
    for key, node in ids.items():
        parent = node["parent_id"]
        level = ids[parent]["level"] + 1 if parent is not None else 1
        if (
            not key
            or level > 4
            or node["level"] != level
            or node["is_leaf"] != (key in leaves)
            or not 1 <= len(node["name"].strip()) <= 191
        ):
            raise ValueError("Invalid hierarchy")
    names = {}
    counts = Counter()
    for group, ambiguous in ((mappings, False), (conflicts, True)):
        for row in group:
            data = target(row["vendor_code"], row["normalized_name"])
            if (
                data["id"] in names
                or not row["raw_names"]
                or {normalize(n) for n in row["raw_names"]} != {data["label"]}
                or data["label"] != row["normalized_name"]
            ):
                raise ValueError("Duplicate or invalid name")
            choices = (
                {c["category_id"]: c["occurrences"] for c in row["candidates"]}
                if ambiguous
                else {row["category_id"]: row["occurrences"]}
            )
            if (
                not choices.keys() <= leaves
                or any(type(n) is not int or n <= 0 for n in choices.values())
                or sum(choices.values()) != row["occurrences"]
                or ambiguous
                and len(choices) < 2
            ):
                raise ValueError("Invalid classification")
            if not ambiguous:
                counts[data["retailer"]] += 1
            names[data["id"]] = (data, choices)
    if counts != EXPECTED:
        raise ValueError("Unexpected retailer counts")
    return nodes, names


async def state(conn, key):
    return json.loads(
        await conn.scalar(
            sa.select(s.catalog_state.c.payload).where(s.catalog_state.c.id == key)
        )
        or "{}"
    )


async def initialize(db, path, protected=()):
    async with db.transaction() as conn:
        if result := await state(conn, SEED):
            return result
        if not await asyncio.to_thread(path.is_file):
            return {}
        nodes, names = await asyncio.to_thread(read_package, path)
        categories = {n["id"]: uid("category", n["id"]) for n in nodes}
        existing = set(await conn.scalars(sa.select(s.categories.c.id)))
        new = [n for n in nodes if categories[n["id"]] not in existing]
        if new:
            await conn.execute(
                s.categories.insert(),
                [dict(id=categories[n["id"]], name=n["name"]) for n in new],
            )
            await conn.execute(
                s.category_options.insert(),
                [
                    dict(
                        id=categories[n["id"]],
                        parent=categories.get(n["parent_id"]),
                        archived=False,
                    )
                    for n in new
                ],
            )
            await conn.execute(
                s.category_labels.insert(),
                [
                    dict(
                        id=categories[n["id"]],
                        source_id=n["id"],
                        english=n.get("name_en"),
                    )
                    for n in new
                ],
            )
        defaults = default_categories()
        # Remove only unused, unedited generated leaves, then their empty parents.
        removed = 0
        for key, (name, parent) in reversed(list(defaults.items())):
            expected = [s.category_options.c.parent == parent]
            if key in ("beverages", "laundry"):
                expected.append(
                    s.category_options.c.parent
                    == ("food" if key == "beverages" else "cleaning")
                )
            if (
                key in existing
                and key not in protected
                and await conn.scalar(
                    sa.select(s.categories.c.id)
                    .join(
                        s.category_options, s.category_options.c.id == s.categories.c.id
                    )
                    .where(
                        s.categories.c.id == key,
                        s.categories.c.name == name,
                        sa.or_(*expected),
                        s.category_options.c.archived.is_(False),
                    )
                )
            ):
                if await remove_category(conn, key, strict=False):
                    removed += 1
        known = set(await conn.scalars(sa.select(s.names.c.id)))
        records = []
        products = []
        links = []
        for key, (data, choices) in names.items():
            if key in known:
                continue
            ambiguous = len(choices) > 1
            records.append(
                dict(
                    **data,
                    candidates=dump({categories[k]: v for k, v in choices.items()})
                    if ambiguous
                    else None,
                )
            )
            if not ambiguous:
                category = categories[next(iter(choices))]
                product = uid("name-product", key, category)
                products.append(dict(id=product, name=data["label"], category=category))
                links.append(
                    dict(
                        id=uid("name", key), scope="name", target=key, canonical=product
                    )
                )
        for table, batch in (
            (s.names, records),
            (s.canonical, products),
            (s.assignments, links),
        ):
            for i in range(0, len(batch), 250):
                await conn.execute(table.insert(), batch[i : i + 250])
        result = dict(
            categories=len(new),
            mappings=len(links),
            conflicts=len(records) - len(links),
            preserved=len(known),
            skipped=len(names) - len(records),
            legacy_categories=len(existing) - removed,
            previous_assignments=await conn.scalar(
                sa.select(sa.func.count()).select_from(s.assignments)
            )
            - len(links),
        )
        await put(conn, s.catalog_state, SEED, payload=dump(result))
        return result


async def remove_category(conn, key, strict=True):
    for table, column in (
        (s.category_options, "parent"),
        (s.canonical, "category"),
        (s.coupon_targets, "target"),
        (s.budgets, "target"),
        (s.rules, "target"),
    ):
        if await conn.scalar(
            sa.select(table.c.id).where(table.c[column] == key).limit(1)
        ):
            if strict:
                raise ValueError("Category in use")
            return False
    if await conn.scalar(
        sa.select(s.names.c.id)
        .where(s.names.c.candidates.contains('"' + key + '"'))
        .limit(1)
    ):
        if strict:
            raise ValueError("Category has review candidates")
        return False
    for table in (s.category_labels, s.category_options, s.categories):
        await conn.execute(table.delete().where(table.c.id == key))
    return True


def named_query():
    return sa.select(
        s.names, s.assignments.c.canonical, s.canonical.c.category
    ).select_from(
        s.names.outerjoin(
            s.assignments,
            sa.and_(
                s.assignments.c.scope == "name", s.assignments.c.target == s.names.c.id
            ),
        ).outerjoin(s.canonical, s.canonical.c.id == s.assignments.c.canonical)
    )


async def decide(conn, retailer, name):
    if (
        not name
        or not normalize(name)
        or len(normalize(name)) > 191
        or retailer not in RETAILERS
    ):
        return "skipped", None
    key = target(retailer, name)
    matches = await rows(conn, named_query().where(s.names.c.digest == key["digest"]))
    method, selected = exact(matches, key)
    if (
        method == "unrecognized"
        and not any(m["id"] == key["id"] for m in matches)
        and await similar(conn, key)
    ):
        return "suggestions", None
    return method, selected


def exact(matches, key):
    for match in matches:
        if match["id"] == key["id"]:
            if match["canonical"]:
                return "same", key["id"]
            if match["candidates"]:
                return "conflicts", None
            return "unrecognized", None
    active = [r for r in matches if r["category"]]
    if (
        active
        and len({r["category"] for r in active}) == 1
        and not any(r["candidates"] and not r["canonical"] for r in matches)
    ):
        return "cross", active[0]["id"]
    if active:
        return "suggestions", None
    return "unrecognized", None


async def similar(conn, key):
    candidates = await rows(
        conn,
        named_query()
        .where(
            s.names.c.prefix == key["prefix"], s.assignments.c.canonical.is_not(None)
        )
        .order_by(s.names.c.id)
        .limit(60),
    )

    def rank():
        scores = []
        for row in candidates:
            left, right = key["label"], row["label"]
            score = SequenceMatcher(None, left, right).ratio()
            if re.findall(r"\d+", left) != re.findall(r"\d+", right):
                score *= 0.65
            if score >= 0.65:
                scores.append((score, row))
        return [r for _, r in sorted(scores, key=lambda pair: -pair[0])[:5]]

    return await asyncio.to_thread(rank) if candidates else []


async def classify_lines(conn, ids):
    results = Counter()
    records = await rows(
        conn,
        sa.select(
            s.items.c.id,
            s.items.c.name,
            s.accounts.c.retailer,
            s.canonical.c.id.label("assigned"),
            s.classified.c.target,
        )
        .select_from(line_source(manual_only=True))
        .where(s.items.c.id.in_(ids)),
    )
    for row in records:
        key = row["id"]
        if row["assigned"]:
            results["manual"] += 1
            continue
        method, selected = await decide(conn, row["retailer"], row["name"])
        if method != "skipped":
            await put(
                conn,
                s.classified,
                key,
                target=selected,
                method=method,
                digest=uid(normalize(row["name"])),
                retailer=row["retailer"],
            )
        elif row["target"]:
            await conn.execute(s.classified.delete().where(s.classified.c.id == key))
        results[method] += 1
    return results


async def refresh_name(conn, key):
    """Update previously evaluated items, including cross-retailer disagreements."""
    digest = await conn.scalar(sa.select(s.names.c.digest).where(s.names.c.id == key))
    matches = await rows(conn, named_query().where(s.names.c.digest == digest))
    for retailer in await conn.scalars(
        sa.select(s.classified.c.retailer)
        .where(s.classified.c.digest == digest)
        .distinct()
    ):
        method, selected = exact(matches, target(retailer, matches[0]["label"]))
        await conn.execute(
            s.classified.update()
            .where(s.classified.c.digest == digest, s.classified.c.retailer == retailer)
            .values(target=selected, method=method)
        )


async def change(db, retailer, name, category):
    data = target(retailer, name)
    key = data.pop("id")
    async with db.transaction() as conn:
        await put(conn, s.names, key, **data)
        product = None
        if category:
            if not await conn.scalar(
                sa.select(s.categories.c.id).where(s.categories.c.id == category)
            ):
                raise ValueError("Unknown category")
            product = uuid4().hex
            await put(conn, s.canonical, product, name=name[:191], category=category)
        changed = await Catalog(db)._assign(conn, [("name", key, product)])
        await refresh_name(conn, key)
        return changed


async def search(db, filters, limit, offset):
    query = named_query().where(
        sa.or_(
            s.assignments.c.canonical.is_not(None), s.names.c.candidates.is_not(None)
        )
    )
    if filters.get("conflicts"):
        query = query.where(
            s.names.c.candidates.is_not(None), s.assignments.c.canonical.is_(None)
        )
    if retailer := filters.get("retailer"):
        query = query.where(s.names.c.retailer == retailer)
    if category := filters.get("category"):
        query = query.where(
            s.canonical.c.category.in_(sa.select(descendants(category).c.id))
        )
    if text := filters.get("search"):
        query = query.where(s.names.c.label.contains(normalize(text), autoescape=True))
    async with db.transaction() as conn:
        records = await rows(
            conn,
            query.order_by(s.names.c.label, s.names.c.id).offset(offset).limit(limit),
        )
        for row in records:
            row["candidates"] = (
                json.loads(row["candidates"])
                if row["candidates"] and not row["canonical"]
                else {}
            )
        return dict(
            records=records,
            progress=await state(conn, "history"),
            migration=await state(conn, SEED),
        )


async def review(conn, item):
    record = (
        await conn.execute(
            sa.select(s.accounts.c.retailer, s.items.c.name, s.canonical.c.id)
            .select_from(line_source(manual_only=True))
            .where(s.items.c.id == item)
        )
    ).first()
    if not record:
        return {}
    retailer, name, assigned = record
    if assigned:
        return {"method": "manual", "product": assigned}
    method, key = await decide(conn, retailer, name)
    result = {"method": method, "retailer": retailer, "name": name}
    if method == "skipped":
        return result
    data = target(retailer, name)
    if key:
        result["category"] = await conn.scalar(
            sa.select(s.canonical.c.category)
            .join(s.assignments, s.assignments.c.canonical == s.canonical.c.id)
            .where(s.assignments.c.scope == "name", s.assignments.c.target == key)
        )
    if method == "conflicts":
        result["candidates"] = json.loads(
            await conn.scalar(
                sa.select(s.names.c.candidates).where(s.names.c.id == data["id"])
            )
        )
    elif method == "suggestions":
        matches = await rows(
            conn,
            named_query().where(
                s.names.c.digest == data["digest"],
                s.assignments.c.canonical.is_not(None),
            ),
        )
        result["suggestions"] = list(
            dict.fromkeys(r["category"] for r in matches or await similar(conn, data))
        )
    return result


async def run_history(db):
    try:
        await reclassify(db)
    except Exception:
        async with db.transaction() as conn:
            progress = await state(conn, "history")
            progress.update(status="failed", errors=progress.get("errors", 0) + 1)
            await put(conn, s.catalog_state, "history", payload=dump(progress))


async def reclassify(db, *, restart=False):
    async with db.transaction() as conn:
        progress = await state(conn, "history")
        if restart or not progress or progress.get("status") == "success":
            progress = dict.fromkeys(
                (
                    "processed",
                    "same",
                    "cross",
                    "other",
                    "suggestions",
                    "unrecognized",
                    "manual",
                    "conflicts",
                    "errors",
                    "skipped",
                ),
                0,
            )
            progress["cursor"] = ""
        progress["status"] = "running"
        await put(conn, s.catalog_state, "history", payload=dump(progress))
    while True:
        async with db.transaction() as conn:
            ids = list(
                await conn.scalars(
                    sa.select(s.items.c.id)
                    .where(s.items.c.id > progress["cursor"])
                    .order_by(s.items.c.id)
                    .limit(50)
                )
            )
            if not ids:
                progress["status"] = "success"
            else:
                counts = await classify_lines(conn, ids)
                for key, count in counts.items():
                    progress[key] += count
                progress["processed"] += len(ids)
                progress["cursor"] = ids[-1]
            await put(conn, s.catalog_state, "history", payload=dump(progress))
        if not ids:
            return progress
        await asyncio.sleep(0.01)
