"""Financial read models. Amounts are integer minor units by currency."""

from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

import sqlalchemy as sa

from . import schema as s
from .catalog import (
    LINE_FILTERS,
    Filters,
    included,
    line_conditions,
    line_source,
    receipt_conditions,
)
from .store import put, rows, uid


def median(values):
    midpoint = len(values) // 2
    if len(values) % 2:
        return Fraction(values[midpoint])
    return Fraction(values[midpoint - 1] + values[midpoint], 2)


def rational(value):
    """Serialize exact ratios without converting money to binary float."""
    return {"numerator": value.numerator, "denominator": value.denominator}


def signed_amount(*, allocated=True):
    value = sa.func.coalesce(s.items.c.net, s.items.c.total)
    signed = sa.case((s.items.c.refund.is_(True), -sa.func.abs(value)), else_=value)
    return (
        signed - sa.func.coalesce(s.line_discounts.c.amount, 0) if allocated else signed
    )


def signed_adjustment():
    amount = s.adjustments.c.amount
    return sa.case(
        (s.adjustments.c.kind == "discount", -sa.func.abs(amount)), else_=amount
    )


def receipt_cohort(filters, purpose=None):
    listing = s.receipts.alias("cohort_receipts")
    query = (
        sa.select(listing)
        .select_from(listing.join(s.accounts))
        .where(*receipt_conditions(filters, listing.c))
    )
    if LINE_FILTERS.intersection(filters):
        query = query.where(
            sa.select(s.items.c.id)
            .select_from(line_source())
            .where(s.items.c.receipt == listing.c.id, *line_conditions(filters))
            .correlate(listing)
            .exists()
        )
    if purpose:
        protected = (
            sa.select(s.items.c.id)
            .select_from(line_source())
            .where(s.items.c.receipt == listing.c.id, sa.not_(included(purpose)))
            .correlate(listing)
            .exists()
        )
        denied = (
            sa.select(s.rules.c.id)
            .where(
                s.rules.c.purpose == purpose,
                s.rules.c.included.is_(False),
                sa.or_(
                    sa.and_(
                        s.rules.c.scope == "receipt", s.rules.c.target == listing.c.id
                    ),
                    sa.and_(
                        s.rules.c.scope == "account",
                        s.rules.c.target == listing.c.account,
                    ),
                    sa.and_(
                        s.rules.c.scope == "retailer",
                        s.rules.c.target == s.accounts.c.retailer,
                    ),
                ),
            )
            .correlate(listing, s.accounts)
            .exists()
        )
        query = query.where(~protected, sa.or_(listing.c.complete.is_(True), ~denied))
    return query.subquery()


def period_totals(daily):
    result = {}
    for period in ("weekly", "monthly", "annual"):
        groups = defaultdict(
            lambda: {"actual_paid": None, "receipts": 0, "known_totals": 0}
        )
        for row in daily:
            try:
                day = date.fromisoformat(row["period"])
            except ValueError:
                continue
            label = {
                "weekly": (day - timedelta(days=day.weekday())).isoformat(),
                "monthly": day.strftime("%Y-%m"),
                "annual": str(day.year),
            }[period]
            data = groups[(row["currency"], label)]
            data["receipts"] += row["receipts"]
            data["known_totals"] += row["known_totals"]
            if row["actual_paid"] is not None:
                data["actual_paid"] = (data["actual_paid"] or 0) + int(
                    row["actual_paid"]
                )
        result[period] = [
            {"currency": currency, "period": label, **data}
            for (currency, label), data in groups.items()
        ][:100]
    return result


