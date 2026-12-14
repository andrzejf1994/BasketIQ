"""Comparable historical observations and quantity-aware recurrence."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from math import ceil
from statistics import median

import sqlalchemy as sa

from . import schema as s
from .catalog import included, line_conditions, line_source, receipt_conditions
from .finance import rational, signed_amount
from .store import put, rows, uid

UNITS = {
    "g": ("kg", Fraction(1, 1000)),
    "kg": ("kg", 1),
    "ml": ("l", Fraction(1, 1000)),
    "l": ("l", 1),
    "pc": ("piece", 1),
    "pcs": ("piece", 1),
    "szt": ("piece", 1),
    "szt.": ("piece", 1),
    "piece": ("piece", 1),
    "sztuka": ("piece", 1),
    "pce": ("piece", 1),
    "ea": ("piece", 1),
    "pcs.": ("piece", 1),
}


def normalized(quantity, unit):
    if not quantity or not unit or unit.lower() not in UNITS:
        return None
    try:
        value = Decimal(quantity.replace(",", "."))
    except InvalidOperation:
        return None
    if (
        not value.is_finite()
        or not 0 < value <= 1_000_000
        or value.as_tuple().exponent < -9
    ):
        return None
    target, scale = UNITS[unit.lower()]
    return Fraction(value) * scale, target


def seasonal_interval(purchases, effective_date, baseline):
    """Use the same calendar quarter only when two prior years agree."""
    quarter = (effective_date.month - 1) // 3
    days = sorted(purchases)
    samples = defaultdict(list)
    for older, newer in zip(days, days[1:], strict=False):
        if (older.month - 1) // 3 == quarter and older.year < effective_date.year:
            if older.year == newer.year and (newer.month - 1) // 3 == quarter:
                samples[older.year].append(Fraction((newer - older).days))
    years = sorted(year for year, values in samples.items() if len(values) >= 3)[-2:]
    if len(years) < 2:
        return None
    rates = [median(samples[year]) for year in years]
    if max(rates) > Fraction(3, 2) * min(rates):
        return None
    seasonal = median(rates)
    if Fraction(4, 5) * baseline <= seasonal <= Fraction(5, 4) * baseline:
        return None
    return max(baseline / 2, min(baseline * 2, seasonal)), years


def recurrence(purchases, today, override=None):
    days = sorted(purchases)
    last = days[-1]
    result = {
        "last_purchase": last.isoformat(),
        "last_quantity": rational(purchases[last]),
        "purchase_days": len(days),
        "status": "insufficient_data",
        "explanation": "median_interval_scaled_by_last_quantity",
    }
    if len(days) < 3:
        return result
    recent = days[-9:]
    intervals = [
        (current - prior).days
        for prior, current in zip(recent, recent[1:], strict=False)
    ]
    observed_interval = median(map(Fraction, intervals))
    typical_interval = (
        Fraction(override["interval"])
        if override and override["interval"]
        else observed_interval
    )
    typical_quantity = median(purchases[day] for day in days[-8:])
    deviation = median(abs(interval - observed_interval) for interval in intervals)
    stock = purchases[last]
    effective_date = last
    if override and override["quantity"] is not None:
        observed = date.fromisoformat(override["observed"])
        if last <= observed <= today:
            stock = Fraction(override["quantity"])
            effective_date = observed
            result["stock_override"] = rational(stock)
            result["explanation"] = "stock_override_at_typical_rate"
    if not (override and override["interval"]):
        season = seasonal_interval(purchases, effective_date, typical_interval)
        if season:
            typical_interval, result["seasonal_years"] = season
    horizon = ceil(typical_interval * stock / typical_quantity)
    due = effective_date + timedelta(days=min(3660, horizon))
    until = (due - today).days
    confidence = min(Fraction(len(intervals), 6), Fraction(1)) / (
        1 + deviation / observed_interval
    )
    status = "not_due"
    if confidence < Fraction(1, 4):
        status = "uncertain"
    elif until < -max(2, typical_interval / 4):
        status = "overdue"
    elif until <= 0:
        status = "due"
    elif until <= 3:
        status = "due_soon"
    return {
        **result,
        "status": status,
        "next_purchase": due.isoformat(),
        "typical_interval_days": rational(typical_interval),
        "daily_consumption_estimate": rational(typical_quantity / typical_interval),
        "suggested_quantity": rational(typical_quantity),
        "confidence": rational(confidence),
    }


class Purchases:
    def __init__(self, db):
        self.db = db

    async def observations(self, filters, purpose):
        query = (
            sa.select(
                s.receipts.c.purchased,
                s.receipts.c.currency,
                s.items.c.receipt,
                s.items.c.id.label("item"),
                s.receipts.c.account,
                s.receipts.c.external,
                s.products.c.brand,
                s.accounts.c.retailer,
                s.items.c.product,
                s.items.c.quantity,
                s.items.c.unit,
                s.items.c.name,
                s.canonical.c.id.label("canonical"),
                s.canonical.c.equivalent,
                s.groups.c.name.label("group_name"),
                signed_amount().label("amount"),
                s.packages.c.size.label("package_size"),
                s.packages.c.unit.label("package_unit"),
                s.packages.c.count.label("package_count"),
            )
            .select_from(
                line_source()
                .outerjoin(s.products, s.products.c.id == s.items.c.product)
                .outerjoin(s.groups, s.groups.c.id == s.canonical.c.equivalent)
                .outerjoin(s.packages, s.packages.c.id == s.items.c.product)
            )
            .where(
                *receipt_conditions(filters),
                *line_conditions(filters),
                included(purpose),
                s.items.c.refund.is_not(True),
                s.receipts.c.purchased.is_not(None),
            )
            .order_by(s.receipts.c.purchased.desc(), s.items.c.id)
            .limit(20001)
        )
        async with self.db.transaction() as conn:
            data = await rows(conn, query)
        if len(data) > 20000:
            raise ValueError("Select a shorter observation period")
        for record in data:
            normalized_quantity = normalized(record["quantity"], record["unit"])
            if record["package_size"] and (
                record["unit"] is None
                or normalized_quantity
                and normalized_quantity[1] == "piece"
            ):
                count = normalized(record["quantity"], "piece")
                contained = normalized(record["package_size"], record["package_unit"])
                if count and contained:
                    normalized_quantity = (
                        count[0] * contained[0] * record["package_count"],
                        contained[1],
                    )
            if purpose == "predictions" and record["quantity"] is None:
                yield record, None, None
            elif normalized_quantity:
                yield record, *normalized_quantity

    async def prices(self, filters):
        groups = defaultdict(list)
        async for record, quantity, unit in self.observations(filters, "prices"):
            if record["amount"] is None or record["amount"] < 0:
                continue
            product = record["product"] or (record["name"], record["canonical"])
            key = (product, record["retailer"], record["currency"], unit)
            groups[key].append((Fraction(record["amount"]) / quantity, record))
        return [
            {
                "product": product,
                "retailer": retailer,
                "currency": currency,
                "unit": unit,
                "name": values[0][1]["name"],
                "last_observed": values[0][1]["purchased"],
                "canonical": values[0][1]["canonical"],
                "sample_item": values[0][1]["item"],
                "package_size": values[0][1]["package_size"],
                "package_unit": values[0][1]["package_unit"],
                "package_count": values[0][1]["package_count"],
                "source": "historical_receipt",
                "observations": len(values),
                "change_percent": rational(100 * (prices[0] - prices[1]) / prices[1])
                if len(prices) >= 2 and prices[1] > 0
                else None,
                "last": rational(values[0][0]),
                "min": rational(min(prices)),
                "max": rational(max(prices)),
                "median": rational(median(prices)),
                "average": rational(sum(prices) / len(prices)),
                "history": [
                    {
                        "date": row["purchased"],
                        "price": rational(price),
                        "account": row["account"],
                        "external": row["external"],
                    }
                    for price, row in values[:30]
                ],
            }
            for (product, retailer, currency, unit), values in groups.items()
            for prices in [[price for price, _ in values]]
        ]

    async def shrinkflation(self, filters):
        candidates = defaultdict(list)
        async for record, quantity, unit in self.observations(filters, "prices"):
            if not record["canonical"] or not record["product"]:
                continue
            name = " ".join((record["name"] or "").casefold().split())
            brand = " ".join((record["brand"] or "").casefold().split())
            package = normalized(record["package_size"], record["package_unit"])
            if (
                not name
                or not package
                or package[1] != unit
                or unit == "piece"
                or record["amount"] is None
                or record["amount"] <= 0
            ):
                continue
            key = (
                record["canonical"],
                record["retailer"],
                record["currency"],
                name,
                brand,
                unit,
            )
            candidates[key].append(
                (
                    record,
                    package[0] * record["package_count"],
                    Fraction(record["amount"], 1) / quantity,
                )
            )
        confirmations = {
            row["id"] for row in await self.db.list_rows(s.package_successors)
        }
        evidence = []
        for (_, retailer, currency, name, _, unit), values in candidates.items():
            current, size, price = values[0]
            for previous, old_size, old_price in values[1:]:
                if (
                    previous["product"] == current["product"]
                    or previous["purchased"][:10] >= current["purchased"][:10]
                    or old_size <= size
                    or price < old_price
                ):
                    continue
                # A purchase of the older SKU after the proposed replacement is ambiguous.
                if any(
                    row["product"] == previous["product"]
                    and row["purchased"] >= current["purchased"]
                    for row, _, _ in values
                ):
                    continue
                key = uid(previous["item"], current["item"])
                evidence.append(
                    {
                        "id": key,
                        "status": "confirmed_reduction"
                        if key in confirmations
                        else "suspected_shrinkflation",
                        "name": name,
                        "retailer": retailer,
                        "currency": currency,
                        "unit": unit,
                        "before": previous["purchased"],
                        "after": current["purchased"],
                        "old_size": rational(old_size),
                        "new_size": rational(size),
                        "old_price": rational(old_price),
                        "new_price": rational(price),
                    }
                )
                break
        return evidence

    async def price_index(self, filters, reference_start, reference_end):
        """Price the reference quantities at reference and comparison prices."""
        periods = []
        for period in (
            {**filters, "start": reference_start, "end": reference_end},
            filters,
        ):
            basket = defaultdict(lambda: [Fraction(), 0])
            async for record, quantity, unit in self.observations(period, "index"):
                product = record["canonical"] or record["product"]
                if (
                    not product
                    or record["amount"] is None
                    or record["amount"] <= 0
                    or not record["currency"]
                ):
                    continue
                key = (record["currency"], product, unit)
                basket[key][0] += quantity
                basket[key][1] += record["amount"]
            periods.append(basket)
        reference, current = periods
        records = []
        for currency in sorted({key[0] for key in reference}):
            denominator = sum(
                amount for key, (_, amount) in reference.items() if key[0] == currency
            )
            comparable = [
                key for key in reference.keys() & current.keys() if key[0] == currency
            ]
            covered = sum(reference[key][1] for key in comparable)
            current_cost = sum(
                reference[key][0] * current[key][1] / current[key][0]
                for key in comparable
            )
            records.append(
                {
                    "currency": currency,
                    "comparable": len(comparable),
                    "reference_products": sum(key[0] == currency for key in reference),
                    "coverage_percent": rational(Fraction(100 * covered, denominator)),
                    "index": rational(100 * current_cost / covered)
                    if covered
                    else None,
                    "reference_start": reference_start,
                    "reference_end": reference_end,
                }
            )
        return records

    async def stock_override(self, equivalent, unit, quantity, observed, interval):
        key = uid(equivalent, unit)
        amount = Fraction(quantity) if quantity is not None else None
        if amount is not None and not 0 <= amount <= 1_000_000:
            raise ValueError("Invalid stock quantity")
        async with self.db.transaction() as conn:
            if quantity is None and interval is None:
                await conn.execute(
                    s.stock_overrides.delete().where(s.stock_overrides.c.id == key)
                )
            else:
                await put(
                    conn,
                    s.stock_overrides,
                    key,
                    equivalent=equivalent,
                    unit=unit,
                    quantity=str(amount) if amount is not None else None,
                    observed=observed,
                    interval=interval,
                )

    async def predictions(self, today, filters, *, occurrences=False):
        dates = defaultdict(set)
        groups = defaultdict(lambda: defaultdict(Fraction))
        names = {}
        async for record, quantity, unit in self.observations(filters, "predictions"):
            if not record["equivalent"]:
                continue
            try:
                day = date.fromisoformat(record["purchased"][:10])
            except ValueError:
                continue
            if day > today:
                continue
            if quantity is None:
                dates[record["equivalent"]].add(day)
                names[record["equivalent"]] = record["group_name"]
                continue
            key = record["equivalent"], unit
            names[key] = record["group_name"]
            groups[key][day] += quantity
        overrides = {
            (row["equivalent"], row["unit"]): row
            for row in await self.db.list_rows(s.stock_overrides)
        }
        frequency = []
        if occurrences:
            for group, observed in dates.items():
                days = sorted(observed)[-9:]
                if len(days) < 3:
                    continue
                interval = median(
                    Fraction((b - a).days) for a, b in zip(days, days[1:], strict=False)
                )
                frequency.append(
                    dict(
                        group=group,
                        name=names[group],
                        purchase_days=len(observed),
                        last_purchase=days[-1].isoformat(),
                        next_purchase=(
                            days[-1] + timedelta(days=ceil(interval))
                        ).isoformat(),
                        typical_interval_days=rational(interval),
                        status="occurrence_only",
                    )
                )
        return frequency + [
            {
                "group": key[0],
                "unit": key[1],
                "name": names[key],
                **recurrence(days, today, overrides.get(key)),
            }
            for key, days in groups.items()
        ]
