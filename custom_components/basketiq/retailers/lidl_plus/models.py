# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""Dataclasses for coordinator payloads."""

from __future__ import annotations

import base64
import gzip
import html
import io
import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from typing import Any


def _pick(data: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {key: data[key] for key in keys if key in data}


_TICKET_LINE_KEYS = (
    "name",
    "codeInput",
    "quantity",
    "currentUnitPrice",
    "originalAmount",
    "totalAmount",
    "totalDiscount",
    "discounts",
    "isWeight",
)


def slim_ticket_lines(payload: Any) -> list[dict[str, Any]]:
    """Keep ticket line fields from native JSON or htmlPrintedReceipt."""
    if isinstance(payload, list):
        return _slim_native_lines(payload)
    if isinstance(payload, str):
        return lines_from_html_receipt(payload)
    if not isinstance(payload, dict):
        return []
    native = _slim_native_lines(
        _dict_get(payload, "itemsLine", "itemLines", "ticketLines", "itemLine")
    )
    if native:
        return native
    html_receipt = _find_html_printed_receipt(payload)
    if html_receipt:
        parsed = lines_from_html_receipt(html_receipt)
        if parsed:
            return parsed
    walked = _walk_payload_lines(payload)
    if walked:
        return walked
    return _slim_hga_lines(_dict_get(payload, "items"))


def _dict_get(payload: dict[str, Any], *names: str) -> Any:
    lower = {str(key).lower(): value for key, value in payload.items()}
    for name in names:
        if name.lower() in lower:
            return lower[name.lower()]
    return None


def _item_get(item: dict[str, Any], *names: str) -> Any:
    lower = {str(key).lower(): value for key, value in item.items()}
    for name in names:
        if name.lower() in lower:
            return lower[name.lower()]
    return None


def _loads_maybe_json(value: str) -> Any:
    text = value.strip()
    if not text or text[0] not in "{[":
        return value
    try:
        return json.loads(text, parse_float=str)
    except json.JSONDecodeError:
        return value


def _slim_native_lines(items: Any) -> list[dict[str, Any]]:
    if isinstance(items, str):
        items = _loads_maybe_json(items)
    if isinstance(items, dict):
        for key in ("$values", "itemsLine", "items", "lines", "value"):
            nested = _item_get(items, key)
            if isinstance(nested, list):
                items = nested
                break
        else:
            if _item_get(items, "name", "description", "articleName", "codeInput"):
                items = [items]
            else:
                return []
    if isinstance(items, list) and items and isinstance(items[0], str):
        joined = "".join((part for part in items if isinstance(part, str)))
        return lines_from_html_receipt(joined) if joined else []
    if not isinstance(items, list):
        return []
    slimmed: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name = _item_get(item, "name", "description", "articleName", "productName")
        code = _item_get(item, "codeInput", "code", "ean", "articleId")
        if not (name or code):
            continue
        picked = _pick(item, _TICKET_LINE_KEYS)
        if name and "name" not in picked:
            picked["name"] = name
        if code and "codeInput" not in picked:
            picked["codeInput"] = code
        quantity = _item_get(item, "quantity")
        if quantity is not None and "quantity" not in picked:
            picked["quantity"] = quantity
        unit = _item_get(item, "currentUnitPrice")
        if unit is not None and "currentUnitPrice" not in picked:
            picked["currentUnitPrice"] = unit
        amount = _item_get(item, "originalAmount")
        if amount is not None and "originalAmount" not in picked:
            picked["originalAmount"] = amount
        weight = _item_get(item, "isWeight")
        if weight is not None and "isWeight" not in picked:
            picked["isWeight"] = weight
        if picked:
            slimmed.append(picked)
    return slimmed


def _walk_payload_lines(payload: Any, *, depth: int = 0) -> list[dict[str, Any]]:
    if depth > 6:
        return []
    if isinstance(payload, str):
        if "data-art-id" in payload or "purchase_list_line_" in payload.lower():
            return lines_from_html_receipt(payload)
        return []
    if isinstance(payload, list):
        if payload and isinstance(payload[0], dict):
            sample = payload[0]
            if _item_get(sample, "currentUnitPrice", "codeInput", "originalAmount"):
                native = _slim_native_lines(payload)
                if native:
                    return native
        for item in payload:
            found = _walk_payload_lines(item, depth=depth + 1)
            if found:
                return found
        return []
    if not isinstance(payload, dict):
        return []
    for value in payload.values():
        found = _walk_payload_lines(value, depth=depth + 1)
        if found:
            return found
    return []


def _slim_hga_lines(items: Any) -> list[dict[str, Any]]:
    if not isinstance(items, list):
        return []
    slimmed: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name = item.get("description") or item.get("name")
        if not name:
            continue
        row: dict[str, Any] = {"name": str(name)}
        if item.get("quantity") is not None:
            row["quantity"] = item["quantity"]
        amount = item.get("grossAmount")
        if amount is not None:
            row["originalAmount"] = str(amount)
        slimmed.append(row)
    return slimmed


def _html_printed_receipt(payload: dict[str, Any]) -> str | None:
    raw = _dict_get(
        payload,
        "htmlPrintedReceipt",
        "html_printed_receipt",
        "printedHtml",
        "printedReceiptHtml",
    )
    if isinstance(raw, str) and raw.strip():
        return raw
    if isinstance(raw, list):
        joined = "".join((part for part in raw if isinstance(part, str)))
        return joined or None
    return None


def _find_html_printed_receipt(
    payload: dict[str, Any], *, depth: int = 0
) -> str | None:
    found = _html_printed_receipt(payload)
    if found:
        return found
    if depth >= 3:
        return None
    for key in ("data", "ticket", "result", "payload"):
        nested = payload.get(key)
        if isinstance(nested, dict):
            found = _find_html_printed_receipt(nested, depth=depth + 1)
            if found:
                return found
    return None


_MONEY_TEXT = re.compile("^[-+]?\\d+(?:[.,]\\d+)?$")
_TAX_LETTER = re.compile("^[A-Z]\\d{0,2}$")
_OPEN_TAG = re.compile("<([a-zA-Z][\\w:-]*)(\\s[^<>]*?)?/?>", re.DOTALL)
_SPAN_ATTR = re.compile("([\\w-]+)\\s*=\\s*(?:\"([^\"]*)\"|'([^']*)'|([^\\s\"'<>/]+))")
_PRE_LINE = re.compile(
    "^(?P<name>.+?)\\s{2,}(?P<amount>[-+]?\\d+[.,]\\d{2})(?:\\s+(?P<tax>[A-Z]\\d{0,2}))?\\s*$"
)
_SKIP_PRE_NAME = re.compile(
    "^(suma|razem|gotówka|gotowka|karta|reszta|ptu|sprzedaż|sprzedaz|nip|paragon|lidl|operator|kasa|nr\\b|total|summe|cash|card|zwrot|rabat|dziękujemy|dziekujemy)",
    re.IGNORECASE,
)


class _ArticleSpanParser(HTMLParser):
    """Collect spans in document order, retaining repeated identifiers."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.groups: dict[str, dict[str, Any]] = {}
        self.order: list[str] = []
        self._anon = 0
        self._current: str | None = None
        self._parents: list[tuple[str | None, bool]] = []
        self._summary = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"br", "img", "hr", "meta", "link", "input", "wbr"}:
            return
        parsed = {key.lower(): value or "" for key, value in attrs}
        classes = parsed.get("class", "").lower().split()
        html_id = parsed.get("id", "")
        summary_root = (
            html_id.lower() == "purchase_summary" or "purchase_summary" in classes
        )
        self._parents.append((self._current, self._summary))
        in_summary = self._summary
        self._summary |= summary_root
        is_article = (
            "article" in classes
            or bool(parsed.get("data-art-id"))
            or "discount" in classes
            or html_id.lower().startswith(
                ("purchase_list_line_", "purchase_summary_line_")
            )
            or any(c.startswith("purchase_summary_line") for c in classes)
            or in_summary
            and self._current is None
            and tag in ("span", "div", "p", "tr", "li")
        )
        if not is_article:
            return
        key = str(self._anon)
        self._anon += 1
        group = self.groups.get(key)
        if group is None:
            group = {"attrs": {}, "text": []}
            self.groups[key] = group
            self.order.append(key)
        stored = group["attrs"]
        for name, value in parsed.items():
            if value:
                stored[name] = value
        if (
            self._summary
            or "purchase_summary_line" in (html_id + " " + " ".join(classes)).lower()
        ):
            group["summary"] = True
        self._current = key

    def handle_endtag(self, tag: str) -> None:
        if self._parents:
            self._current, self._summary = self._parents.pop()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in {"br", "img", "hr", "meta", "link", "input", "wbr"}:
            self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._current is None:
            return
        text = data.strip()
        if text:
            self.groups[self._current]["text"].append(text)


def lines_from_html_receipt(markup: str) -> list[dict[str, Any]]:
    """Parse article spans from Lidl htmlPrintedReceipt."""
    blob = _decode_html_blob(markup)
    lines = _rows_from_article_groups(_article_groups_from_parser(blob))
    if lines:
        return lines
    lines = _rows_from_article_groups(_article_groups_from_regex(blob))
    if lines:
        return lines
    return _lines_from_preformatted_receipt(blob)


def _decode_html_blob(markup: str) -> str:
    text = markup.strip()
    if not text:
        return text
    decoded = _decode_binary_html(text)
    if decoded != text:
        text = decoded
    for _ in range(2):
        if re.search("<[a-zA-Z]", text):
            return text
        unescaped = html.unescape(text)
        if unescaped == text:
            return text
        text = unescaped
    return text


def _decode_binary_html(text: str) -> str:
    compact = "".join(text.split())
    if len(compact) < 80 or not re.fullmatch("[A-Za-z0-9+/]+=*", compact):
        return text
    try:
        raw = base64.b64decode(compact, validate=True)
    except ValueError, InvalidOperation:
        return text
    if raw[:2] == b"\x1f\x8b":
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                raw = stream.read(250001)
                if len(raw) > 250000:
                    return ""
        except OSError, EOFError:
            return text
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError:
        return text
    if "<" in decoded:
        return decoded
    return text


def _article_groups_from_parser(markup: str) -> list[dict[str, Any]]:
    parser = _ArticleSpanParser()
    parser.feed(markup)
    parser.close()
    return [parser.groups[key] for key in parser.order]


def _article_groups_from_regex(markup: str) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    anon = 0
    for match in _OPEN_TAG.finditer(markup):
        raw_attrs = match.group(2) or ""
        attrs = {
            name.lower(): html.unescape(quoted or single or unquoted or "")
            for name, quoted, single, unquoted in _SPAN_ATTR.findall(raw_attrs)
        }
        classes = attrs.get("class", "").lower().split()
        html_id = attrs.get("id", "")
        is_article = (
            "article" in classes
            or bool(attrs.get("data-art-id"))
            or html_id.lower().startswith("purchase_list_line_")
        )
        if not is_article:
            continue
        key = html_id or f"anon-{anon}"
        if not html_id:
            anon += 1
        group = groups.get(key)
        if group is None:
            group = {"attrs": {}, "text": []}
            groups[key] = group
            order.append(key)
        stored = group["attrs"]
        for name, value in attrs.items():
            if value:
                stored[name] = value
    return [groups[key] for key in order]


def _rows_from_article_groups(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    pending: tuple[dict[str, Any], bool] | None = None
    discount_line = None
    for group in groups:
        attrs = group["attrs"]
        texts = group["text"]
        text = " ".join(texts)
        classes = attrs.get("class", "").lower().split()
        code = attrs.get("data-art-id")
        if group.get("summary"):
            pending = discount_line = None
            continue
        if "discount" in classes:
            pending = None
            amount = _discount_amount(text)
            if (
                discount_line
                and amount is not None
                and (not code or code == discount_line.get("codeInput"))
            ):
                line = discount_line
                gross = _as_float_text(line.get("originalAmount") or "")
                prior = line.get("htmlDiscountMinor", 0)
                if gross is not None and gross * 100 >= prior + amount:
                    line["htmlDiscountMinor"] = prior + amount
            continue
        if not (code or "article" in classes):
            pending = discount_line = None
            continue
        match = AMOUNT.fullmatch(text)
        quantity = (attrs.get("data-art-quantity") or "").strip()
        unit = (attrs.get("data-unit-price") or "").strip()
        row: dict[str, Any] = {"codeInput": code}
        if match:
            qty, kg, price, total, vat = match.groups()
            row.update(
                quantity=qty.replace(",", "."),
                isWeight=bool(kg),
                currentUnitPrice=price.replace(",", "."),
                originalAmount=total.replace(",", "."),
                vat=vat,
            )
        else:
            name = (attrs.get("data-art-description") or "").strip()
            row["name"] = name or _name_from_article_texts(texts)
            qty_num = _as_float_text(quantity)
            row.update(
                quantity=quantity.replace(",", ".") or None,
                currentUnitPrice=unit or None,
                originalAmount=_html_line_total(texts),
                isWeight=qty_num is not None and qty_num != int(qty_num),
            )
        numeric = match is not None
        if (
            pending
            and pending[1] != numeric
            and code
            and pending[0]["codeInput"] == code
        ):
            before = pending[0]
            amounts, named = (row, before) if numeric else (before, row)
            if all(
                not named.get(key)
                or _as_float_text(named[key]) == _as_float_text(amounts[key])
                for key in ("quantity", "currentUnitPrice", "originalAmount")
            ):
                before.update(named | amounts | {"name": named["name"]})
                # The completed pair can receive a following discount.
                pending = None
                discount_line = before
                continue
        if row.get("name") or code:
            lines.append(row)
            pending = (row, numeric)
            discount_line = row
    return lines


def _name_from_article_texts(texts: list[str]) -> str:
    for text in texts:
        if _MONEY_TEXT.fullmatch(text) or _TAX_LETTER.fullmatch(text):
            continue
        if text:
            return text
    return ""


def _html_line_total(texts: list[str]) -> str | None:
    match = re.search(
        r"(?:^|\s)([-+]?\d+[.,]\d{1,2})(?:\s+[A-Z]\d{0,2})?$",
        " ".join(texts),
    )
    return match[1] if match else None


def _lines_from_preformatted_receipt(markup: str) -> list[dict[str, Any]]:
    text = re.sub("(?is)<style.*?>.*?</style>", " ", markup)
    text = re.sub("<br\\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub("</p>", "\n", text, flags=re.IGNORECASE)
    text = re.sub("<[^>]+>", " ", text)
    text = html.unescape(text)
    lines: list[dict[str, Any]] = []
    for raw in text.splitlines():
        row_text = " ".join(raw.split())
        match = _PRE_LINE.match(raw.rstrip()) or _PRE_LINE.match(row_text)
        if not match:
            continue
        name = match.group("name").strip(" .")
        if len(name) < 3 or _SKIP_PRE_NAME.match(name):
            continue
        amount = match.group("amount")
        lines.append(
            {
                "name": name,
                "quantity": None,
                "originalAmount": amount.replace(",", "."),
                "isWeight": False,
            }
        )
    return lines


def _as_float_text(value: str) -> Decimal | None:
    text = value.strip().replace(" ", "").replace(",", ".")
    try:
        number = Decimal(text)
        return number if number.is_finite() else None
    except ValueError, InvalidOperation:
        return None


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes"}
    return False


def store_id_from_payloads(*payloads: Any) -> str | None:
    """Pick a Lidl store id from ticket list/detail payloads."""
    for payload in payloads:
        if not isinstance(payload, dict):
            continue
        for key in ("storeID", "storeId", "store_id"):
            value = payload.get(key)
            if value:
                return str(value)
        store = payload.get("store")
        if isinstance(store, dict):
            for key in ("id", "storeId", "storeKey"):
                value = store.get(key)
                if value:
                    return str(value)
        vendor = payload.get("vendor")
        if isinstance(vendor, dict):
            for key in ("id", "storeId", "storeKey"):
                value = vendor.get(key)
                if value:
                    return str(value)
    return None


def flatten_promotions(payload: Any) -> list[dict[str, Any]]:
    """Flatten promotionslist sections into a list of promotion dicts."""
    if isinstance(payload, dict):
        for key in ("data", "result", "payload"):
            nested = payload.get(key)
            if (
                isinstance(nested, (dict, list))
                and "sections" not in payload
                and ("promotions" not in payload)
            ):
                return flatten_promotions(nested)
        if isinstance(payload.get("sections"), list):
            sections = payload["sections"]
        elif isinstance(payload.get("promotions"), list) or isinstance(
            payload.get("items"), list
        ):
            sections = [payload]
        else:
            return []
    elif isinstance(payload, list):
        sections = payload
    else:
        return []
    promotions: list[dict[str, Any]] = []
    for section in sections:
        if (
            isinstance(section, dict)
            and ("id" in section or "promotionId" in section)
            and ("promotions" not in section)
            and ("items" not in section)
        ):
            promotions.append(section)
            continue
        if not isinstance(section, dict):
            continue
        section_name = section.get("name")
        items = section.get("promotions") or section.get("items") or []
        if not isinstance(items, list):
            continue
        for item in items:
            promo = item
            if isinstance(item, dict) and isinstance(item.get("promotion"), dict):
                promo = {
                    **{key: value for key, value in item.items() if key != "promotion"},
                    **item["promotion"],
                }
            if not isinstance(promo, dict):
                continue
            row = dict(promo)
            if section_name and "section" not in row:
                row["section"] = section_name
            promotions.append(row)
    return promotions


def discount_text(discount: Any) -> str | None:
    if isinstance(discount, str) and discount.strip():
        return discount.strip()
    if not isinstance(discount, dict):
        return None
    for key in ("title", "description", "value", "text"):
        value = discount.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def validity_field(validity: Any, key: str) -> str | None:
    if isinstance(validity, dict):
        value = validity.get(key)
        if value is None:
            return None
        return str(value)
    return None


_UNACTIVATABLE_TYPES = frozenset(
    {"ASSIGNABLE", "ASSIGNABLEPROMOTION", "OFFER", "PRIZE"}
)
_SESSION_CHANNELS = frozenset({"SSC", "SCO"})
_OTHER_STORE_SECTIONS = frozenset({"OTHERSTORES", "VENDINGOTHERSTORES"})


def _promo_type_key(value: Any) -> str:
    if value is None:
        return ""
    return "".join((ch for ch in str(value).upper() if ch.isalnum()))


def _has_article_groups(item: dict[str, Any]) -> bool:
    groups = item.get("groups")
    return isinstance(groups, list) and bool(groups)


def _levels_locked(item: dict[str, Any]) -> bool:
    levels = item.get("levels")
    if isinstance(levels, dict):
        return _as_bool(levels.get("isLocked"))
    if isinstance(levels, list):
        return any(
            (
                isinstance(level, dict) and _as_bool(level.get("isLocked"))
                for level in levels
            )
        )
    return False


def _has_navigation(item: dict[str, Any]) -> bool:
    url = item.get("navigationURL")
    if isinstance(url, str) and url.strip():
        return True
    ecom = item.get("ecommerceNav")
    return isinstance(ecom, dict) and any(ecom.values())


def _channel_keys(*values: Any) -> set[str]:
    keys: set[str] = set()
    for value in values:
        if isinstance(value, str):
            key = _promo_type_key(value)
            if key:
                keys.add(key)
        elif isinstance(value, list):
            keys.update(_channel_keys(*value))
    return keys


def _is_session_coupon(item: dict[str, Any], section: str | None) -> bool:
    return bool(
        _channel_keys(section, item.get("channel"), item.get("channels"))
        & _SESSION_CHANNELS
    )


def _is_other_store_coupon(item: dict[str, Any], section: str | None) -> bool:
    return bool(
        _channel_keys(section, item.get("channel"), item.get("channels"))
        & _OTHER_STORE_SECTIONS
    )


@dataclass
class Coupon:
    """A Lidl Plus promotion from the coupons list."""

    coupon_id: str
    promotion_id: str | None = None
    title: str | None = None
    section: str | None = None
    promo_type: str | None = None
    channel: str | None = None
    is_activated: bool = False
    is_processing: bool = False
    apologize: bool = False
    is_redeemed: bool = False
    is_locked: bool = False
    needs_selection: bool = False
    has_navigation: bool = False
    session_only: bool = False
    other_store: bool = False
    discount: str | None = None
    valid_from: str | None = None
    valid_to: str | None = None

    def can_activate(self) -> bool:
        """True only for one-tap store coupons the API can activate."""
        if (
            not self.coupon_id
            or self.is_activated
            or self.apologize
            or self.is_processing
            or self.is_redeemed
            or self.is_locked
            or self.needs_selection
            or self.has_navigation
            or self.session_only
            or self.other_store
        ):
            return False
        type_key = _promo_type_key(self.promo_type)
        if type_key in _UNACTIVATABLE_TYPES:
            return False
        return True

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> Coupon | None:
        raw_id = item.get("id") or item.get("promotionId")
        if not raw_id:
            return None
        availability = (
            item.get("availability")
            if isinstance(item.get("availability"), dict)
            else {}
        )
        promo_type = item.get("type")
        channel = item.get("channel")
        section = str(item["section"]) if item.get("section") else None
        return cls(
            coupon_id=str(raw_id),
            promotion_id=str(item["promotionId"]) if item.get("promotionId") else None,
            title=item.get("title"),
            section=section,
            promo_type=str(promo_type) if promo_type else None,
            channel=str(channel) if channel else None,
            is_activated=_as_bool(item.get("isActivated")),
            is_processing=_as_bool(item.get("isProcessing")),
            apologize=_as_bool(availability.get("apologizeStatus")),
            is_redeemed=_as_bool(item.get("isRedeemed")),
            is_locked=_levels_locked(item),
            needs_selection=_has_article_groups(item),
            has_navigation=_has_navigation(item),
            session_only=_is_session_coupon(item, section),
            other_store=_is_other_store_coupon(item, section),
            discount=discount_text(item.get("discount")),
            valid_from=validity_field(item.get("validity"), "start"),
            valid_to=validity_field(item.get("validity"), "end"),
        )


PARSER_VERSION = 3
AMOUNT = re.compile(
    r"([-+]?\d+(?:[.,]\d+)?)\s*(kg)?\s*[*x×]\s*([-+]?\d+(?:[.,]\d+)?)\s+([-+]?\d+[.,]\d{1,2})\s*([A-Z]\d{0,2})?",
    re.I,
)


def _discount_amount(text):
    from ...core.models import money

    match = re.search(r"[-−]\s*(\d+[.,]\d{2})\s*(?:PLN|zł)?$", text)
    return money(match[1]) if match else None


def printed_adjustments(data):
    from ...core.models import money

    blob = _find_html_printed_receipt(data)
    if not blob:
        return None, None
    discounts = []
    packaging = []
    for group in _article_groups_from_parser(_decode_html_blob(blob)):
        attrs = group["attrs"]
        text = " ".join(group["text"])
        if (
            not group.get("summary")
            and "discount" in attrs.get("class", "").lower().split()
        ):
            if (amount := _discount_amount(text)) is not None:
                discounts.append(amount)
        if not group.get("summary"):
            continue
        label = text.casefold()
        if (
            re.search(r"opakowa|packaging", label)
            and re.search(r"zwrot|return", label)
            and re.search(r"razem|suma|łącznie|total|saldo", label)
        ):
            match = re.search(r"([+−-]?\s*\d+[.,]\d{2})\s*(?:PLN|zł)?$", text)
            if match:
                packaging.append(money(match[1].replace("−", "-")))
    return sum(discounts) if discounts else None, packaging[0] if len(
        packaging
    ) == 1 else None


def line_discount(line):
    from ...core.models import money

    if "htmlDiscountMinor" in line:
        return line["htmlDiscountMinor"]
    amount = money(line.get("totalDiscount"))
    if amount is not None:
        return abs(amount)
    discounts = line.get("discounts")
    if isinstance(discounts, list) and discounts:
        amounts = [
            money(item.get("amount")) for item in discounts if isinstance(item, dict)
        ]
        if len(amounts) == len(discounts) and all(
            value is not None for value in amounts
        ):
            return sum(abs(value) for value in amounts)
    return None
