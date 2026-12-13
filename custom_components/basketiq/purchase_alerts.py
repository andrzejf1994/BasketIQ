"""Incremental receipt alerts using comparable historical observations."""

from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
from statistics import median

import sqlalchemy as sa

from .database import schema as s
from .database.catalog import included, line_source
from .database.finance import rational
from .database.purchases import Purchases, recurrence
from .database.store import uid


async def purchase_alerts(db, receipt, settings):
    day_text = (receipt.get("purchased") or "")[:10]
    try:
        day = date.fromisoformat(day_text)
    except ValueError:
        return
    account = receipt["account"]
    payload = {"account": account, "external": receipt["external"]}
    end = (day - timedelta(days=1)).isoformat()
    start = (day - timedelta(days=180)).isoformat()
    thresholds = settings.get("thresholds", {})
    async with db.transaction() as conn:
        old_totals = (
            await conn.scalars(
                sa.select(s.receipts.c.total)
                .select_from(line_source())
                .where(
                    s.receipts.c.account == account,
                    s.receipts.c.currency == receipt["currency"],
                    s.receipts.c.purchased >= start,
                    s.receipts.c.purchased < day_text,
                    s.receipts.c.total > 0,
                    included("notifications"),
                )
                .group_by(s.receipts.c.id, s.receipts.c.total)
            )
        ).all()
    if len(old_totals) >= 5 and receipt["total"] is not None:
        baseline = median(map(Fraction, old_totals))
        if receipt["total"] * 100 >= baseline * (100 + thresholds.get("spending", 100)):
            yield (
                "unusual_spending",
                receipt["id"],
                {**payload, "baseline": rational(baseline)},
            )

    purchases = Purchases(db)
    current = [
        (row, quantity, unit)
        async for row, quantity, unit in purchases.observations(
            {"account": account, "start": day_text, "end": day_text}, "notifications"
        )
        if row["receipt"] == receipt["id"]
    ]
    history = defaultdict(list)
    groups = defaultdict(lambda: defaultdict(Fraction))
    async for row, quantity, unit in purchases.observations(
        {"start": start, "end": end}, "notifications"
    ):
        if (
            row["account"] == account
            and row["product"]
            and row["amount"] is not None
            and row["amount"] > 0
        ):
            history[(row["product"], row["currency"], unit)].append(
                Fraction(row["amount"]) / quantity
            )
        if row["equivalent"]:
            groups[row["equivalent"], unit][
                date.fromisoformat(row["purchased"][:10])
            ] += quantity
    for row, quantity, unit in current:
        previous = history[row["product"], row["currency"], unit]
        if previous and row["amount"] is not None and row["amount"] >= 0:
            change = 100 * (Fraction(row["amount"]) / quantity / previous[0] - 1)
            limit = thresholds.get("price", 20)
            if abs(change) >= limit:
                kind = "price_increase" if change > 0 else "price_decrease"
                yield (
                    kind,
                    uid(receipt["id"], row["product"], unit),
                    {
                        **payload,
                        "product": row["product"],
                        "change": rational(change),
                    },
                )
        days = groups[row["equivalent"], unit]
        if len(days) >= 3:
            model = recurrence(days, day)
            expected = date.fromisoformat(model["next_purchase"])
            if model["status"] == "not_due" and expected - day >= timedelta(
                days=thresholds.get("repeat_days", 4)
            ):
                yield (
                    "premature_repeat",
                    uid(receipt["id"], row["equivalent"], unit),
                    {
                        **payload,
                        "group": row["equivalent"],
                        "expected": expected.isoformat(),
                    },
                )
