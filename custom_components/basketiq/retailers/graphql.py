"""Small fixed-destination GraphQL transport, never an arbitrary query service."""

import asyncio
import json
from urllib.parse import urlencode

from yarl import URL

from .documents import bounded
from .transport import check_rate

ACTION = "https://gateway.action.com/api/gateway"
SUPER = "https://super-account.spapp.zabka.pl/"
ZAPPKA = "https://api.spapp.zabka.pl/"


class LoginRequired(Exception):
    """No supported renewal is available."""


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
            code = (err.get("extensions") or {}).get("code")
            if (
                code in ("PERSISTED_QUERY_NOT_FOUND", "PERSISTED_QUERY_NOT_SUPPORTED")
                or err.get("message") == "PersistedQueryNotFound"
            ):
                raise ValueError("operation_unavailable")
            if code == "UNAUTHENTICATED":
                raise LoginRequired("unauthorized")
        raise ValueError("partial_graphql" if response.get("data") else "graphql_error")
    if not isinstance(response.get("data"), dict):
        raise ValueError("invalid_response")
    return response["data"]


async def execute(session, endpoint, operation, token=None, *, read=False):
    if endpoint not in (ACTION, SUPER, ZAPPKA):
        raise ValueError("unsupported_authorization")
    headers = {"Accept": "application/graphql-response+json, application/json"}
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
        check_rate(response)
        if response.status in (401, 403):
            raise LoginRequired("unauthorized")
        if response.status != 200:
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
        return extract(data)
