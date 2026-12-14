"""Żappka adapter contract v1. Only synthetic operation documents are available.

No client identity, App Check integration or partner token exchange is bundled.
The injectable transport boundary intentionally has no live credential factory.
"""

import asyncio
import json
from dataclasses import dataclass
from decimal import Decimal
from time import monotonic, time

from ..core.models import Coupon, clean
from ..core.policy import zero
from . import fiscal
from .documents import bounded, pdf_document, segment
from .graphql import SUPER, ZAPPKA, LoginRequired, execute
from .transport import check_rate

OPERATIONS = {
    SUPER: {"SendCode", "SignIn", "GetProfile"},
    ZAPPKA: {
        "UserProfile",
        "UserProfileStatus",
        "LoyaltyProgram",
        "EPrints",
        "AppHomeFeed",
        "ContentFeed",
        "ZoneTree",
        "DealListing",
        "DealDetails",
        "OfferDetails",
        "AuthorizePartner",
    },
}
PARTNER = "https://eparagon.zabka.pl"


class Challenge:
    """Single use SMS verification, initiated only by an explicit user action."""

    def __init__(self, now=monotonic):
        self.now = now
        self.retry = 0
        self.sent = 0
        self.cancel()

    def cancel(self):
        self.challenge = None
        self.attempts = 0
        self.expiry = 0

    async def start(self, phone, send):
        if self.sent >= 3 or self.now() < self.retry or self.challenge:
            raise LoginRequired("challenge_limit")
        self.sent += 1
        self.retry = self.now() + 60
        self.challenge = await send(phone)
        self.expiry = self.now() + 180

    async def verify(self, code, sign_in):
        if not self.challenge or self.now() >= self.expiry or self.attempts >= 3:
            self.cancel()
            raise LoginRequired("challenge_expired")
        self.attempts += 1
        result = await sign_in(self.challenge, code)
        self.cancel()
        return result


@dataclass(frozen=True)
class Document:
    host: str
    query: str
    root: str
    version: int = 1


def classify(deal, detail, zone):
    """Dry run for the narrow fixture schema only. No mutation is registered."""
    why: str | None = "unknown_cost"
    price = detail.get("price") if isinstance(detail, dict) else None
    points = price.get("pricePoints") if isinstance(price, dict) else None
    ploy = deal.get("ployPrice")
    observed = [v for v in (points, ploy) if type(v) is int and v > 0]
    if observed:
        why = "point_cost"
    elif (
        zero(points)
        and zero(ploy)
        and isinstance(price, dict)
        and set(price) == {"pricePoints"}
        and set(deal) <= {"id", "title", "ployPrice"}
        and set(detail)
        <= {
            "id",
            "price",
            "isActivated",
            "isEligible",
            "requiresSelection",
            "start",
            "end",
            "products",
            "description",
        }
        and deal.get("id")
        and deal["id"] == detail.get("id")
        and detail.get("isActivated") is False
        and detail.get("isEligible") is True
        and detail.get("requiresSelection") is False
        and all(isinstance(detail.get(k), str) and detail[k] for k in ("start", "end"))
    ):
        why = None
    detail = detail if isinstance(detail, dict) else {}
    offer = Coupon(
        str(deal["id"]),
        deal.get("title"),
        "active" if detail.get("isActivated") is True else "available",
        "Deal",
        detail.get("start"),
        detail.get("end"),
        why is None,
        products=tuple(map(str, detail.get("products") or [])),
        metadata={
            "points": max(observed) if observed else 0 if not why else None,
            "blocked": why,
            "verified_zero": why is None,
            "description": detail.get("description"),
        },
    )
    return offer.evaluate(zone)


def minor(field):
    """Normalized PL fixture schema. Each amount must declare its own scale."""
    if not isinstance(field, dict) or field.get("currency") != "PLN":
        return None
    scale = field.get("fractionDigits")
    value = field.get("value")
    if type(scale) is not int or not 0 <= scale <= 6 or type(value) is not int:
        return None
    number = Decimal(value).scaleb(2 - scale)
    return int(number) if number == number.to_integral_value() else None


