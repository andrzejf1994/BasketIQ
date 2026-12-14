# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""Keycloak PKCE + SMS login and token refresh."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import aiohttp

from ..transport import check_rate
from .const import AUTH_BASE, CLIENT_ID, KEYCLOAK_USER_AGENT, REALM, REDIRECT_URI
from .exceptions import BiedronkaAuthError, BiedronkaCannotConnect

TOKEN_URL = f"{AUTH_BASE}/realms/{REALM}/protocol/openid-connect/token"
AUTH_URL = f"{AUTH_BASE}/realms/{REALM}/protocol/openid-connect/auth"
_MAX_REDIRECTS = 12


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def generate_pkce() -> tuple[str, str]:
    """Return (code_verifier, code_challenge) for S256 PKCE."""
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return (verifier, challenge)


def jwt_payload(token: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) < 2:
        return {}
    padded = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
    except ValueError, json.JSONDecodeError:
        return {}


def authorization_url(challenge: str) -> str:
    """Keycloak authorize URL for the CMA20 public client."""
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return f"{AUTH_URL}?{urlencode(params)}"


def auth_code_from_redirect(value: str) -> str:
    """Extract the OAuth code from an app:// redirect or a raw code."""
    raw = value.strip().strip('"').strip("'")
    if not raw:
        raise BiedronkaAuthError("missing_auth_code")
    app_idx = raw.find("app://")
    if app_idx >= 0:
        raw = raw[app_idx:].split()[0].rstrip(".,;\"'")
    if "://" in raw or raw.startswith("app:") or "code=" in raw:
        return _code_from_redirect(raw)
    return raw


class KeycloakLogin:
    """Browser-less Keycloak session for the CMA20 client."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self.verifier: str | None = None
        self.auth_url: str | None = None
        self._form_action: str | None = None
        self._form_inputs: dict[str, str] = {}
        self._owns_session = False

    async def close(self) -> None:
        if self._owns_session and (not self._session.closed):
            await self._session.close()

    def prepare(self) -> str:
        """Generate PKCE and return the authorize URL (no HTTP yet)."""
        if not self.verifier or not self.auth_url:
            self.verifier, challenge = generate_pkce()
            self.auth_url = authorization_url(challenge)
        return self.auth_url

    async def exchange_code(self, code: str, verifier: str) -> dict[str, str]:
        data = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "code": code,
            "code_verifier": verifier,
        }
        return await self._token_request(data)

    async def _token_request(self, data: dict[str, str]) -> dict[str, str]:
        try:
            async with self._session.post(
                TOKEN_URL,
                data=data,
                allow_redirects=False,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": KEYCLOAK_USER_AGENT,
                },
            ) as resp:
                check_rate(resp)
                payload = await resp.json(content_type=None)
                if resp.status >= 500:
                    raise BiedronkaCannotConnect("server error")
                if resp.status >= 300:
                    raise BiedronkaAuthError("token_rejected")
        except TimeoutError as err:
            raise BiedronkaCannotConnect("timeout") from err
        except aiohttp.ClientError as err:
            raise BiedronkaCannotConnect("connection failed") from err
        access = payload.get("access_token")
        refresh = payload.get("refresh_token")
        if not access or not refresh:
            raise BiedronkaAuthError("token_rejected")
        return {"access_token": access, "refresh_token": refresh}


async def refresh_tokens(
    session: aiohttp.ClientSession, refresh_token: str
) -> dict[str, str]:
    """Refresh using the public CMA20 client (no secret)."""
    data = {
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "refresh_token": refresh_token,
    }
    try:
        async with session.post(
            TOKEN_URL,
            data=data,
            allow_redirects=False,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": KEYCLOAK_USER_AGENT,
            },
        ) as resp:
            check_rate(resp)
            if resp.status >= 500:
                raise BiedronkaCannotConnect(f"http_{resp.status}", status=resp.status)
            if resp.status >= 300:
                raise BiedronkaAuthError("token_rejected", status=resp.status)
            payload = await resp.json(content_type=None)
    except TimeoutError as err:
        raise BiedronkaCannotConnect("timeout") from err
    except aiohttp.ClientError as err:
        raise BiedronkaCannotConnect("connection failed") from err
    if not isinstance(payload, dict):
        raise ValueError("invalid_token_response")
    access = payload.get("access_token")
    refresh = payload.get("refresh_token") or refresh_token
    if not access:
        raise BiedronkaAuthError("token_rejected")
    return {"access_token": access, "refresh_token": refresh}


def _code_from_redirect(url: str) -> str:
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    if not query.get("code") and parsed.fragment:
        query = parse_qs(parsed.fragment)
    code = (query.get("code") or [None])[0]
    if not code:
        raise BiedronkaAuthError("missing_auth_code")
    return code
