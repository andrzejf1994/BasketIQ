"""Polish dm customer login and on-demand purchase history."""

import asyncio
import secrets
from time import time
from urllib.parse import urlencode

from aiohttp import ClientError

from ..core.models import Product, Receipt, money
from .cursors import anchor
from .documents import pdf_document, request, segment
from .lidl_plus.auth import generate_pkce, jwt_payload

ISSUER = "https://signin.dm.pl/dm-pl"
REDIRECT = "https://account.dm.pl/callback"
WAIT = {
    "event": "http_redirect",
    "status_codes": [302, 303],
    "location_prefixes": [REDIRECT],
}
CLIENT = {"client_id": "nextaccount", "redirect_uri": REDIRECT}
HISTORY = "https://purchasehistory-prod.services.dmtech.com/v1/purchasehistory"
EBON = "https://ebon-prod.services.dmtech.com/api/customer/ebons/"
SHOP = "https://shopping.services.dmtech.com/"
CATALOG = (
    "product/tiles/PL/dans/",
    "product/purchase-history/PL/dans/",
    "availability/tiles/PL/",
    "availability/tiles/account/PL/",
)


def mobile_capabilities(fields):
    """Classify schema keys only. Never accept mobile credentials as web tokens."""
    user = {
        "id_token",
        "access_token",
        "refresh_token",
        "scope",
        "token_type",
        "expires_in",
    }
    app = user - {"id_token", "refresh_token"}
    return {
        "role": "user"
        if user <= fields
        else "application"
        if fields == app
        else "unknown",
        "independent_renewal": False,
        "authorization": "attestation_required",
        "coupons": "listing_unverified",
    }


class Expired(Exception):
    """Interactive login is required."""


def bearer(data, issued):
    if not isinstance(data, dict):
        raise Expired("invalid_token_response")
    if str(data.get("token_type", "Bearer")).lower() != "bearer" or data.get("cnf"):
        raise Expired("unsupported_authorization")
    token = data.get("access_token")
    if not isinstance(token, str) or not token:
        raise Expired("missing_access_token")
    if jwt_payload(token).get("cnf"):
        raise Expired("unsupported_authorization")
    try:
        expiry = issued + int(data.get("expires_in", 150))
    except TypeError, ValueError, OverflowError:
        raise Expired("invalid_token_response") from None
    if expiry <= time() + 3:
        raise Expired("invalid_token_response")
    return {"access_token": token, "expiry": expiry}


class Login:
    def __init__(self, session):
        self.session = session
        self.state = secrets.token_urlsafe(24)
        self.verifier, self.challenge = generate_pkce()

    def prepare(self):
        return (
            ISSUER
            + "/oauth-authorize?"
            + urlencode(
                dict(
                    **CLIENT,
                    state=self.state,
                    response_type="code",
                    scope="openid email roles customerId",
                    code_challenge=self.challenge,
                    code_challenge_method="S256",
                )
            )
        )

    async def exchange_code(self, code, verifier):
        issued = time()
        data = await request(
            self.session,
            ISSUER + "/oauth-token",
            method="POST",
            data=dict(
                **CLIENT,
                grant_type="authorization_code",
                code=code,
                code_verifier=verifier,
            ),
        )
        credentials = bearer(data, issued)
        # Only use identity returned directly by the TLS token endpoint.
        claims = jwt_payload(data.get("id_token") or credentials["access_token"])
        customer = claims.get("customerId") or claims.get("sub")
        if not customer:
            raise Expired("account_mismatch")
        refresh = data.get("refresh_token")
        return {
            **credentials,
            "user_id": str(customer),
            "web_refresh_token": refresh if isinstance(refresh, str) else None,
        }


def amount(value):
    if isinstance(value, dict):
        if value.get("currency", "PLN") != "PLN":
            raise ValueError("source_conflict")
        value = value.get("value", value.get("amount"))
    return money(value)