def parse(row, raw):
    lines = []
    totals = {}
    for line in (raw.get("fiscal") or {}).get("lines", []):
        for name, fields in (
            ("sellLine", ("price", "total")),
            ("discountVat", ("value",)),
            ("discountSummary", ("discounts",)),
            ("sumInCurrency", ("fiscalTotal", "totalWithPacks")),
        ):
            if isinstance(item := line.get(name), dict):
                data = {**item, **{k: minor(item.get(k)) for k in fields}}
                if name == "sumInCurrency":
                    totals = data
                else:
                    lines.append(
                        {"discountLine" if name == "discountVat" else name: data}
                    )
    amount = minor(row.get("total"))
    summary = dict(
        id=row["id"],
        date=row.get("date"),
        total_price=None if amount is None else Decimal(amount) / 100,
    )
    receipt = fiscal.parse(summary, {"summary": row, **raw}, lines, True, {}, totals)
    receipt.source = "partner" if raw else "mobile"
    if receipt.total is None:
        receipt.currency = None
    return receipt


class Client:
    def __init__(self, session, documents, credentials):
        self.session = session
        self.documents = documents
        self.credentials = credentials
        self.savings = None

    def token(self, host):
        item = self.credentials.get(host)
        if (
            not item
            or item["expires"] <= time() + 5
            or item["audience"] != host
            or not item["value"]
        ):
            raise LoginRequired("unsupported_authorization")
        if any(
            other != host and cred["value"] == item["value"]
            for other, cred in self.credentials.items()
        ):
            raise LoginRequired("unsupported_authorization")
        return item["value"]

    async def query(self, name, **variables):
        op = self.documents.get(name)
        if (
            not op
            or op.version != 1
            or not op.query.strip()
            or name not in OPERATIONS.get(op.host, ())
        ):
            raise ValueError("operation_unavailable")
        data = await execute(
            self.session,
            op.host,
            dict(operationName=name, variables=variables, query=op.query),
            self.token(op.host),
        )
        if not isinstance(data.get(op.root), dict):
            raise ValueError("invalid_response")
        return data[op.root]

    async def page(self, cursor):
        data = await self.query("EPrints", **({"cursor": cursor} if cursor else {}))
        self.savings = clean(data.get("totalSavings"))
        return page(data, "ePrints", cursor)

    async def offers(self, zone):
        cursor = None
        seen = set()
        results: dict[str, Coupon] = {}
        for _ in range(10):
            data = await self.query(
                "DealListing", **({"cursor": cursor} if cursor else {})
            )
            deals, cursor = page(data, "deals", cursor)
            for deal in deals:
                if deal["id"] in results:
                    continue
                if len(results) >= 100:
                    raise ValueError("partial_history")
                detail = await self.query("DealDetails", id=deal["id"])
                results[deal["id"]] = classify(deal, detail, zone)
            if cursor is None:
                return list(results.values())
            if cursor in seen:
                raise ValueError("invalid_pagination")
            seen.add(cursor)
        raise ValueError("partial_history")

    async def document(self, key, fmt):
        mime = {
            "json": "application/json",
            "pdf": "application/pdf",
            "html": "text/html",
        }[fmt]
        url = f"{PARTNER}/kill-bill/v2/bills/by-id/{segment(key)}/receipt.{fmt}"
        token = self.token(PARTNER)
        async with (
            asyncio.timeout(25),
            self.session.get(
                url,
                headers={"Authorization": "Bearer " + token},
                allow_redirects=False,
            ) as response,
        ):
            check_rate(response)
            if response.status != 200 or response.content_type != mime:
                raise ValueError("invalid_response")
            body = await bounded(response)
        if fmt == "pdf":
            return await asyncio.to_thread(pdf_document, body)
        if fmt == "json":
            data = json.loads(body, parse_float=str)
            if (
                isinstance(data, dict)
                and isinstance(data.get("lines"), list)
                and str(data.get("id", key)) == str(key)
            ):
                return {"fiscal": data}
        elif b"<html" in body.lower() and b"</html>" in body.lower():
            return {"detail": {"htmlPrintedReceipt": body.decode()}}
        raise ValueError("invalid_response")

    async def detail(self, row):
        raw = {}
        for fmt in ("json", "pdf", "html"):
            try:
                raw.update(await self.document(row["id"], fmt))
            except LoginRequired:
                break
            except ValueError, TimeoutError:
                continue
        return parse(row, raw)


def page(data, field, cursor):
    rows = data[field]
    after = data["pagination"]["cursor"]
    if (
        not isinstance(rows, list)
        or len(rows) > 100
        or (
            after is not None
            and (not isinstance(after, str) or not after or not rows or after == cursor)
        )
    ):
        raise ValueError("invalid_pagination")
    return rows, after
