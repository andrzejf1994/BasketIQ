"""Żappka operations with a retailer-authorized provider integration."""

import asyncio
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from time import monotonic, time

from ..core.models import Coupon, clean
from ..core.policy import zero
from . import fiscal
from .documents import bounded, pdf_document, request, segment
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
DOCUMENT_ROOTS = {
    "DealDetails": "deal",
    "DealListing": "dealListing",
    "EPrints": "ePrints",
    "LoyaltyProgram": "loyaltyProgram",
    "UserProfileStatus": "userProfileStatus",
}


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
    if (
        not isinstance(field, dict)
        or field.get("currencyCode", field.get("currency")) != "PLN"
    ):
        return None
    scale = field.get("fractionDigits")
    value = field.get("amount", field.get("value"))
    if type(scale) is not int or not 0 <= scale <= 6 or type(value) is not int:
        return None
    number = Decimal(value).scaleb(2 - scale)
    return int(number) if number == number.to_integral_value() else None


def parse(row, raw):
    lines = []
    totals = {}
    bill = raw.get("fiscal") or {}
    for line in bill.get("lines", bill.get("body", [])):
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
    amount = minor(row.get("paymentAmount", row.get("total")))
    source_summary = {
        k: v for k, v in row.items() if k not in ("jsonUrl", "pdfUrl", "htmlUrl")
    }
    summary = dict(
        id=row["id"],
        date=row.get("createdAt", row.get("date")),
        total_price=None if amount is None else Decimal(amount) / 100,
    )
    receipt = fiscal.parse(
        summary, {"summary": source_summary, **raw}, lines, True, {}, totals
    )
    receipt.source = "partner" if raw else "mobile"
    if receipt.total is None:
        receipt.currency = None
    return receipt


class Authorization:
    """The registered provider owns SMS, attestation, app and partner grants."""

    def __init__(self, session, provider, data, save):
        self.session = session
        self.provider = provider
        self.data = dict(data)
        self.save = save
        self.check = None
        self.grants = {}

    async def app_check(self):
        if not self.check or self.check["expires"] <= time() + 60:
            proof = await self.provider.attest()
            if (
                not proof.get("value")
                or proof["expires"] <= time() + 60
                or proof["app_id"] != self.provider.app_id
            ):
                raise LoginRequired("unsupported_authorization")
            self.check = proof
        return self.check["value"]

    async def firebase(self, custom=None):
        if custom is None and self.data.get("firebase_expiry", 0) > time() + 60:
            return self.data["firebase_id"]
        issued = time()
        if custom:
            url = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken"
            body = {"json": {"token": custom, "returnSecureToken": True}}
        elif self.data.get("firebase_refresh"):
            url = "https://securetoken.googleapis.com/v1/token"
            body = {
                "data": {
                    "grant_type": "refresh_token",
                    "refresh_token": self.data["firebase_refresh"],
                }
            }
        else:
            raise LoginRequired("unauthorized")
        try:
            result = await request(
                self.session,
                url,
                method="POST",
                params={"key": self.provider.api_key},
                headers={"X-Firebase-AppCheck": await self.app_check()},
                **body,
            )
        except (ValueError, PermissionError) as exc:
            if isinstance(exc, PermissionError) or str(exc) == "http_400":
                raise LoginRequired("token_rejected") from None
            raise
        token = result.get("idToken") or result.get("id_token")
        refresh = result.get("refreshToken") or result.get("refresh_token")
        expires = issued + int(result.get("expiresIn") or result.get("expires_in") or 0)
        if (
            not token
            or not refresh
            or token == refresh
            or token == await self.app_check()
            or expires <= time() + 5
        ):
            raise LoginRequired("invalid_token_response")
        update = dict(
            firebase_id=token, firebase_refresh=refresh, firebase_expiry=expires
        )
        await self.save(update)
        self.data.update(update)
        self.grants.clear()
        return token

    async def grant(self, host):
        if host not in (ZAPPKA, PARTNER):
            raise LoginRequired("unsupported_authorization")
        user = await self.firebase()
        proof = await self.app_check()
        grant = self.grants.get(host)
        if not grant or grant["expires"] <= time() + 30:
            if host == ZAPPKA:
                grant = await self.provider.app_session(user, proof)
            else:
                app = await self.grant(ZAPPKA)
                grant = await self.provider.authorize_partner(app["value"], proof)
            if (
                grant.get("audience") != host
                or grant["expires"] <= time() + 5
                or not grant.get("value")
                or grant["value"] in (user, proof, self.data["firebase_refresh"])
                or host == PARTNER
                and grant["value"] in (user, self.grants[ZAPPKA]["value"])
            ):
                raise LoginRequired("unsupported_authorization")
            self.grants[host] = grant
        return grant

    async def identity(self):
        if not self.provider:
            raise LoginRequired("unsupported_authorization")
        identity = await self.provider.profile_id(
            await self.firebase(), await self.app_check()
        )
        if not identity or self.data.get("user_id", str(identity)) != str(identity):
            raise LoginRequired("account_mismatch")
        await self.grant(ZAPPKA)
        return str(identity)


