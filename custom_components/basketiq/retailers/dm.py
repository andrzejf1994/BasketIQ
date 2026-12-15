"""Polish dm customer login and on-demand purchase history."""

import asyncio
import secrets
from email.utils import formatdate
from html.parser import HTMLParser
from http.cookies import SimpleCookie
from time import time
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

from aiohttp import ClientError, ClientSession, ClientTimeout, CookieJar
from yarl import URL

from ..core.models import Product, Receipt, money
from .cursors import anchor
from .documents import bounded, pdf_document, request, segment
from .lidl_plus.auth import generate_pkce, jwt_payload
from .transport import check_rate

ISSUER = "https://signin.dm.pl/dm-pl"
REDIRECT = "https://account.dm.pl/callback"
PURCHASES = "https://account.dm.pl/purchases"
CAPTURE = PURCHASES + "#basketiq-sso-capture"
COOKIE_NAMES = (
    "__authnSSO.0ac56b0fdf6b4a2959556bd7ba6d317a312d6b5d",
    "_authnSSO.0ac56b0fdf6b4a2959556bd7ba6d317a312d6b5d",
    "_sessionid",
    "sessionid",
    "browserState",
    "ssm",
)
# Wait for the official website to complete its login without forcing navigation.
# The same rule also matches the manual fragment if the normal load was missed.
WAIT = {
    "event": "navigation",
    "url_prefixes": [PURCHASES],
    "cookies": list(COOKIE_NAMES),
}
AUTHORIZE = ISSUER + "/oauth-authorize"
AUTH_PAGES = {
    AUTHORIZE,
    ISSUER + "/authentication",
    ISSUER + "/authentication/web-login",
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


def capture_session(captured):
    values = captured.get("cookies")
    if captured.get("url") not in (PURCHASES, CAPTURE) or not isinstance(values, dict):
        raise Expired("invalid_auth")
    if any(not valid_cookie(values.get(name)) for name in COOKIE_NAMES):
        raise Expired("invalid_auth")
    # Companion 0.1.1 returns values only. Keep the observed host-only scope.
    return {name: {"value": values[name]} for name in COOKIE_NAMES}


def valid_cookie(value):
    return (
        isinstance(value, str)
        and 0 < len(value) <= 32768
        and all(32 < ord(char) < 127 for char in value)
    )


class SilentForm(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.forms = []
        self.fields = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.fields = None
            if (attrs.get("method") or "").lower() == "post" and urljoin(
                self.url, attrs.get("action") or ""
            ) == AUTHORIZE:
                self.fields = {}
                self.forms.append(self.fields)
        elif (
            tag == "input"
            and self.fields is not None
            and (attrs.get("type") or "").lower() == "hidden"
        ):
            name = attrs.get("name")
            if name in self.fields:
                raise ValueError("invalid_response")
            self.fields[name] = attrs.get("value")

    def handle_endtag(self, tag):
        if tag == "form":
            self.fields = None


async def silent_code(session, url, expected_state):
    fields = None
    headers = {}
    for _ in range(8):
        parsed = urlsplit(url)
        target = parsed._replace(query="", fragment="").geturl()
        if target == REDIRECT and not parsed.fragment:
            params = parse_qs(parsed.query, keep_blank_values=True)
            if params.get("state") != [expected_state]:
                raise ValueError("invalid_response")
            if params.get("error") in (
                ["login_required"],
                ["interaction_required"],
                ["consent_required"],
            ):
                raise Expired("unauthorized")
            codes = params.get("code", [])
            if "error" in params or len(codes) != 1 or not codes[0]:
                raise ValueError("invalid_response")
            return codes[0]
        if target not in AUTH_PAGES or parsed.fragment:
            raise ValueError("invalid_response")
        if target.endswith("/web-login"):
            raise Expired("unauthorized")
        async with session.request(
            "POST" if fields is not None else "GET",
            url,
            data=fields,
            headers=headers,
            allow_redirects=False,
        ) as response:
            check_rate(response)
            if response.status in (301, 302, 303, 307, 308):
                location = response.headers.get("Location")
                if not location or (
                    fields is not None and response.status in (307, 308)
                ):
                    raise ValueError("invalid_response")
                url, fields, headers = urljoin(url, location), None, {}
                continue
            if response.status == 401:
                raise Expired("unauthorized")
            if response.status != 200:
                raise ValueError(f"http_{response.status}")
            if fields is not None:
                raise ValueError("invalid_response")
            form = SilentForm(url)
            form.feed((await bounded(response)).decode(errors="replace"))
            if not form.forms or any(
                candidate.get("error_code")
                in ("login_required", "interaction_required", "consent_required")
                for candidate in form.forms
            ):
                raise Expired("unauthorized")
            if (
                len(form.forms) != 1
                or set(form.forms[0]) != {"token", "state"}
                or not all(form.forms[0].values())
            ):
                raise ValueError("invalid_response")
            fields = form.forms[0]
            headers = {"Origin": ISSUER, "Referer": url}
            url = AUTHORIZE
    raise ValueError("invalid_response")


async def renew_sso(api, cookies, expected=None):
    issuer = URL(AUTHORIZE)
    jar = CookieJar()
    for name in COOKIE_NAMES:
        record = cookies.get(name, {})
        value, expiry = record.get("value"), record.get("expiry")
        if not valid_cookie(value) or (expiry is not None and expiry <= time()):
            continue
        cookie = SimpleCookie()
        cookie[name] = value
        cookie[name]["path"] = "/"
        cookie[name]["secure"] = True
        if expiry is not None:
            cookie[name]["expires"] = formatdate(expiry, usegmt=True)
        jar.update_cookies(cookie, issuer)
    if not jar.filter_cookies(issuer):
        raise Expired("unauthorized")
    login = Login(api)
    url = (
        login.prepare()
        + "&"
        + urlencode({"prompt": "none", "nonce": secrets.token_urlsafe(24)})
    )
    try:
        async with ClientSession(
            cookie_jar=jar, timeout=ClientTimeout(total=25)
        ) as sso:
            code = await silent_code(sso, url, login.state)
        credentials = await login.exchange_code(code, login.verifier)
    except PermissionError:
        raise Expired("unauthorized") from None
    except ClientError:
        # aiohttp exceptions may embed the authorization URL or headers.
        raise ConnectionError("connection failed") from None
    if expected is not None and credentials["user_id"] != expected:
        raise Expired("account_mismatch")
    # Keep only the known host-only cookies and their actual absolute expiries.
    # aiohttp's public iterator exposes neither host-only nor absolute max-age.
    rotated = {
        morsel.key: {
            "value": morsel.value,
            "expiry": jar._expirations.get((issuer.host, "", morsel.key)),
        }
        for morsel in jar
        if morsel.key in COOKIE_NAMES
        and morsel["domain"] == issuer.host
        and morsel["path"] == "/"
        and (issuer.host, "", morsel.key) in jar._host_only_cookies
    }
    return {**credentials, "web_refresh_token": None, "sso_cookies": rotated}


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
        self.rejected = bool(data.get("login_required"))
        self.partial = False
        self.refresh_lock = asyncio.Lock()

    @property
    def expired(self):
        return self.rejected or time() >= self.data["expiry"] - 3

    @property
    def reauth_required(self):
        return self.expired and (
            self.rejected
            or not (self.data.get("sso_cookies") or self.data.get("web_refresh_token"))
        )

    async def ensure_token(self, *, force=False, previous=None):
        async with self.refresh_lock:
            if force and previous is not None and self.data is not previous:
                return
            await self._renew(force)

    async def _renew(self, force):
        if not force and not self.expired:
            return
        if "sso_cookies" in self.data and not self.rejected and self.save is not None:
            try:
                credentials = await renew_sso(
                    self.session, self.data["sso_cookies"], self.data["user_id"]
                )
            except Expired:
                self.rejected = True
                raise
            await self.save(credentials)
            self.data = {**self.data, **credentials}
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
            previous = self.data
            token = previous["access_token"]
            try:
                return await request(
                    self.session,
                    url,
                    headers={"Authorization": "Bearer " + token},
                    **kwargs,
                )
            except PermissionError:
                if attempt:
                    self.rejected = True
                    raise Expired("unauthorized") from None
                await self.ensure_token(force=True, previous=previous)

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
