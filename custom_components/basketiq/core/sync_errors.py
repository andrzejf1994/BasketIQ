"""Synchronization errors safe for logs, diagnostics and the Home Assistant UI."""

import re
from decimal import DecimalException
from math import ceil

from sqlalchemy.exc import SQLAlchemyError

from ..retailers.adapters import AUTH_ERRORS
from ..retailers.transport import RateLimited

_SAFE_CODES = {
    "account_mismatch",
    "incomplete_receipt",
    "invalid_pagination",
    "invalid_response",
    "uncertain_boundary",
    "invalid_grant",
    "invalid_auth",
    "invalid_client",
    "invalid_request",
    "temporarily_unavailable",
    "missing_access_token",
    "missing_refresh_token",
    "partial_history",
    "source_conflict",
    "missing_reward_identity",
    "unsupported_action",
    "graphql_error",
    "invalid_cursor",
    "graphql_bad_user_input",
    "graphql_graphql_validation_failed",
    "graphql_internal_server_error",
    "graphql_forbidden",
    "graphql_graphql_parse_failed",
    "operation_unavailable",
    "partial_graphql",
    "unsupported_authorization",
    "timeout",
    "connection failed",
    "unauthorized",
    "token_rejected",
    "upgrade_required",
    "invalid_token_response",
    "activation_unconfirmed",
    "ineligible_coupon",
}
HTTP_CODE = re.compile(r"http_([45][0-9]{2})")


class SyncBlocked(Exception):
    """The request did not start a new synchronization."""

    def __init__(self, reason, seconds=0):
        self.reason = reason
        self.seconds = ceil(seconds)
        message = {
            "busy": "Synchronization is already in progress",
            "unloaded": "Account is unavailable",
            "rate_limited": f"Retailer rate limit. Retry in {self.seconds} seconds",
            "backoff": f"Synchronization cooldown after an error. Retry in {self.seconds} seconds",
        }[reason]
        super().__init__(message)


class StageFailure(Exception):
    def __init__(self, error, wait=0):
        self.error = error
        self.wait = wait


def describe_error(exc, stage, duration_ms):
    code = exc.args[0] if exc.args and isinstance(exc.args[0], str) else ""
    status = getattr(exc, "status", None)
    if type(status) is not int or not 100 <= status <= 599:
        match = HTTP_CODE.fullmatch(code)
        status = int(match[1]) if match else None
    if isinstance(exc, AUTH_ERRORS) or code == "account_mismatch":
        category = "authentication_failure"
    elif isinstance(exc, SQLAlchemyError) or stage == "database":
        category = "database_failure"
    elif isinstance(exc, RateLimited):
        category = "rate_limited"
    elif code in _SAFE_CODES and code.startswith("graphql_"):
        category = "api_failure"
    elif status is None and isinstance(
        exc, (ValueError, KeyError, TypeError, AttributeError, DecimalException)
    ):
        category = "parsing_failure"
    else:
        category = "api_failure"
    return {
        "stage": stage,
        "category": category,
        "exception": type(exc).__name__,
        "code": code.replace(" ", "_")
        if code in _SAFE_CODES
        else (
            f"http_{status}"
            if status
            else "timeout"
            if isinstance(exc, TimeoutError)
            else category
        ),
        "http_status": status,
        "duration_ms": duration_ms,
    }