class Client:
    def __init__(
        self, session, documents, credentials, *, deal_listing_id=None, auth=None
    ):
        self.auth = auth
        self.session = session
        self.documents = documents
        self.credentials = credentials
        self.deal_listing_id = deal_listing_id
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
        if self.documents is None:
            root = DOCUMENT_ROOTS.get(name)
            if root is None:
                raise ValueError("operation_unavailable")
            directory = Path(__file__).with_name("zabka_graphql")
            source = await asyncio.to_thread(
                (directory / f"{name}.graphql").read_text, encoding="utf-8"
            )
            op = Document(ZAPPKA, source, root)
        else:
            op = self.documents.get(name)
        if (
            not op
            or op.version != 1
            or not op.query.strip()
            or name not in OPERATIONS.get(op.host, ())
        ):
            raise ValueError("operation_unavailable")
        headers = {}
        if self.auth:
            self.credentials[op.host] = await self.auth.grant(op.host)
            headers = {"X-Firebase-AppCheck": await self.auth.app_check()}
        data = await execute(
            self.session,
            op.host,
            dict(operationName=name, variables=variables, query=op.query),
            self.token(op.host),
            extra_headers=headers,
        )
        if not isinstance(data.get(op.root), dict):
            raise ValueError("invalid_response")
        return data[op.root]

    async def page(self, cursor):
        data = await self.query("EPrints", **({"cursor": cursor} if cursor else {}))
        self.savings = clean(data.get("totalSavings"))
        return page(data, "ePrints", cursor)

    async def offers(self, zone):
        if not self.deal_listing_id:
            raise ValueError("operation_unavailable")
        cursor = None
        seen = set()
        results: dict[str, Coupon] = {}
        for _ in range(10):
            data = await self.query(
                "DealListing", dealListingId=self.deal_listing_id, cursor=cursor
            )
            deals, cursor = page(data, "deals", cursor)
            for deal in deals:
                if deal["id"] in results:
                    continue
                if len(results) >= 100:
                    raise ValueError("partial_history")
                detail = (await self.query("DealDetails", dealId=deal["id"]))["deal"]
                if detail["id"] != deal["id"]:
                    raise ValueError("source_conflict")
                coupon = detail.get("coupon") or {}
                promotion = coupon.get("targetPromotion") or {}
                price = coupon.get("price") or {}
                points = [
                    n
                    for n in (
                        deal.get("ployPrice"),
                        detail.get("ployPrice"),
                        price.get("pricePoints"),
                    )
                    if type(n) is int and n > 0
                ]
                results[deal["id"]] = Coupon(
                    str(deal["id"]),
                    promotion.get("name"),
                    "unknown",
                    "Deal",
                    promotion.get("validFrom"),
                    promotion.get("validUntil"),
                    products=tuple(
                        str(p["sku"])
                        for p in promotion.get("products") or []
                        if p.get("sku")
                    ),
                    metadata={
                        "points": max(points, default=None),
                        "blocked": "point_cost" if points else "unknown_cost",
                    },
                ).evaluate(zone)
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
        if self.auth:
            self.credentials[PARTNER] = await self.auth.grant(PARTNER)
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
            if response.status in (401, 403):
                raise LoginRequired("unauthorized")
            if response.status != 200 or response.content_type != mime:
                raise ValueError("invalid_response")
            body = await bounded(response)
        if fmt == "pdf":
            return await asyncio.to_thread(pdf_document, body)
        if fmt == "json":
            data = json.loads(body, parse_float=str)
            if (
                isinstance(data, dict)
                and isinstance(data.get("lines", data.get("body")), list)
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
                if self.auth:
                    self.auth.grants.pop(PARTNER, None)
                    raise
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
