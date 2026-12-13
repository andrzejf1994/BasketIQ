"""Persistent suggestions and atomic linkage to the BasketIQ To-do list."""

from fractions import Fraction
from uuid import uuid4

import sqlalchemy as sa

from . import schema as s
from .purchases import Purchases
from .store import put, rows, stamp, uid


class Shopping:
    def __init__(self, db):
        self.db = db

    async def generate(self, today):
        predictions = await Purchases(self.db).predictions(
            today,
            {"start": today.replace(year=today.year - 3, month=1, day=1).isoformat()},
        )
        due = {
            uid(
                prediction["group"], prediction["unit"], prediction["last_purchase"]
            ): prediction
            for prediction in predictions
            if prediction["status"] in ("due_soon", "due", "overdue")
        }
        async with self.db.transaction() as conn:
            outstanding = await rows(
                conn, sa.select(s.suggestions.c.id, s.suggestions.c.status)
            )
            for row in outstanding:
                if row["id"] not in due and row["status"] in (
                    "pending",
                    "accepted",
                    "snoozed",
                ):
                    attempted = await conn.scalar(
                        sa.select(s.external_todo.c.id).where(
                            s.external_todo.c.id == row["id"]
                        )
                    )
                    if not attempted:
                        await put(conn, s.suggestions, row["id"], status="expired")
            existing = {row["id"]: row["status"] for row in outstanding}
            for key, prediction in due.items():
                if key in existing and existing[key] not in ("pending", "expired"):
                    continue
                for field in ("suggested_quantity", "confidence"):
                    ratio = prediction[field]
                    prediction[field] = str(
                        Fraction(ratio["numerator"], ratio["denominator"])
                    )
                await put(
                    conn,
                    s.suggestions,
                    key,
                    equivalent=prediction["group"],
                    unit=prediction["unit"],
                    last_purchase=prediction["last_purchase"],
                    predicted=prediction["next_purchase"],
                    status="pending",
                    name=prediction["name"],
                    quantity=prediction["suggested_quantity"],
                    confidence=prediction["confidence"],
                )

    async def feedback(
        self, keys, status, today, name=None, quantity=None, snooze=None
    ):
        if quantity is not None and not 0 < Fraction(quantity) <= 1_000_000:
            raise ValueError("Invalid quantity")
        if status == "snoozed" and (not snooze or snooze <= today):
            raise ValueError("Choose a future snooze date")
        async with self.db.transaction() as conn:
            for key in keys:
                matches = await rows(
                    conn, s.suggestions.select().where(s.suggestions.c.id == key)
                )
                if not matches:
                    raise ValueError("Unknown suggestion")
                record = matches[0]
                if record["status"] == "added" and status == "added":
                    continue
                if record["status"] not in ("pending", "accepted", "snoozed"):
                    raise ValueError("Suggestion is closed")
                if (
                    status == "added"
                    and record["status"] == "snoozed"
                    and record["snooze"] > today
                ):
                    raise ValueError("Suggestion is snoozed")
                values = {
                    "status": status,
                    "snooze": snooze if status == "snoozed" else None,
                }
                if name is not None:
                    values["name"] = name
                if quantity is not None:
                    values["quantity"] = quantity
                if status == "added":
                    other = s.suggestions.alias("other_suggestion")
                    linked = await conn.scalar(
                        sa.select(other.c.id)
                        .join(s.todo_items, s.todo_items.c.id == other.c.todo_id)
                        .where(
                            other.c.equivalent == record["equivalent"],
                            other.c.unit == record["unit"],
                            s.todo_items.c.status == "needs_action",
                        )
                        .limit(1)
                    )
                    if linked:
                        raise ValueError(
                            "An open To-do item already exists for this group"
                        )
                    item_id = uid("todo", key)
                    await put(
                        conn,
                        s.todo_items,
                        item_id,
                        name=name or record["name"],
                        description=f"{quantity or record['quantity']} {record['unit']}",
                        status="needs_action",
                        due=None,
                        created=stamp(),
                    )
                    values["todo_id"] = item_id
                await put(conn, s.suggestions, key, **values)

    async def complete_purchased(self, group, today, external_complete=None):
        """Close only linked items with enough compatible, post-addition purchases."""
        from datetime import UTC, datetime

        db = self.db
        async with db.transaction() as conn:
            candidates = await rows(
                conn,
                sa.select(s.suggestions, s.todo_items.c.created)
                .join(s.todo_items, s.todo_items.c.id == s.suggestions.c.todo_id)
                .where(
                    s.suggestions.c.equivalent == group,
                    s.suggestions.c.status == "added",
                    s.todo_items.c.status == "needs_action",
                )
                .order_by(s.todo_items.c.created),
            )
            if external_complete:
                candidates.extend(
                    await rows(
                        conn,
                        sa.select(
                            s.suggestions,
                            s.external_todo.c.created,
                            s.external_todo.c.entity,
                            s.external_todo.c.item_uid,
                        )
                        .join(
                            s.external_todo,
                            s.external_todo.c.suggestion == s.suggestions.c.id,
                        )
                        .where(
                            s.suggestions.c.equivalent == group,
                            s.suggestions.c.status == "added",
                            s.external_todo.c.status == "linked",
                        ),
                    )
                )
        candidates.sort(key=lambda row: row["created"])
        changed = False
        processed = set()
        for candidate in candidates:
            unit = candidate["unit"]
            if unit in processed:
                # Evidence goes to the earliest outstanding item for this group and unit.
                continue
            processed.add(unit)
            created = datetime.fromisoformat(candidate["created"])
            if created.tzinfo is None:
                continue
            amount = Fraction()
            async for record, quantity, observed_unit in Purchases(db).observations(
                {
                    "equivalent": group,
                    "start": created.date().isoformat(),
                    "end": today.isoformat(),
                },
                "todo",
            ):
                if observed_unit != unit:
                    continue
                try:
                    purchased = datetime.fromisoformat(record["purchased"])
                except ValueError:
                    continue
                if purchased.tzinfo is None:
                    if purchased.date() <= created.astimezone(UTC).date():
                        continue
                elif purchased <= created:
                    continue
                amount += quantity
            remaining = max(Fraction(), Fraction(candidate["quantity"]) - amount)
            if candidate.get("entity"):
                if await external_complete(candidate, remaining):
                    async with db.transaction() as conn:
                        await put(
                            conn, s.external_todo, candidate["id"], status="completed"
                        )
                        await put(
                            conn, s.suggestions, candidate["id"], status="purchased"
                        )
                continue
            if remaining:
                continue
            async with db.transaction() as conn:
                update = await conn.execute(
                    s.todo_items.update()
                    .where(
                        s.todo_items.c.id == candidate["todo_id"],
                        s.todo_items.c.status == "needs_action",
                    )
                    .values(status="completed")
                )
                if update.rowcount:
                    await put(conn, s.suggestions, candidate["id"], status="purchased")
                    changed = True
        return changed

    async def update_item(self, item, *, create=False):
        async with self.db.transaction() as conn:
            key = uuid4().hex if create else item.uid
            matches = await rows(
                conn, s.todo_items.select().where(s.todo_items.c.id == key)
            )
            if not create and not matches:
                raise ValueError("Unknown To-do item")
            changes = {
                field: getattr(item, field)
                for field in ("description",)
                if getattr(item, field) is not None
            }
            if item.summary is not None:
                changes["name"] = item.summary
            if item.status is not None:
                changes["status"] = item.status.value
            if item.due is not None:
                changes["due"] = item.due.isoformat()
            if create:
                changes.update(created=stamp(), status="needs_action")
            await put(conn, s.todo_items, key, **changes)