class Client:
    def __init__(self, session, data, save=None):
        self.session = session
        self.data = data
        self.save = save
        self.cache = {}
        self.rejected = False
        self.partial = False

    @property
    def expired(self):
        return self.rejected or time() >= self.data["expiry"] - 3

    @property
    def reauth_required(self):
        return self.expired and (
            self.rejected or not self.data.get("web_refresh_token")
        )

    async def ensure_token(self, *, force=False):
        if not force and not self.expired:
            return
        refresh = self.data.get("web_refresh_token")
        if (
            self.rejected
            or not isinstance(refresh, str)
            or not refresh
            or self.save is None
        ):
            raise Expired("unauthorized")
        issued = time()
        try:
            data = await request(
                self.session,
                ISSUER + "/oauth-token",
                method="POST",
                data=dict(
                    client_id=CLIENT["client_id"],
                    grant_type="refresh_token",
                    refresh_token=refresh,
                ),
            )
        except (PermissionError, ValueError) as exc:
            if not isinstance(exc, PermissionError) and str(exc) != "http_400":
                raise
            self.rejected = True
            raise Expired("unauthorized") from None
        try:
            credentials = bearer(data, issued)
            claims = jwt_payload(data.get("id_token") or credentials["access_token"])
            customer = claims.get("customerId") or claims.get("sub")
            if customer is not None and str(customer) != self.data["user_id"]:
                raise Expired("account_mismatch")
            rotated = data.get("refresh_token") or refresh
            if not isinstance(rotated, str):
                raise Expired("invalid_token_response")
        except Expired:
            self.rejected = True
            raise
        credentials["web_refresh_token"] = rotated
        await self.save(credentials)
        self.data = {**self.data, **credentials}

    async def get(self, url, **kwargs):
        await self.ensure_token()
        for attempt in range(2):
            try:
                return await request(
                    self.session,
                    url,
                    headers={"Authorization": "Bearer " + self.data["access_token"]},
                    **kwargs,
                )
            except PermissionError:
                if attempt or not self.data.get("web_refresh_token"):
                    self.rejected = True
                    raise Expired("unauthorized") from None
                await self.ensure_token(force=True)

    async def page(self, cursor):
        params = {"size": 20}
        if cursor:
            params["untilDateTimePlaced"] = cursor
        data = await self.get(HISTORY, params=params)
        rows = data["purchaseHistoryItems"]
        if not isinstance(rows, list) or len(rows) > 20:
            raise ValueError("invalid_response")
        more = data.get("hasMoreElements")
        self.partial = bool(
            data.get("ebonFailed")
            or data.get("orderHistoryFailed")
            or not isinstance(more, bool)
            or (more and not rows)
        )
        next_date = anchor(rows, "dateTimePlaced", cursor) if more else None
        return rows, next_date

    async def enrich(self, dans):
        pending = sorted(
            {d for d in dans if d.isdigit() and len(d) <= 20 and d not in self.cache}
        )
        for i in range(0, min(100, len(pending)), 20):
            batch = pending[i : i + 20]
            for endpoint in CATALOG:
                try:
                    result = await self.get(SHOP + endpoint + ",".join(batch))
                except ClientError, ValueError, TimeoutError:
                    continue
                entries = (
                    result
                    if isinstance(result, list)
                    else result.get(
                        "products", result.get("tiles", result.get("items", []))
                    )
                )
                if isinstance(entries, dict):
                    entries = list(entries.values())
                if not isinstance(entries, list):
                    continue
                for item in entries or []:
                    if not isinstance(item, dict):
                        continue
                    dan = str(item.get("dan", ""))
                    if dan in batch:
                        self.cache.setdefault(dan, {})[endpoint] = item

    async def detail(self, row):
        key = str(row["id"])
        raw = {"summary": row}
        paid = amount(row.get("totalAmount", row.get("totalPrice")))
        if row.get("currency", "PLN") != "PLN":
            raise ValueError("source_conflict")
        receipt = Receipt(
            key, row["dateTimePlaced"], "PLN", paid, [], raw, source="ebon"
        )
        if row["purchaseType"] != "MARKET":
            receipt.source = "order"
            return receipt
        url = EBON + segment(key)
        bon = await self.get(url)
        if str(bon.get("id")) != key or bon.get("currency", "PLN") != "PLN":
            raise ValueError("source_conflict")
        total = amount(bon.get("totalAmount"))
        if paid is not None and total is not None and paid != total:
            receipt.conflict = "total"
        receipt.total = paid if paid is not None else total
        receipt.savings = amount(bon.get("discount"))
        raw["detail"] = bon
        if bon.get("hasDownloadableReceipt") is True:
            try:
                raw.update(
                    await asyncio.to_thread(
                        pdf_document, await self.get(url + "/download", binary=True)
                    )
                )
            except ClientError, ValueError, TimeoutError:
                pass
        items = bon.get("bonItems") or []

        for item in items:
            dan = str(item["dan"]) if item.get("dan") is not None else None
            receipt.items.append(Product(item.get("description"), external=dan))
        return receipt
