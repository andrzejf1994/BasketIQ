"""Asynchronous adaptation of kaufland-cli (MIT)."""

import base64
import hashlib
import json
import secrets
import time
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlsplit

from .transport import check_rate

CIDAAS_BASE = "https://account.kaufland.com"
API_BASE = "https://p.crm-dynamics.schwarz"
USERINFO_URL = f"{CIDAAS_BASE}/users-srv/userinfo"
AUTHZ_PATH = "/authz-srv/authz"
TOKEN_PATH = "/token-srv/token"
LOGIN_PATH = "/pages-app/login"
LOGIN_ROUTE = "routes/$pages/login"

CIDAAS_CLIENT_ID = "fb1b425b-ab2f-4140-aef9-20263b6cfa49"
LOYALTY_CLIENT_ID = "88207bfc-780b-400d-92ee-893ae72dab40"
REDIRECT_URI = "com.kaufland.kaufland://oauth/callback"

OAUTH_VERSION = "1.5.22"
APP_VERSION = "6.17.1"

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)


class Unauthorized(Exception):
    pass


async def request(session, method, url, **kwargs):
    async with session.request(
        method, url, allow_redirects=False, timeout=30, **kwargs
    ) as response:
        check_rate(response)
        if response.status in (400, 401, 403):
            raise Unauthorized
        response.raise_for_status()
        location = response.headers.get("X-Remix-Redirect") or response.headers.get(
            "Location"
        )
        body = await response.text()
        return urljoin(url, location) if location else None, body


async def tokens(session, **form):
    _, body = await request(
        session,
        "POST",
        CIDAAS_BASE + TOKEN_PATH,
        data=dict(form, client_id=CIDAAS_CLIENT_ID, v=OAUTH_VERSION),
    )
    result = json.loads(body)
    return dict(
        access_token=result["access_token"],
        refresh_token=result.get("refresh_token") or form.get("refresh_token"),
        expiry=int(time.time()) + int(result.get("expires_in", 3600)),
    )


class Login:
    def __init__(self, session, country):
        self.session = session
        self.country = country
        self.headers = {"User-Agent": BROWSER_UA}

    async def begin(self, email, password):
        self.verifier = secrets.token_urlsafe(64)
        self.state = secrets.token_urlsafe(16)
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        shared = dict(
            ui_locales=self.country.lower() + "-" + self.country,
            v=OAUTH_VERSION,
            view_type="login",
        )
        self.url = (
            CIDAAS_BASE
            + AUTHZ_PATH
            + "?"
            + urlencode(
                dict(
                    shared,
                    client_id=CIDAAS_CLIENT_ID,
                    response_type="code",
                    redirect_uri=REDIRECT_URI,
                    code_challenge=challenge,
                    code_challenge_method="S256",
                    state=self.state,
                )
            )
        )
        location, _ = await request(self.session, "GET", self.url, headers=self.headers)
        rid = parse_qs(urlsplit(location).query)["requestId"][0]
        self.page = (
            CIDAAS_BASE
            + LOGIN_PATH
            + "?"
            + urlencode(dict(shared, requestId=rid, username_type="email"))
        )
        await request(self.session, "GET", self.page, headers=self.headers)
        self.form = dict(
            username=email,
            password=password,
            requestId=rid,
            usernameType="email",
            verificationType="",
            exchangeId="",
            resetRequestId="",
            action="login",
            code="",
        )
        return await self.submit("")

    async def submit(self, code):
        self.form["code"] = code
        redirect, body = await request(
            self.session,
            "POST",
            self.page + "&_data=" + quote(LOGIN_ROUTE, safe=""),
            headers={**self.headers, "Origin": CIDAAS_BASE, "Referer": self.page},
            data=self.form,
        )
        if not redirect:
            result = json.loads(body)
            if not result.get("success"):
                raise Unauthorized
            if any(
                result.get(key)
                for key in ("exchangeId", "otpFields", "verificationType")
            ):
                values = result.get("values") or {}
                self.form["action"] = values.get("action", "verify")
                for key in ("exchangeId", "verificationType"):
                    self.form[key] = result.get(key) or values.get(key, "")
                return None
        self.form.clear()
        for url in (redirect, self.url):
            for _ in range(10):
                if not url:
                    break
                if url.startswith(REDIRECT_URI + "?"):
                    params = parse_qs(urlsplit(url).query)
                    if params.get("state") != [self.state]:
                        raise Unauthorized
                    return await tokens(
                        self.session,
                        grant_type="authorization_code",
                        code=params["code"][0],
                        redirect_uri=REDIRECT_URI,
                        code_verifier=self.verifier,
                    )
                if not url.startswith(CIDAAS_BASE + "/"):
                    raise Unauthorized
                url, _ = await request(self.session, "GET", url, headers=self.headers)
        raise Unauthorized


class Kaufland:
    def __init__(self, session, data, save):
        self.session = session
        self.data = dict(data)
        self.save = save

    async def refresh(self):
        if not self.data.get("refresh_token"):
            raise Unauthorized
        update = await tokens(
            self.session,
            grant_type="refresh_token",
            refresh_token=self.data["refresh_token"],
        )
        self.data.update(update)
        await self.save(update)

    async def get(self, url, headers):
        if self.data["expiry"] <= time.time() + 60:
            await self.refresh()
        for attempt in range(2):
            try:
                _, body = await request(
                    self.session,
                    "GET",
                    url,
                    headers={
                        **headers,
                        "Accept": "application/json",
                        "Authorization": "Bearer " + self.data["access_token"],
                    },
                )
                return json.loads(body, parse_float=str)
            except Unauthorized:
                if attempt:
                    raise
                await self.refresh()

    async def profile(self):
        return await self.get(USERINFO_URL, {})

    async def page(self, offset):
        url = (
            API_BASE
            + "/api/v2/customers/"
            + quote(self.data["user_id"], safe="")
            + "/transactions?"
            + urlencode(
                dict(start=offset, limit=50, country=self.data["country"], version=2)
            )
        )
        result = await self.get(
            url,
            {
                "client-id": LOYALTY_CLIENT_ID,
                "app-platform": "Android",
                "app-version": APP_VERSION,
            },
        )
        while isinstance(result, dict):
            result = next(
                (
                    result[k]
                    for k in ("transactions", "items", "receipts", "results", "data")
                    if isinstance(result.get(k), (list, dict))
                ),
                None,
            )
        if not isinstance(result, list):
            raise ValueError("Invalid transactions")
        return result
