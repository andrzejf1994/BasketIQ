"""One-way safety checks. A local switch can never grant eligibility."""

from typing import Any

from .models import Coupon


def zero(value: Any) -> bool:
    return type(value) is int and value == 0 or isinstance(value, str) and value == "0"


def reason(data: Any) -> str | None:
    if isinstance(data, list):
        return next((why for item in data if (why := reason(item))), None)
    if not isinstance(data, dict):
        return None
    for name, value in data.items():
        key = str(name).lower().replace("_", "")
        if (
            key
            in (
                "locked",
                "islocked",
                "isprocessing",
                "requiresconsent",
                "requiresselection",
                "requireschoice",
                "requiresarticleselection",
                "isarticleselectionrequired",
                "selectionrequired",
                "requiresproductselection",
                "requirespurchase",
                "requiresregistration",
                "requiresterms",
                "needsselection",
                "requiresacceptance",
                "requirespayment",
                "ispaid",
                "paid",
                "requiresredemption",
            )
            and value is not False
        ):
            return "restricted"
        if key in (
            "articleselection",
            "articlegroups",
            "selectionoptions",
            "choices",
            "articleselectionoptions",
        ) and value not in ([], {}, None):
            return "selection_required"
        if (
            key in ("eligible", "iseligible", "canactivate", "isfree")
            and value is not True
        ):
            return "unknown_cost"
        if key == "requirespayment" and value is False:
            continue
        if any(
            term in key
            for term in (
                "cost",
                "point",
                "currencycost",
                "loyaltycurrency",
                "debit",
                "ployprice",
                "payment",
                "activationprice",
                "redeemprice",
                "fee",
                "charge",
                "loyaltyprice",
            )
        ) and not zero(value):
            return "unknown_cost"
        if why := reason(value):
            return why
    return None


def decision(retailer: str, offer: Coupon, *, automatic: bool = False) -> str | None:
    if not offer.eligible:
        return offer.metadata.get("blocked") or "ineligible_coupon"
    if retailer == "zabka":
        if not (
            offer.metadata.get("verified_zero") is True
            and zero(offer.metadata.get("points"))
            and offer.start
            and offer.end
        ):
            return "unknown_cost"
        # The meaning of ActivateCoupon.amount is not established.
        return "unsupported_action"
    if (retailer, offer.kind) not in {
        ("lidl_plus", "coupon"),
        ("rossmann", "coupon"),
        ("biedronka", "shake"),
    }:
        return "unsupported_action"
    if automatic and not (offer.start and offer.end):
        return "validity_unknown"
    if offer.metadata.get("verified_zero") is not True:
        return "unknown_cost"
    return None


def metadata(row: dict) -> dict:
    return {
        "blocked": reason(row),
        "verified_zero": row.get("isFree") is True
        or row.get("is_free") is True
        or zero(row.get("activation_cost"))
        or zero(row.get("activationCost"))
        or row.get("IsFree") is True,
        "processing": row.get("isProcessing"),
        "locked": row.get("locked", row.get("isLocked")),
        "description": row.get("description", row.get("Description")),
        "channels": row.get("redemptionChannels"),
        "image": row.get("image"),
    }
