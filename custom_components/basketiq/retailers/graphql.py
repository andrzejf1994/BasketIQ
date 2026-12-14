"""Small fixed-destination GraphQL transport, never an arbitrary query service."""

import asyncio
import json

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
    options = (
        {"json": operation}
        if not read
        else {
            "params": {
                k: v if isinstance(v, str) else json.dumps(v, separators=(",", ":"))
                for k, v in operation.items()
            }
        }
    )
    async with (
        asyncio.timeout(25),
        session.request(
            "GET" if read else "POST",
            endpoint,
            allow_redirects=False,
            headers={"Authorization": "Bearer " + token} if token else {},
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
