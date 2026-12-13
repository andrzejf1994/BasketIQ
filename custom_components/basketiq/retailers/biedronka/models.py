# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""Dataclasses for coordinator payloads."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

KIND_VOUCHER = "voucher"
KIND_LOYALTY = "loyalty"
KIND_STICKERS = "stickers"
LOYALTY_ACTIVE_STATUSES = frozenset({"ongoing", "active"})
_LOYALTY_UNITS = {"CARRIER": "naklejki", "DOTS": "punkty"}
_MAX_NUMBERED_AWARDS = 9
_LOCALIZED_KEYS = ("pl", "en", "sk")
_SELL_LINE_KEYS = (
    "name",
    "ean",
    "unit",
    "vatId",
    "price",
    "total",
    "quantity",
    "isStorno",
)
_DISCOUNT_LINE_KEYS = ("base", "value", "isDiscount", "isPercent", "isStorno", "vatId")
_DISCOUNT_SUMMARY_KEYS = ("discounts",)
_VAT_RATE_KEYS = ("vatId", "vatRate", "vatSale", "vatAmount")
_SUM_IN_CURRENCY_KEYS = ("fiscalTotal", "totalWithPacks", "currency")
_LINE_TYPES = (
    "sellLine",
    "discountLine",
    "discountSummary",
    "vatSummary",
    "sumInCurrency",
)


