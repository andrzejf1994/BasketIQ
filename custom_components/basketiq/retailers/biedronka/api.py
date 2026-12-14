# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""REST client for Biedronka v7 and v8 transaction endpoints."""

from __future__ import annotations

import asyncio
import json as json_lib
import re
import time
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import quote

import aiohttp

from ..documents import bounded, segment
from ..transport import check_rate
from .auth import jwt_payload, refresh_tokens
from .const import ACCEPT_LANGUAGE, API_APP_VERSION, API_BASE
from .exceptions import BiedronkaAuthError, BiedronkaCannotConnect, BiedronkaError

SaveTokens = Callable[[dict[str, str]], Awaitable[None]]
SaveAppVersion = Callable[[str], Awaitable[None]]
MIN_VERSION_HEADER = "min-supported-version-android"
_VERSION_IN_TEXT = re.compile("(\\d+(?:\\.\\d+)+)")


def version_tuple(version: str | None) -> tuple[int, ...] | None:
    """'2.24.0' -> (2, 24, 0); None for anything that is not a dotted number."""
    if not version or not re.fullmatch("\\d+(?:\\.\\d+)*", version.strip()):
        return None
    return tuple((int(part) for part in version.strip().split(".")))


def newest_version(*versions: str | None) -> str:
    """The highest valid version, never lower than the built-in one."""
    valid = [v.strip() for v in (API_APP_VERSION, *versions) if version_tuple(v)]
    return max(valid, key=lambda v: version_tuple(v) or ())


def required_version(headers: Any, body: str) -> str | None:
    """Minimum app version from a 426 response: header first, then the message."""
    header = headers.get(MIN_VERSION_HEADER) if headers is not None else None
    if isinstance(header, str) and version_tuple(header):
        return header.strip()
    match = _VERSION_IN_TEXT.search(body or "")
    return match.group(1) if match and version_tuple(match.group(1)) else None


def _loads_json(text: str) -> Any:
    """Parse a body as JSON even when the server omits application/json."""
    if not text:
        return None
    try:
        return json_lib.loads(text, parse_float=str)
    except json_lib.JSONDecodeError:
        return text


