"""Reconcile explicit signed adjustments and preserve unknown amounts."""

from collections import defaultdict


def signed_line(item):
    amount = item["net"] if item["net"] is not None else item["total"]
    return -abs(amount) if amount is not None and item["refund"] else amount


def allocate_discount(discount, weights):
    """Allocate by eligible line value, with stable largest-remainder rounding."""
    if discount < 0 or discount > sum(weights):
        raise ValueError("Discount exceeds eligible line totals")
    if discount == 0:
        return [0] * len(weights)
    denominator = sum(weights)
    divisions = [divmod(discount * weight, denominator) for weight in weights]
    order = sorted(range(len(weights)), key=lambda index: (-divisions[index][1], index))
    allocated = [value for value, _ in divisions]
    for index in order[: discount - sum(allocated)]:
        allocated[index] += 1
    return allocated


def reconcile(receipt):
    lines = [signed_line(item) for item in receipt["items"]]
    result = {
        "status": "incomplete",
        "difference": None,
        "analyzed_lines": lines,
        "allocated_discount": None,
        "product_expenditure": None,
        "deposits": None,
        "returns": None,
    }
    adjustments = defaultdict(int)
    for change in receipt["adjustments"]:
        if change["amount"] is None:
            return result
        kind = change["kind"]
        amount = change["amount"]
        adjustments[kind] += -abs(amount) if kind == "discount" else amount
    if not receipt["complete"] or receipt["total"] is None or None in lines:
        return result
    product_total = sum(lines)
    difference = receipt["total"] - product_total - sum(adjustments.values())
    result.update(
        status="reconciled" if difference == 0 else "unreconciled",
        difference=difference,
        product_expenditure=product_total,
        deposits=adjustments.get("deposit"),
        returns=sum(
            amount
            for item, amount in zip(receipt["items"], lines, strict=True)
            if item["refund"]
        ),
    )
    discount = -adjustments["discount"]
    weights = [
        max(0, amount) if item["net"] is None and not item["refund"] else 0
        for item, amount in zip(receipt["items"], lines, strict=True)
    ]
    if difference == 0 and 0 < discount <= sum(weights):
        allocations = allocate_discount(discount, weights)
        result["analyzed_lines"] = [
            amount - allocation
            for amount, allocation in zip(lines, allocations, strict=True)
        ]
        result["allocated_discount"] = discount
        result["product_expenditure"] -= discount
    return result
