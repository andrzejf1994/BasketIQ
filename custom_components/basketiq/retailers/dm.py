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
        if str(data.get("token_type", "Bearer")).lower() != "bearer" or data.get("cnf"):
            raise Expired("unsupported_authorization")
        token = data.get("access_token")
        if not token:
            raise Expired("missing_access_token")
        # Only use identity returned directly by the TLS token endpoint.
        claims = jwt_payload(data.get("id_token") or token)
        customer = claims.get("customerId") or claims.get("sub")
        if not customer:
            raise Expired("account_mismatch")
        return dict(
            user_id=str(customer),
            access_token=token,
            expiry=issued + int(data.get("expires_in", 150)),
        )


def amount(value):
    if isinstance(value, dict):
        if value.get("currency", "PLN") != "PLN":
            raise ValueError("source_conflict")
        value = value.get("value", value.get("amount"))
    return money(value)


class Client:
    def __init__(self, session, data):
        self.session = session
        self.data = data
        self.cache = {}
        self.rejected = False
        self.partial = False

    @property
    def expired(self):
        return self.rejected or time() >= self.data["expiry"] - 3

    async def get(self, url, **kwargs):
        if self.expired:
            raise Expired("unauthorized")
        try:
            return await request(
                self.session,
                url,
                headers={"Authorization": "Bearer " + self.data["access_token"]},
                **kwargs,
            )
        except PermissionError:
            self.rejected = True
            raise Expired("unauthorized") from None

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