class BiedronkaApi:
    """Thin authenticated JSON client."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        access_token: str,
        refresh_token: str,
        save_tokens: SaveTokens | None = None,
        *,
        app_version: str | None = None,
        save_app_version: SaveAppVersion | None = None,
    ) -> None:
        self._session = session
        self._rotation = asyncio.Lock()
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._save_tokens = save_tokens
        self._app_version = newest_version(app_version)
        self._save_app_version = save_app_version

    @property
    def access_token(self) -> str:
        return self._access_token

    @property
    def refresh_token(self) -> str:
        return self._refresh_token

    @property
    def app_version(self) -> str:
        """App version sent as `User-Agent: Android/<version>`."""
        return self._app_version

    async def _upgrade_app_version(self, version: str | None) -> bool:
        """Adopt the version a 426 asked for. False when it would not help."""
        if not version or (version_tuple(version) or ()) <= (
            version_tuple(self._app_version) or ()
        ):
            return False
        self._app_version = version
        if self._save_app_version:
            await self._save_app_version(version)
        return True

    async def ensure_fresh_token(self) -> None:
        payload = jwt_payload(self._access_token)
        exp = payload.get("exp")
        if isinstance(exp, (int, float)):
            if exp - 60 > time.time():
                return
        await self._refresh()

    async def _refresh(self) -> None:
        previous = self._refresh_token
        async with self._rotation:
            if previous != self._refresh_token:
                return
            tokens = await refresh_tokens(self._session, self._refresh_token)
            if self._save_tokens:
                await self._save_tokens(tokens)
            self._access_token, self._refresh_token = (
                tokens["access_token"],
                tokens["refresh_token"],
            )

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        headers: dict[str, str] | None = None,
        version: int = 7,
        binary: bool = False,
        force_json: bool = False,
    ) -> Any:
        await self.ensure_fresh_token()
        return await self._request_once(
            method,
            path,
            params=params,
            json=json,
            extra_headers=headers,
            force_json=force_json,
            retry=True,
            version=version,
            binary=binary,
        )

    async def _request_once(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None,
        json: Any,
        extra_headers: dict[str, str] | None,
        force_json: bool,
        retry: bool,
        upgrade: bool = True,
        version: int = 7,
        binary: bool = False,
    ) -> Any:
        if version not in (7, 8):
            raise ValueError("invalid_response")
        base = API_BASE.rsplit("/", 1)[0] + f"/v{version}"
        url = f"{base}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "User-Agent": f"Android/{self._app_version}",
            "Accept-Language": ACCEPT_LANGUAGE,
            "Accept": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)
        try:
            async with self._session.request(
                method,
                url,
                params=params,
                json=json,
                headers=headers,
                allow_redirects=False,
            ) as response:
                check_rate(response)
                if response.status == 401 and retry:
                    await self._refresh()
                    return await self._request_once(
                        method,
                        path,
                        params=params,
                        json=json,
                        extra_headers=extra_headers,
                        force_json=force_json,
                        retry=False,
                        upgrade=upgrade,
                        version=version,
                        binary=binary,
                    )
                if response.status == 401:
                    raise BiedronkaAuthError("unauthorized", status=401)
                if response.status == 426 and upgrade:
                    body = (await bounded(response, 64000)).decode(errors="replace")
                    if await self._upgrade_app_version(
                        required_version(response.headers, body)
                    ):
                        return await self._request_once(
                            method,
                            path,
                            params=params,
                            json=json,
                            extra_headers=extra_headers,
                            force_json=force_json,
                            retry=retry,
                            upgrade=False,
                            version=version,
                            binary=binary,
                        )
                    raise BiedronkaError("upgrade_required", status=426)
                if response.status == 204:
                    return None
                if response.status >= 300:
                    raise BiedronkaError(
                        f"http_{response.status}", status=response.status
                    )
                if binary:
                    if response.content_type not in (
                        "application/pdf",
                        "application/octet-stream",
                    ):
                        raise BiedronkaError("invalid_response")
                    return await bounded(response)
                # Some existing transaction endpoints send valid JSON as plain text.
                if response.content_type not in (
                    "application/json",
                    "text/json",
                    "text/plain",
                    "application/octet-stream",
                ) and not str(response.content_type).endswith("+json"):
                    raise BiedronkaError("invalid_response")
                return _loads_json((await bounded(response)).decode("utf-8-sig"))
        except TimeoutError as err:
            raise BiedronkaCannotConnect("timeout") from err
        except aiohttp.ClientError as err:
            raise BiedronkaCannotConnect("connection failed") from err

    async def users_me(self, refresh: bool = False) -> dict[str, Any]:
        return await self.request(
            "GET", "users/me/", params={"refresh": str(refresh).lower()}
        )

    async def transaction_read(self, path, **options):
        """Only transaction reads have v8 evidence. Retain the v7 baseline."""
        try:
            return await self.request("GET", path, version=8, **options)
        except BiedronkaError as error:
            if error.status not in (404, 405):
                raise
            return await self.request("GET", path, version=7, **options)

    async def transactions(self, page=1):
        return await self.transaction_read("transactions/", params={"page": page})

    async def archived(self, page=1):
        return await self.request(
            "GET", "transactions/archived/", params={"page": page}, version=8
        )

    async def transaction_details(self, transaction_id):
        return await self.transaction_read(f"transactions/{segment(transaction_id)}/")

    async def e_receipt(self, transaction_id, output_format="json"):
        return await self.transaction_read(
            f"transactions/{segment(transaction_id)}/e-receipt/",
            headers={"output-format": output_format},
            force_json=True,
        )

    async def receipt_pdf(self, transaction_id):
        return await self.request(
            "GET",
            f"transactions/{segment(transaction_id)}/receipt",
            version=8,
            binary=True,
        )

    async def dashboard(self) -> Any:
        return await self.request("GET", "dashboards/dashboard/")

    async def carousel(self, carousel_id: str) -> dict[str, Any]:
        return await self.request("GET", f"promos/carousels/{carousel_id}/")

    async def shakeomat_assets(self) -> Any:
        return await self.request("GET", "promos/shakeomats/")

    async def coupons(self) -> dict[str, Any]:
        return await self.request("GET", "promos/coupons/")

    async def loyalty_actions(self) -> Any:
        """Sticker / points campaigns ("Akcja" on the app's home screen)."""
        return await self.request("GET", "loyalty-actions/")

    async def wallets(self) -> Any:
        """Balances of the sticker / points wallets: perspectiv_id + balance."""
        return await self.request("GET", "users/me/wallets/")

    async def notifications(self) -> Any:
        """The app's inbox: {"notifications": [...], "meta": {...}}."""
        return await self.request("GET", "notifications/")

    async def wallet_history(self, wallet_id: str, end_date: str, page: int = 1) -> Any:
        """Sticker / points movements of a wallet: {"transactions", "expiring_funds"}.

        `end_date` is an ISO date-time with offset; the history goes back from it.
        """
        return await self.request(
            "GET",
            f"transactions/wallets/history/{wallet_id}/",
            params={"end_date": end_date, "page": page},
        )

    async def product_price(self, store_code: str, ean: str) -> Any:
        """Price card of a product in a store, as after scanning its barcode."""
        return await self.request("GET", f"products/price/{store_code}/{ean}/")

    async def product_stock(self, store_code: str, ean: str) -> Any:
        """Stock of a product in one store: code, city, street, coverage."""
        return await self.request("GET", f"products/stock/{store_code}/{ean}/")

    async def product_stock_nearby(
        self, ean: str, latitude: float, longitude: float, user_store: str | None
    ) -> Any:
        """Stock of a product in the stores around a point."""
        return await self.request(
            "POST",
            "products/stock/",
            json={
                "latitude": latitude,
                "longitude": longitude,
                "ean": ean,
                "user_store": user_store,
            },
        )

    async def product_search(self, query: str) -> Any:
        """Product names (and SAP numbers) matching a search phrase."""
        return await self.request("GET", f"products/search/{quote(query, safe='')}/")

    async def reveal_and_activate(self, offer_id: str) -> Any:
        return await self.request("PATCH", f"offers/{offer_id}/reveal-and-activate/")
