"""Small fixed-destination GraphQL transport, never an arbitrary query service."""

import asyncio
import json
from urllib.parse import urlencode

from yarl import URL

from .documents import bounded
from .transport import RateLimited, check_rate

ACTION = "https://gateway.action.com/api/gateway"
SUPER = "https://super-account.spapp.zabka.pl/"
ZAPPKA = "https://api.spapp.zabka.pl/"


class LoginRequired(Exception):
    """No supported renewal is available."""

    status: int | None = None


class InvalidCursor(ValueError):
    """The provider rejected the supplied pagination checkpoint."""

    status: int | None = None


class ActionResponseError(ValueError):
    """Sanitized Action HTTP or GraphQL failure."""

    status: int | None = None


def extract_action(data):
    # A partial response still fails the required stage. Authentication codes
    # take priority when an envelope contains multiple errors.
    errors = data.get("errors") if isinstance(data, dict) else None
    if isinstance(errors, list):
        for error in errors:
            extensions = error.get("extensions") if isinstance(error, dict) else None
            if isinstance(extensions, dict) and extensions.get("code") in (
                "UNAUTHENTICATED",
                "TOKEN_EXPIRED",
                "INVALID_TOKEN",
            ):
                raise LoginRequired("unauthorized")
    return extract(data)


def extract(response):
    if not isinstance(response, dict):
        raise ValueError("invalid_response")
    errors = response.get("errors")
    if errors:
        if not isinstance(errors, list):
            raise ValueError("graphql_error")
        for err in errors:
            if not isinstance(err, dict):
                raise ValueError("graphql_error")
            info = err.get("extensions")
            if not isinstance(info, dict):
                info = {}
            code = info.get("code")
            if code in (
                "INVALID_CURSOR",
                "CURSOR_EXPIRED",
                "INVALID_OFFSET",
                "EXPIRED_CURSOR",
            ):
                raise InvalidCursor("invalid_cursor")
            if code in ("RATE_LIMITED", "TOO_MANY_REQUESTS", "RATE_LIMIT_EXCEEDED"):
                delay = info.get("retryAfter")
                raise RateLimited(
                    delay if type(delay) is int and 0 < delay <= 86400 else 60
                )
            if code in (
                "BAD_USER_INPUT",
                "GRAPHQL_VALIDATION_FAILED",
                "INTERNAL_SERVER_ERROR",
                "FORBIDDEN",
                "GRAPHQL_PARSE_FAILED",
            ):
                raise ValueError("graphql_" + code.lower())
            if (
                code in ("PERSISTED_QUERY_NOT_FOUND", "PERSISTED_QUERY_NOT_SUPPORTED")
                or err.get("message") == "PersistedQueryNotFound"
            ):
                raise ValueError("operation_unavailable")
            if code in ("UNAUTHENTICATED", "TOKEN_EXPIRED", "INVALID_TOKEN"):
                raise LoginRequired("unauthorized")
        raise ValueError("partial_graphql" if response.get("data") else "graphql_error")
    if not isinstance(response.get("data"), dict):
        raise ValueError("invalid_response")
    return response["data"]


async def execute(
    session, endpoint, operation, token=None, *, read=False, extra_headers=None
):
    if endpoint not in (ACTION, SUPER, ZAPPKA):
        raise ValueError("unsupported_authorization")
    action = endpoint == ACTION
    headers = {"Accept": "application/graphql-response+json, application/json"}
    if extra_headers and endpoint == ZAPPKA:
        headers.update(extra_headers)
    if endpoint == ACTION:
        headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Accept-Language": "pl-PL",
                "Api-Version": "1",
                "X-Client-App-Type": "consumer",
                "X-Client-Type": "app",
                "X-Client-OS": "iOS",
                "X-Client-Version": "1.137.0",
                "Apollographql-Client-Name": "app-iOS",
                "Apollographql-Client-Version": "1.137.0",
            }
        )
    if token:
        headers["Authorization"] = "Bearer " + token
    options = {"json": operation}
    if read:
        # Encode the three persisted-query parameters once, including opaque
        # offsets containing reserved URL characters. A bodyless Apollo request
        # needs a preflight header when the gateway enforces CSRF prevention.
        params = {
            "extensions": json.dumps(operation["extensions"], separators=(",", ":")),
            "operationName": operation["operationName"],
        }
        if "variables" in operation:
            params["variables"] = json.dumps(
                operation["variables"], separators=(",", ":")
            )
        query = urlencode(params)
        endpoint = URL(f"{endpoint}?{query}", encoded=True)
        headers["Apollo-Require-Preflight"] = "true"
        options = {}
    async with (
        asyncio.timeout(25),
        session.request(
            "GET" if read else "POST",
            endpoint,
            allow_redirects=False,
            headers=headers,
            **options,
        ) as response,
    ):
        try:
            return await decode(response, action)
        except (LoginRequired, InvalidCursor, RateLimited) as exc:
            if action:
                exc.status = response.status
            raise
        except ValueError as exc:
            if not action:
                raise
            failure = ActionResponseError(str(exc))
            failure.status = response.status
            raise failure from None


async def decode(response, action):
    check_rate(response)
    if response.status == 401 or response.status == 403 and not action:
        raise LoginRequired("unauthorized")
    if response.status not in ((200, 400, 403) if action else (200, 400)):
        raise ValueError(f"http_{response.status}")
    if response.content_type not in (
        "application/json",
        "application/graphql-response+json",
    ):
        raise ValueError("invalid_response")
    try:
        data = json.loads(await bounded(response), parse_float=str)
    except ValueError:
        raise ValueError("invalid_response") from None
    if response.status in (400, 403) and not (
        isinstance(data, dict) and data.get("errors")
    ):
        raise ValueError(f"http_{response.status}")
    return extract_action(data) if action else extract(data)
