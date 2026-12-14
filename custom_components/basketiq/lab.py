"""Read-only mobile acceptance client. No Home Assistant instance or database."""

import argparse
import asyncio
import json
import sys
from dataclasses import asdict
from getpass import getpass
from time import time
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import aiohttp

from .core.policy import decision
from .core.reconcile import reconcile
from .core.sync_errors import describe_error
from .retailers import action, dm, zabka
from .retailers.adapters import adapter
from .retailers.biedronka.auth import KeycloakLogin
from .retailers.lidl_plus.auth import OAuthLogin
from .retailers.rossmann.auth import RossmannAuth

LIMITS = {
    "action": "refresh_operation_unverified",
    "zabka": "app_check_and_partner_identity_unavailable",
    "dm": "mobile_attestation_unavailable_web_only",
    "lidl_plus": "independent_refresh_unverified",
    "rossmann": "primary_jwt_only_external_type_unknown",
    "biedronka": "archive_document_coverage_unverified",
}


def offline(name):
    result = {"retailer": name, "limitation": LIMITS[name], "mutations": False}
    if name == "zabka":
        deal = {"id": "example", "ployPrice": 0}
        data = dict(
            id="example",
            isActivated=False,
            isEligible=True,
            requiresSelection=False,
            start="2020-01-01",
            end="2100-01-01",
        )
        for key, price in (
            ("zero", {"pricePoints": 0}),
            ("funded", {"pricePoints": 1}),
            ("unknown", None),
        ):
            item = zabka.classify(
                deal, dict(data, price=price), ZoneInfo("Europe/Warsaw")
            )
            result[key] = decision(name, item, automatic=True)
    if name == "dm":
        result["mobile"] = dm.mobile_capabilities(
            {
                "access_token",
                "scope",
                "refresh_token",
                "expires_in",
                "id_token",
                "token_type",
            }
        )
    return result


async def login(session, name):
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise ValueError("interactive_terminal_required")
    data = {"retailer": name, "country": "PL", "language": "pl-PL"}
    if name in ("action", "rossmann"):
        username = getpass("Email or username: ")
        password = getpass("Password: ")
        if name == "action":
            data.update(await action.login(session, username, password))
        else:
            from .retailers.rossmann.api import RossmannApi

            auth = RossmannAuth(session)
            await auth.async_login(username, password)
            profile = await RossmannApi(session, auth).get_user()
            data.update(
                user_id=str(profile["id"]), token=auth.token, expiry=auth.expiry
            )
    else:
        flow = (
            dm.Login(session)
            if name == "dm"
            else OAuthLogin(session, country="PL", language="pl-PL")
            if name == "lidl_plus"
            else KeycloakLogin(session)
        )
        url = flow.prepare()
        print("Open this temporary sign-in URL in your browser", url, file=sys.stderr)
        callback = urlsplit(getpass("Full redirect URL: "))
        target = urlsplit(parse_qs(urlsplit(url).query)["redirect_uri"][0])
        if (callback.scheme, callback.netloc, callback.path) != (
            target.scheme,
            target.netloc,
            target.path,
        ) or callback.fragment:
            raise ValueError("invalid_response")
        fields = parse_qs(callback.query)
        if hasattr(flow, "state") and fields.get("state") != [flow.state]:
            raise ValueError("invalid_response")
        if len(fields.get("code", [])) != 1:
            raise ValueError("invalid_response")
        data.update(await flow.exchange_code(fields["code"][0], flow.verifier))

    async def save(update):
        data.update(update)

    return adapter(session, data, save), data, save


async def history(client, pages, details):
    seen = set()
    cursors = set()
    cursor = 0
    codes: set[str] = set()
    report = dict(
        pages=0,
        terminal=False,
        duplicates=0,
        sampled=0,
        identified=0,
        fiscal=0,
        pdf=0,
        reconciled=0,
        discrepancies=0,
        conflicts=0,
    )
    for _ in range(pages):
        batch, after = await client.page(cursor)
        report["pages"] += 1
        for row in batch:
            key = client.key(row)
            if key in seen:
                report["duplicates"] += 1
                continue
            seen.add(key)
            if report["sampled"] >= details:
                continue
            receipt = await client.detail(row)
            report["sampled"] += 1
            report["identified"] += bool(receipt.items)
            report["fiscal"] += bool(receipt.raw.get("fiscal"))
            report["pdf"] += bool(receipt.raw.get("receiptPdf"))
            report["conflicts"] += bool(receipt.conflict)
            result = reconcile(
                dict(
                    items=[asdict(p) for p in receipt.items],
                    total=receipt.total,
                    complete=bool(receipt.items),
                    adjustments=[
                        dict(kind=k, amount=v) for k, _, v in receipt.adjustments
                    ],
                )
            )
            report["reconciled"] += result["status"] == "reconciled"
            report["discrepancies"] += result["status"] == "unreconciled"
            codes.update(p.external for p in receipt.items if p.external)
            await asyncio.sleep(0.2)
        if getattr(client, "partial", False):
            report["partial"] = True
            break
        if after is None:
            report["terminal"] = True
            break
        if after == cursor or after in cursors:
            raise ValueError("invalid_pagination")
        cursors.add(after)
        cursor = after
        await asyncio.sleep(0.2)
    report["unique"] = len(seen)
    return report, seen, codes