def _pick(data: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {key: data[key] for key in keys if key in data}


def _as_json_object(payload: Any) -> Any:
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8", errors="ignore")
    if isinstance(payload, str):
        text = payload.strip()
        if not text:
            return None
        try:
            return json.loads(text, parse_float=str)
        except json.JSONDecodeError:
            return None
    return payload


def _extract_receipt_lines(payload: Any) -> list[Any]:
    payload = _as_json_object(payload)
    if isinstance(payload, list):
        if any(
            (
                isinstance(item, dict) and any((key in item for key in _LINE_TYPES))
                for item in payload
            )
        ):
            return payload
        for item in payload:
            found = _extract_receipt_lines(item)
            if found:
                return found
        return []
    if not isinstance(payload, dict):
        return []
    for key in ("lines", "receiptLines"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    for key in ("receipt", "data", "payload", "json"):
        nested = payload.get(key)
        if nested is not None:
            found = _extract_receipt_lines(nested)
            if found:
                return found
    items = payload.get("items")
    if isinstance(items, list):
        return _lines_from_details_items(items)
    return []


def _lines_from_details_items(items: list[Any]) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        sell = _pick(item, _SELL_LINE_KEYS)
        if "price" not in sell and item.get("unit_price") is not None:
            sell["price"] = item["unit_price"]
        if "total" not in sell and item.get("total_price") is not None:
            sell["total"] = item["total_price"]
        if sell:
            lines.append({"sellLine": sell})
    return lines


def _slim_vat_summary(data: dict[str, Any]) -> dict[str, Any]:
    slim = _pick(data, ("currency",))
    rates = data.get("vatRatesSummary")
    if isinstance(rates, list):
        slim_rates = [
            _pick(rate, _VAT_RATE_KEYS) for rate in rates if isinstance(rate, dict)
        ]
        slim["vatRatesSummary"] = [rate for rate in slim_rates if rate]
    return slim


def _slim_line(line: Any) -> dict[str, Any] | None:
    if not isinstance(line, dict):
        return None
    slim: dict[str, Any] = {}
    sell = line.get("sellLine")
    if isinstance(sell, dict):
        picked = _pick(sell, _SELL_LINE_KEYS)
        if picked:
            slim["sellLine"] = picked
    discount = line.get("discountLine")
    if isinstance(discount, dict):
        picked = _pick(discount, _DISCOUNT_LINE_KEYS)
        if picked:
            slim["discountLine"] = picked
    summary = line.get("discountSummary")
    if isinstance(summary, dict):
        picked = _pick(summary, _DISCOUNT_SUMMARY_KEYS)
        if picked:
            slim["discountSummary"] = picked
    vat = line.get("vatSummary")
    if isinstance(vat, dict):
        picked = _slim_vat_summary(vat)
        if picked:
            slim["vatSummary"] = picked
    total = line.get("sumInCurrency")
    if isinstance(total, dict):
        picked = _pick(total, _SUM_IN_CURRENCY_KEYS)
        if picked:
            slim["sumInCurrency"] = picked
    return slim or None


def localized_text(value: Any) -> str | None:
    """Pick Polish, then English, then Slovak from an app translation object."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    if isinstance(value, dict):
        for key in _LOCALIZED_KEYS:
            text = value.get(key)
            if isinstance(text, str) and text.strip():
                return text.strip()
    return None


def slim_receipt_lines(payload: Any) -> list[dict[str, Any]]:
    """Keep only the fiscal line types and fields exposed on the receipts sensor."""
    slimmed: list[dict[str, Any]] = []
    for line in _extract_receipt_lines(payload):
        slim = _slim_line(line)
        if slim:
            slimmed.append(slim)
    return slimmed


def badge_labels(badges: Any) -> list[str]:
    if not isinstance(badges, list):
        return []
    labels: list[str] = []
    for badge in badges:
        if not isinstance(badge, dict):
            continue
        label = badge.get("label")
        if isinstance(label, str) and label.strip():
            labels.append(label.strip())
    return labels


@dataclass
class Voucher:
    """A coupon from promos/coupons/, shown in the app as a voucher."""

    kind: str | None = None
    number: str | None = None
    status: str | None = None
    valid_from: str | None = None
    valid_to: str | None = None
    discount: str | None = None
    conditions: str | None = None
    burned_date: str | None = None
    burned_location: str | None = None
    badges: list[str] = field(default_factory=list)
    category = KIND_VOUCHER

    @property
    def key(self) -> str:
        return f"voucher_{self.number}"

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> Voucher:
        kind = item.get("meta")
        number = item.get("number")
        status = item.get("status")
        valid_from = item.get("valid_from")
        valid_to = item.get("valid_to")
        burned_date = item.get("burned_date")
        burned_location = item.get("burned_location")
        return cls(
            kind=kind.strip() if isinstance(kind, str) and kind.strip() else None,
            number=number.strip()
            if isinstance(number, str) and number.strip()
            else None,
            status=status.strip()
            if isinstance(status, str) and status.strip()
            else None,
            valid_from=valid_from if isinstance(valid_from, str) else None,
            valid_to=valid_to if isinstance(valid_to, str) else None,
            discount=localized_text(item.get("discount_description")),
            conditions=localized_text(item.get("usage_conditions")),
            burned_date=burned_date if isinstance(burned_date, str) else None,
            burned_location=burned_location.strip()
            if isinstance(burned_location, str) and burned_location.strip()
            else None,
            badges=badge_labels(item.get("badges")),
        )


@dataclass
class LoyaltyAction:
    """A sticker / points campaign from loyalty-actions/, with its wallet balance."""

    action_id: str
    type: str | None = None
    status: str | None = None
    name: str | None = None
    headline: str | None = None
    collect_until: str | None = None
    end_on: str | None = None
    url: str | None = None
    image_url: str | None = None
    wallet_id: str | None = None
    balance: Decimal | None = None
    rewards: list[dict[str, Any]] = field(default_factory=list)
    category = KIND_LOYALTY

    @property
    def valid_to(self) -> str | None:
        return self.end_on

    @property
    def active(self) -> bool:
        return (self.status or "").lower() in LOYALTY_ACTIVE_STATUSES

    @property
    def unit(self) -> str | None:
        return _LOYALTY_UNITS.get((self.type or "").upper())

    @classmethod
    def from_payload(
        cls, item: dict[str, Any], balances: dict[str, Decimal]
    ) -> LoyaltyAction | None:
        action_id = item.get("id")
        if action_id in (None, ""):
            return None
        wallet_id = _str_or_none(item.get("wallet_first"))
        raw_name = _str_or_none(localized_text(item.get("name")))
        return cls(
            action_id=str(action_id),
            type=_str_or_none(item.get("type")),
            status=_str_or_none(item.get("status")),
            name=_str_or_none(
                localized_text(item.get("popup_headline"))
                or localized_text(item.get("popup_award_tab1"))
            )
            or (raw_name.replace("_", " ") if raw_name else None),
            headline=_str_or_none(localized_text(item.get("widget_secondarytext"))),
            collect_until=_str_or_none(item.get("publication_end_date")),
            end_on=_str_or_none(item.get("end_on")),
            url=_str_or_none(item.get("biedronka_home_url")),
            image_url=_str_or_none(item.get("popup_loyalty_action_image")),
            wallet_id=wallet_id,
            balance=balances.get(wallet_id) if wallet_id else None,
            rewards=_loyalty_rewards(item),
        )


def _loyalty_rewards(item: dict[str, Any]) -> list[dict[str, Any]]:
    """Rewards sorted by cost, from numbered `awardN_*` fields or reward lists."""
    rewards: list[dict[str, Any]] = []
    for n in range(1, _MAX_NUMBERED_AWARDS + 1):
        cost = item.get(f"award{n}_stickers_value")
        if not isinstance(cost, (int, float)) or isinstance(cost, bool):
            continue
        title = _str_or_none(
            item.get(f"popup_electronic_carrier_badge{n}")
        ) or _str_or_none(item.get(f"award{n}_locked_text_accusative"))
        rewards.append(
            {
                "title": title,
                "cost": cost,
                "regular_price": _str_or_none(item.get(f"award_regular_price_{n}")),
                "image_url": _str_or_none(item.get(f"award{n}_icon")),
            }
        )
    for reward in [*(item.get("rewards") or []), *(item.get("awards") or [])]:
        if not isinstance(reward, dict):
            continue
        cost = reward.get("cost", reward.get("stickers_value"))
        rewards.append(
            {
                "title": _str_or_none(reward.get("title") or reward.get("name")),
                "cost": cost if isinstance(cost, (int, float)) else None,
                "regular_price": _str_or_none(reward.get("regular_price")),
                "image_url": _str_or_none(
                    reward.get("thumbnail") or reward.get("icon")
                ),
            }
        )
    return sorted(rewards, key=lambda r: (r["cost"] is None, r["cost"] or 0))


@dataclass
class WalletMove:
    """A sticker / points movement from the wallet history."""

    wallet_id: str
    action: str | None
    when: str | None
    delta: float
    balance: Decimal | None = None
    label: str | None = None
    info: str | None = None
    unit: str | None = None
    ends: str | None = None
    category = KIND_STICKERS

    @property
    def valid_to(self) -> str | None:
        return self.ends


def wallet_moves(
    payload: Any, wallet_id: str, action: LoyaltyAction | None
) -> list[WalletMove]:
    """Newest first; `balance` is filled for the newest move from the action."""
    items = payload.get("transactions") if isinstance(payload, dict) else None
    moves: list[WalletMove] = []
    for item in items or []:
        if not isinstance(item, dict):
            raise ValueError("invalid_response")
        try:
            delta = Decimal(str(item["balance_delta"]))
        except KeyError, InvalidOperation, TypeError, ValueError:
            raise ValueError("invalid_response") from None
        if not delta.is_finite():
            raise ValueError("invalid_response")
        if not delta:
            continue
        moves.append(
            WalletMove(
                wallet_id=wallet_id,
                action=action.name if action else None,
                when=_str_or_none(item.get("transaction_datetime")),
                delta=delta,
                label=_str_or_none(localized_text(item.get("operation_type_label"))),
                info=_str_or_none(localized_text(item.get("additional_info"))),
                unit=action.unit if action else None,
                ends=action.end_on if action else None,
            )
        )
    moves.sort(key=lambda move: move.when or "", reverse=True)
    if moves and action is not None:
        moves[0].balance = action.balance
    return moves


def wallet_balances(payload: Any) -> dict[str, Decimal]:
    """users/me/wallets/ -> {perspectiv_id: balance}."""
    balances: dict[str, Decimal] = {}
    for wallet in payload if isinstance(payload, list) else []:
        if not isinstance(wallet, dict) or wallet.get("perspectiv_id") in (None, ""):
            continue
        if wallet.get("balance") is None:
            continue
        try:
            balance = Decimal(str(wallet["balance"]))
        except InvalidOperation, TypeError, ValueError:
            raise ValueError("invalid_response") from None
        if not balance.is_finite():
            raise ValueError("invalid_response")
        balances[str(wallet["perspectiv_id"])] = balance
    return balances


def _str_or_none(value: Any) -> str | None:
    if isinstance(value, (int, float)) and (not isinstance(value, bool)):
        return str(value)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None