class Finance:
    def __init__(self, db):
        self.db = db

    async def summary(self, filters: Filters):
        cohort = receipt_cohort(filters)
        lines = line_source()
        value = signed_amount()
        allowed = included("spending")
        dimensions = {
            "category": s.canonical.c.category,
            "retailer": s.accounts.c.retailer,
            "member": s.accounts.c.member,
            "product": s.canonical.c.id,
        }
        currency = s.receipts.c.currency
        line_filter = (*receipt_conditions(filters), *line_conditions(filters))
        async with self.db.transaction() as conn:
            totals = await rows(
                conn,
                sa.select(
                    cohort.c.currency,
                    sa.func.count().label("receipts"),
                    sa.func.count(cohort.c.total).label("known_totals"),
                    sa.func.sum(cohort.c.total).label("actual_paid"),
                    sa.func.sum(cohort.c.savings).label("known_savings"),
                    sa.func.sum(
                        sa.case((cohort.c.complete.is_not(True), 1), else_=0)
                    ).label("incomplete"),
                ).group_by(cohort.c.currency),
            )
            for total in totals:
                known = total["known_totals"]
                if known:
                    query = (
                        sa.select(cohort.c.total)
                        .where(
                            cohort.c.currency.is_not_distinct_from(total["currency"]),
                            cohort.c.total.is_not(None),
                        )
                        .order_by(cohort.c.total)
                        .offset((known - 1) // 2)
                        .limit(2 - known % 2)
                    )
                    total["average_basket"] = rational(
                        Fraction(int(total["actual_paid"]), known)
                    )
                    total["median_basket"] = rational(
                        median(list((await conn.scalars(query)).all()))
                    )
            by_dimension = {}
            for name, dimension in dimensions.items():
                by_dimension[name] = await rows(
                    conn,
                    sa.select(
                        currency,
                        dimension.label("target"),
                        sa.func.sum(value).label("amount"),
                        sa.func.count().label("lines"),
                    )
                    .select_from(lines)
                    .where(*line_filter, allowed)
                    .group_by(currency, dimension)
                    .order_by(currency, sa.func.sum(value).desc(), dimension)
                    .limit(250),
                )
            expenditure = await rows(
                conn,
                sa.select(
                    currency,
                    sa.func.sum(value).label("product_expenditure"),
                    sa.func.sum(sa.case((allowed, value))).label(
                        "analyzed_expenditure"
                    ),
                    sa.func.sum(sa.case((sa.not_(allowed), value))).label(
                        "excluded_expenditure"
                    ),
                    sa.func.sum(sa.case((s.items.c.refund.is_(True), value))).label(
                        "returns"
                    ),
                    (sa.func.count() - sa.func.count(value)).label("unknown_lines"),
                )
                .select_from(lines)
                .where(*line_filter)
                .group_by(currency),
            )
            source_date = sa.func.substr(cohort.c.purchased, 1, 10)
            daily = await rows(
                conn,
                sa.select(
                    cohort.c.currency,
                    source_date.label("period"),
                    sa.func.count().label("receipts"),
                    sa.func.count(cohort.c.total).label("known_totals"),
                    sa.func.sum(cohort.c.total).label("actual_paid"),
                )
                .where(cohort.c.purchased.is_not(None))
                .group_by(cohort.c.currency, source_date)
                .order_by(source_date.desc()),
            )
            amounts = (
                sa.select(
                    s.items.c.receipt,
                    sa.func.sum(signed_amount(allocated=False)).label("total"),
                    (
                        sa.func.count() - sa.func.count(signed_amount(allocated=False))
                    ).label("unknown"),
                )
                .join(cohort, cohort.c.id == s.items.c.receipt)
                .group_by(s.items.c.receipt)
                .subquery()
            )
            changes = (
                sa.select(
                    s.adjustments.c.receipt,
                    sa.func.sum(signed_adjustment()).label("total"),
                    (sa.func.count() - sa.func.count(s.adjustments.c.amount)).label(
                        "unknown"
                    ),
                )
                .join(cohort, cohort.c.id == s.adjustments.c.receipt)
                .group_by(s.adjustments.c.receipt)
                .subquery()
            )
            known = sa.and_(
                cohort.c.complete.is_(True),
                cohort.c.total.is_not(None),
                amounts.c.unknown == 0,
                sa.func.coalesce(changes.c.unknown, 0) == 0,
            )
            difference = (
                cohort.c.total - amounts.c.total - sa.func.coalesce(changes.c.total, 0)
            )
            reconciliation = await rows(
                conn,
                sa.select(
                    cohort.c.currency,
                    sa.func.sum(sa.case((known & (difference != 0), 1), else_=0)).label(
                        "unreconciled"
                    ),
                    sa.func.sum(sa.case((known & (difference == 0), 1), else_=0)).label(
                        "reconciled"
                    ),
                )
                .select_from(
                    cohort.outerjoin(
                        amounts, cohort.c.id == amounts.c.receipt
                    ).outerjoin(changes, cohort.c.id == changes.c.receipt)
                )
                .group_by(cohort.c.currency),
            )
            adjustments = await rows(
                conn,
                sa.select(
                    cohort.c.currency,
                    s.adjustments.c.kind,
                    sa.func.sum(signed_adjustment()).label("amount"),
                )
                .select_from(
                    cohort.join(s.adjustments, cohort.c.id == s.adjustments.c.receipt)
                )
                .group_by(cohort.c.currency, s.adjustments.c.kind),
            )
        # SUM(bigint) can be returned as Decimal on PostgreSQL and MySQL.
        for records in [
            totals,
            expenditure,
            adjustments,
            reconciliation,
            daily,
            *by_dimension.values(),
        ]:
            for record in records:
                for key, value in record.items():
                    if isinstance(value, Decimal):
                        record[key] = int(value)
        return {
            "currency_totals": totals,
            "expenditure": expenditure,
            "adjustments": adjustments,
            "reconciliation": reconciliation,
            "daily": daily[:100],
            **period_totals(daily),
            **by_dimension,
        }

    async def compare(self, filters: Filters, start: date, end: date, purpose=None):
        if not 0 <= (end - start).days <= 366:
            raise ValueError("Invalid comparison window")
        prior_end = start - timedelta(days=1)
        prior_start = prior_end - (end - start)
        periods = []
        async with self.db.transaction() as conn:
            for first, last in ((start, end), (prior_start, prior_end)):
                cohort = receipt_cohort(
                    {**filters, "start": first.isoformat(), "end": last.isoformat()},
                    purpose,
                )
                data = await rows(
                    conn,
                    sa.select(
                        cohort.c.currency, sa.func.sum(cohort.c.total).label("amount")
                    ).group_by(cohort.c.currency),
                )
                periods.append(
                    {
                        row["currency"]: int(row["amount"])
                        if row["amount"] is not None
                        else None
                        for row in data
                    }
                )
        current, previous = periods
        result = []
        for currency in current.keys() | previous.keys():
            actual, baseline = current.get(currency), previous.get(currency)
            result.append(
                {
                    "currency": currency,
                    "current": actual,
                    "previous_period": baseline,
                    "reference_start": prior_start.isoformat(),
                    "reference_end": prior_end.isoformat(),
                    "change_percent": rational(
                        Fraction(100 * (actual - baseline), baseline)
                    )
                    if actual is not None and baseline and baseline > 0
                    else None,
                }
            )
        return result

    async def budget(self, name, currency, scope, target, period, amount, threshold):
        if scope != "household" and not target:
            raise ValueError("Budget target required")
        key = uid(currency, scope, target, period)
        async with self.db.transaction() as conn:
            await put(
                conn,
                s.budgets,
                key,
                name=name,
                currency=currency,
                scope=scope,
                target=target,
                period=period,
                amount=amount,
                threshold=threshold,
            )
        return key

    async def budgets(self, month, today: date, purpose=None):
        start = date.fromisoformat(month + "-01")
        days = monthrange(start.year, start.month)[1]
        end = start.replace(day=days)
        elapsed = max(0, min(days, (today - start).days + 1))
        async with self.db.transaction() as conn:
            limits = await rows(
                conn,
                s.budgets.select()
                .where(sa.or_(s.budgets.c.period == "", s.budgets.c.period == month))
                .order_by(s.budgets.c.period, s.budgets.c.name),
            )
            effective = {(r["currency"], r["scope"], r["target"]): r for r in limits}
            result = []
            for limit in effective.values():
                filters: Filters = {
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "currency": limit["currency"],
                }
                if limit["scope"] != "household":
                    filters[limit["scope"]] = limit["target"]
                value = signed_amount()
                allowed = [included("budgets")]
                if purpose:
                    allowed.append(included(purpose))
                actual, unknown = (
                    await conn.execute(
                        sa.select(
                            sa.func.sum(value), sa.func.count() - sa.func.count(value)
                        )
                        .select_from(line_source())
                        .where(
                            *receipt_conditions(filters),
                            *line_conditions(filters),
                            *allowed,
                        )
                    )
                ).one()
                if not LINE_FILTERS.intersection(filters):
                    # Replace fully eligible baskets' item sums with actual payments.
                    # Retain line-level selection on partially excluded baskets.
                    cohort = receipt_cohort(filters, "budgets")
                    valid = sa.select(cohort.c.id).where(cohort.c.total.is_not(None))
                    if purpose:
                        additional = receipt_cohort(filters, purpose)
                        valid = valid.where(cohort.c.id.in_(sa.select(additional.c.id)))
                    paid = await conn.scalar(
                        sa.select(sa.func.sum(s.receipts.c.total)).where(
                            s.receipts.c.id.in_(valid)
                        )
                    )
                    replaced, missing = (
                        await conn.execute(
                            sa.select(
                                sa.func.sum(value),
                                sa.func.count() - sa.func.count(value),
                            )
                            .select_from(line_source())
                            .where(s.items.c.receipt.in_(valid))
                        )
                    ).one()
                    actual = (actual or 0) + (paid or 0) - (replaced or 0)
                    unknown -= missing
                actual = int(actual or 0)
                remaining = limit["amount"] - actual
                forecast = Fraction(actual * days, elapsed) if elapsed else None
                result.append(
                    {
                        **limit,
                        "actual": actual,
                        "remaining": remaining,
                        "unknown_lines": unknown,
                        "utilized_percent": rational(
                            Fraction(100 * actual, limit["amount"])
                        ),
                        "forecast": rational(forecast)
                        if forecast is not None
                        else None,
                        "daily_allowance": rational(Fraction(remaining, days - elapsed))
                        if elapsed < days
                        else None,
                        "expected_overspending": forecast > limit["amount"]
                        if forecast is not None
                        else None,
                    }
                )
        return result
