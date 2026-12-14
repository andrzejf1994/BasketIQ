"""Shared normalized fiscal lines in explicitly selected monetary units."""

from decimal import Decimal

from ..core.models import Product, Receipt, money


def parse(row, raw, lines, fiscal, details, fiscal_total):
    from .adapters import gtin, string

    key = str(row["id"])
    items = []
    adjustments: list[tuple[str, str | None, int | None]] = []
    summary_discount = None
    has_percentage = False
    for line in lines:
        if p := line.get("sellLine"):
            items.append(
                Product(
                    p.get("name"),
                    string(p.get("quantity")),
                    string(p.get("unit")),
                    money(p.get("price"), fiscal),
                    money(p.get("total"), fiscal),
                    gtin=gtin(p.get("ean")),
                    refund=bool(
                        p.get("isStorno")
                        or Decimal(str(p.get("quantity") or 0).replace(",", ".")) < 0
                    ),
                )
            )
        if d := line.get("discountLine"):
            if d.get("isPercent"):
                has_percentage = True
            else:
                amount = money(d.get("value"), fiscal)
                if d.get("isDiscount") is False or d.get("isStorno"):
                    adjustments.append(
                        (
                            "correction",
                            None,
                            abs(amount) if amount is not None else None,
                        )
                    )
                else:
                    adjustments.append(("discount", None, amount))
        if d := line.get("discountSummary"):
            summary_discount = money(d.get("discounts"), fiscal)
    if summary_discount is not None and (
        has_percentage or not any(a[0] == "discount" for a in adjustments)
    ):
        # A fiscal percentage is a rate. Prefer the receipt's monetary summary.
        adjustments = [entry for entry in adjustments if entry[0] != "discount"]
        adjustments.append(("discount", None, summary_discount))
    elif has_percentage:
        adjustments.append(("discount", None, None))
    paid = row.get("total_price")
    if paid is None:
        paid = details.get("total_price")
    total = money(paid)
    packed = money(fiscal_total.get("totalWithPacks"), True)
    fiscal_amount = money(fiscal_total.get("fiscalTotal"), True)
    if packed is not None and fiscal_amount is not None and packed != fiscal_amount:
        adjustments.append(
            (
                "deposit" if packed > fiscal_amount else "deposit_return",
                None,
                packed - fiscal_amount,
            )
        )
    if total is None and fiscal_total:
        with_packs = fiscal_total.get("totalWithPacks")
        total = money(
            with_packs if with_packs is not None else fiscal_total.get("fiscalTotal"),
            True,
        )
    if packed is not None:
        paid_conflict = total is not None and packed != total
        total = packed
    else:
        paid_conflict = False
    return Receipt(
        key,
        row.get("date") or details.get("date"),
        "PLN" if paid is not None else string(fiscal_total.get("currency")) or "PLN",
        total,
        items,
        raw,
        conflict="total" if paid_conflict else None,
        savings=summary_discount,
        store=row.get("store_name") or details.get("store_name"),
        adjustments=adjustments,
    )