async def run(args, result):
    name = args.retailer
    if not args.live or name == "zabka":
        result["mode"] = "blocked" if name == "zabka" else "offline"
        return
    result["mode"] = "read_only"
    async with aiohttp.ClientSession(
        cookie_jar=aiohttp.DummyCookieJar(), timeout=aiohttp.ClientTimeout(total=35)
    ) as session:
        client, data, save = await login(session, name)
        profile = await client.profile()
        result["authenticated"] = bool(profile.user_id)
        api = client.api
        if name in ("lidl_plus", "rossmann"):
            offers = await client.offers()
            result["offers"] = len(offers)
            free = 0
            for item in offers[: args.details]:
                await client.check_offer(item)
                free += decision(name, item, automatic=True) is None
            result["eligible_sample"] = free
            if name == "rossmann" and offers:
                data_products = await api.get_coupon_products(int(offers[0].external))
                result["product_count"] = len(
                    data_products.get("Products", data_products.get("products", []))
                )
            if name == "lidl_plus":
                if api.reward_user:
                    result["boxes"] = len(
                        (await api.reward("gift", None, "detail")).get("boxes", [])
                    )
                else:
                    result["gift"] = "identity_unavailable"
                result["scratch"] = bool(
                    api.lottery and await api.reward("scratch", api.lottery, "detail")
                )
                if args.pending:
                    key = getpass("Existing pending box or lottery ID: ")
                    response = await api.reward(args.pending, key, "status")
                    result["pending"] = response.get("status") == "PENDING"
        if name != "lidl_plus":
            client.historical = name == "rossmann"
            result["history"], ids, codes = await history(
                client, args.pages, args.details
            )
            if name == "biedronka":
                client.historical = True
                result["archive"], older, _ = await history(
                    client, args.pages, args.details
                )
                result.update(
                    overlap=len(ids & older),
                    unique=len(ids | older),
                    reference_match=(len(ids), len(older), len(ids | older))
                    == (6, 37, 43),
                )
            if name in ("action", "dm"):
                await api.enrich(codes)
                result["enriched"] = len(api.cache)
            if name == "action":
                result["reference_match"] = len(ids) == 34
                result["weekly"] = {k: len(v) for k, v in (await api.weekly()).items()}
        if args.refresh and name in ("lidl_plus", "biedronka", "rossmann"):
            if name == "rossmann":
                old = api.auth.token
                await api.auth.async_refresh(force=True)
                result["rotated"] = old != api.auth.token
            else:
                before = api.refresh_token
                await api._refresh()
                result["rotated"] = before != api.refresh_token
            result["renewed"] = (await client.profile()).user_id == profile.user_id
        restored = adapter(session, data, save)
        result["reconstructed"] = (await restored.profile()).user_id == profile.user_id
        if name == "dm" and args.wait_expiry:
            await asyncio.sleep(max(0, data["expiry"] - time() + 1))
            try:
                await restored.page(0)
            except dm.Expired:
                result["after_expiry"] = "blocked_locally_reauth_required"


def inspect_schema(data):
    """Report only recognized shape, never captured values or unknown field names."""
    if not isinstance(data, dict):
        raise ValueError("invalid_response")
    operations = (
        set(action.QUERIES)
        | set().union(*zabka.OPERATIONS.values())
        | {"ActivateCoupon"}
    )
    name = data.get("operationName")
    fields = set(data)
    allowed = {
        "price",
        "pricePoints",
        "ployPrice",
        "isFree",
        "isActivated",
        "isEligible",
        "isEarned",
        "articleSelection",
        "requiresSelection",
        "isProcessing",
        "userId",
        "lotteryId",
        "boxes",
        "reward",
        "receipt",
        "receiptList",
        "products",
        "currentWeek",
        "nextWeek",
        "cursor",
        "offset",
        "ePrints",
        "pagination",
        "fractionDigits",
        "discountVat",
        "sellLine",
        "sumInCurrency",
        "activationCost",
        "regularPrice",
        "adjustedSalePrice",
        "totalAmount",
        "total",
        "receiptId",
        "hasDownloadableReceipt",
        "token_type",
        "expires_in",
        "id_token",
        "access_token",
        "refresh_token",
        "accessToken",
        "refreshToken",
        "cnf",
        "scope",
    }
    todo = [data]
    while todo:
        node = todo.pop()
        if isinstance(node, dict):
            fields.update(node)
            todo.extend(node.values())
        elif isinstance(node, list):
            todo.extend(node)
    return {
        "operation": name
        if isinstance(name, str) and name in operations
        else "unknown",
        "fields": sorted(fields & allowed),
        "has_errors": bool(data.get("errors")),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retailer", choices=LIMITS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument(
        "--inspect",
        action="store_true",
        help="Inspect sanitized JSON on standard input, offline only",
    )
    parser.add_argument("--pages", type=int, default=10)
    parser.add_argument("--details", type=int, default=5)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--wait-expiry", action="store_true")
    parser.add_argument("--pending", choices=("gift", "scratch"))
    args = parser.parse_args()
    if not (1 <= args.pages <= 50 and 0 <= args.details <= 100):
        parser.error("Choose 1–50 pages and 0–100 details per stream")
    result = offline(args.retailer)
    try:
        if args.inspect:
            raw = sys.stdin.buffer.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("invalid_response")
            result.update(mode="offline_schema", shape=inspect_schema(json.loads(raw)))
        else:
            asyncio.run(run(args, result))
    except Exception as exc:
        result["failure"] = describe_error(exc, "lab", 0)["code"]
    print(json.dumps(result, sort_keys=True))
    return int("failure" in result)


if __name__ == "__main__":
    sys.exit(main())
