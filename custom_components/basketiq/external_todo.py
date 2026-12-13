"""Reconcile native To-do writes with a durable, provider-visible marker."""

import asyncio
from fractions import Fraction

import sqlalchemy as sa
from homeassistant.components.todo import TodoListEntityFeature as Feature

from .database import schema as s
from .database.store import put, rows, stamp

REQUIRED = Feature.CREATE_TODO_ITEM | Feature.SET_DESCRIPTION_ON_ITEM


def destinations(hass, home):
    owned = getattr(home.shopping_list, "entity_id", None)
    return [
        {
            "id": state.entity_id,
            "name": state.name,
            "supported": int(state.attributes.get("supported_features", 0)) & REQUIRED
            == REQUIRED,
        }
        for state in hass.states.async_all("todo")
        if state.entity_id != owned and state.state not in ("unknown", "unavailable")
    ]


async def native(hass, entity, action, data=None):
    async with asyncio.timeout(30):
        return await hass.services.async_call(
            "todo",
            action,
            data or {},
            target={"entity_id": entity},
            blocking=True,
            return_response=action == "get_items",
        )


async def items(hass, entity):
    result = await native(hass, entity, "get_items")
    entries = result[entity]["items"]
    keys = [entry.get("uid") for entry in entries]
    if any(not isinstance(key, str) or not key for key in keys) or len(
        set(keys)
    ) != len(keys):
        raise ValueError("To-do provider does not expose unique item identifiers")
    return entries


def marker(key):
    return f"[BasketIQ:{key}]"


async def route(conn, settings, group):
    products = await rows(
        conn,
        sa.select(s.canonical.c.id, s.canonical.c.category).where(
            s.canonical.c.equivalent == group
        ),
    )
    fallback = settings.get("default", "owned")
    choices = {
        settings.get("product", {}).get(product["id"])
        or settings.get("category", {}).get(product["category"])
        or fallback
        for product in products
    }
    return choices.pop() if len(choices) == 1 else fallback


async def add(
    hass,
    home,
    key,
    today,
    *,
    destination=None,
    name=None,
    quantity=None,
    automatic=False,
):
    """Return false if the suggestion should continue through the owned workflow."""
    from .database.shopping import Shopping

    db = home.db
    async with db.transaction() as conn:
        (record,) = await rows(
            conn, s.suggestions.select().where(s.suggestions.c.id == key)
        )
        links = await rows(
            conn, s.external_todo.select().where(s.external_todo.c.id == key)
        )
        link = links[0] if links else None
        entity = (
            link["entity"]
            if link
            else destination
            or await route(
                conn,
                home.entry.options.get("todo_destinations", {}),
                record["equivalent"],
            )
        )
    if record["status"] in ("added", "purchased"):
        if link:
            return True
        return False
    if record["status"] not in ("pending", "accepted", "snoozed") or (
        record["status"] == "snoozed" and record["snooze"] > today
    ):
        raise ValueError("Suggestion is closed or snoozed")
    if link is None:
        async with db.transaction() as conn:
            if (
                automatic
                and entity != "owned"
                and await conn.scalar(
                    sa.select(s.external_todo.c.id)
                    .where(
                        s.external_todo.c.entity == entity,
                        s.external_todo.c.status == "attempted",
                    )
                    .limit(1)
                )
            ):
                raise ValueError("An external write is awaiting provider confirmation")
            group = s.suggestions.c.equivalent == record["equivalent"]
            unit = s.suggestions.c.unit == record["unit"]
            others = await rows(
                conn,
                sa.select(s.external_todo)
                .join(s.suggestions, s.suggestions.c.id == s.external_todo.c.suggestion)
                .where(group, unit, s.external_todo.c.status != "completed"),
            )
            owned = await conn.scalar(
                sa.select(s.todo_items.c.id)
                .join(s.suggestions, s.suggestions.c.todo_id == s.todo_items.c.id)
                .where(group, unit, s.todo_items.c.status == "needs_action")
                .limit(1)
            )
        if owned and entity != "owned":
            raise ValueError("An open BasketIQ item already covers this group")
        for other in others:
            if other["status"] == "attempted":
                raise ValueError("An earlier To-do write is awaiting confirmation")
            current = await items(hass, other["entity"])
            if any(
                row["uid"] == other["item_uid"] and row["status"] == "needs_action"
                for row in current
            ):
                raise ValueError("An open external item already covers this group")
            async with db.transaction() as conn:
                await put(conn, s.external_todo, other["id"], status="completed")
                await put(conn, s.suggestions, other["suggestion"], status="closed")
    if entity == "owned":
        return False
    if not any(
        row["id"] == entity and row["supported"] for row in destinations(hass, home)
    ):
        raise ValueError("To-do provider must support item creation and descriptions")
    existing = await items(hass, entity)
    match = [
        row
        for row in existing
        if marker(key) in (row.get("description") or "").splitlines()
    ]
    if link is None:
        if match:
            raise ValueError("Unexpected BasketIQ To-do marker")
        await Shopping(db).feedback(
            [key], "accepted", today, name=name, quantity=quantity
        )
        async with db.transaction() as conn:
            await put(
                conn,
                s.external_todo,
                key,
                suggestion=key,
                entity=entity,
                status="attempted",
                created=stamp(),
            )
        await native(
            hass,
            entity,
            "add_item",
            {
                "item": name or record["name"],
                "description": f"{quantity or record['quantity']} {record['unit']}\n{marker(key)}",
            },
        )
        match = [
            row
            for row in await items(hass, entity)
            if marker(key) in (row.get("description") or "").splitlines()
        ]
    if len(match) != 1:
        raise ValueError(
            "External write unconfirmed. Check the destination before retrying."
        )
    async with db.transaction() as conn:
        await put(conn, s.external_todo, key, item_uid=match[0]["uid"], status="linked")
        await put(conn, s.suggestions, key, status="added")
    return True


async def complete(hass, candidate, remaining):
    entity, uid = candidate["entity"], candidate["item_uid"]
    state = hass.states.get(entity)
    if (
        not state
        or not int(state.attributes.get("supported_features", 0))
        & Feature.UPDATE_TODO_ITEM
    ):
        return False
    current = await items(hass, entity)
    matches = [
        row
        for row in current
        if row["uid"] == uid
        and marker(candidate["id"]) in (row.get("description") or "").splitlines()
    ]
    if len(matches) != 1 or any(
        row["summary"] == uid and row["uid"] != uid for row in current
    ):
        return False
    if matches[0]["status"] == "completed":
        return not remaining
    if remaining:
        old = matches[0].get("description", "").splitlines()
        unit = candidate["unit"]
        if (
            len(old) != 2
            or old[1] != marker(candidate["id"])
            or not old[0].endswith(f" {unit}")
            or not int(state.attributes.get("supported_features", 0))
            & Feature.SET_DESCRIPTION_ON_ITEM
        ):
            return False
        try:
            previous = Fraction(old[0].removesuffix(f" {unit}"))
        except ValueError, ZeroDivisionError:
            return False
        if remaining < previous:
            await native(
                hass,
                entity,
                "update_item",
                {
                    "item": uid,
                    "description": f"{remaining} {unit}\n{old[1]}",
                },
            )
        return False
    await native(hass, entity, "update_item", {"item": uid, "status": "completed"})
    return any(
        row["uid"] == uid and row["status"] == "completed"
        for row in await items(hass, entity)
    )
