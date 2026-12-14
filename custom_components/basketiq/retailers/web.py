"""Polish portal imports using a user-authorized browser session."""

import asyncio
import json
import re
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import sqlalchemy as sa
from aiohttp import ClientError

from ..core.models import Coupon, Product, Receipt, clean, money
from ..database import schema as s
from ..database.store import fiscal_hash, uid
from .adapters import Biedronka, Lidl
from .biedronka import models as bm
from .documents import pdf_document, request, segment
from .transport import RateLimited

LIDL = "https://www.lidl.pl"
LIDL_TICKETS = "/mre/api/v1/tickets"
LIDL_HISTORY_URL = LIDL + LIDL_TICKETS + "?country=PL&page=1"
BIED = "https://moja.biedronka.pl"
UNAVAILABLE = "Błąd pobrania pliku"


def fiscal_document(body):
    if UNAVAILABLE.encode() in body and b"<" in body:
        return None
    if body.lstrip().startswith(b"<"):
        raise PermissionError("unauthorized")
    payload = json.loads(body, parse_float=str)
    if not bm.slim_receipt_lines(payload):
        raise ValueError("invalid_response")
    return payload


def printed_products(text):
    """Only explicit printed equations with exact extended values."""
    from decimal import ROUND_HALF_UP, Decimal

    lines = []
    for line in text.splitlines():
        match = re.fullmatch(
            r"(.+?)\s+(-?\d+(?:[.,]\d+)?)\s*(kg|szt)?\s*[x×*]\s*(\d+[.,]\d{2})\s+(-?\d+[.,]\d{2})\s*[A-Z]?",
            line.strip(),
            re.I,
        )
        if not match:
            continue
        name, qty, unit, price, total = match.groups()
        qty = qty.replace(",", ".")
        if (Decimal(qty) * money(price)).quantize(
            Decimal(1), rounding=ROUND_HALF_UP
        ) == money(total):
            lines.append(
                Product(
                    name, qty, unit, money(price), money(total), refund=money(total) < 0
                )
            )
    return lines


class Portal:
    def __init__(self, session, cookie, retailer, start="2020-11-01"):
        if (
            retailer not in ("biedronka", "lidl_plus")
            or not cookie
            or "\n" in cookie
            or "\r" in cookie
        ):
            raise ValueError("invalid_response")
        self.lidl = retailer == "lidl_plus"
        self.session = session
        self.cookie = cookie
        self.start = start
        self.end = datetime.now(ZoneInfo("Europe/Warsaw")).date().isoformat()
        self.parser = (
            Lidl(SimpleNamespace(country="PL")) if self.lidl else Biedronka(None)
        )

    async def fetch(self, path, **options):
        return await request(
            self.session,
            (LIDL if self.lidl else BIED) + path,
            headers={
                "Cookie": self.cookie,
                **({} if self.lidl else {"Referer": BIED + "/panel/paragons"}),
            },
            **options,
        )

    async def page(self, number):
        if self.lidl:
            try:
                data = await self.fetch(
                    LIDL_TICKETS, params={"country": "PL", "page": number}
                )
            except json.JSONDecodeError as exc:
                if exc.doc.lstrip().startswith("<"):
                    raise PermissionError("unauthorized") from None
                raise
            size, total = int(data["size"]), int(data["totalCount"])
            rows = data["items"]
            if (
                int(data["page"]) != number
                or size <= 0
                or len(rows) != max(0, min(size, total - (number - 1) * size))
            ):
                raise ValueError("partial_history")
            return rows, total, (total + size - 1) // size
        data = await self.fetch(
            "/panel/ajax/paragons",
            method="POST",
            data=dict(
                page=str(number),
                begin_data=self.start,
                end_data=self.end,
                order="desc",
                short="0",
            ),
        )
        return data["Receipts"], None, int(data["NumberOfPages"])

    async def promotions(self):
        if not self.lidl:
            raise ValueError
        data = await self.fetch("/prm/api/v1/PL/promotionslist")
        return {
            str(p["id"]): {
                k: p.get(k)
                for k in (
                    "title",
                    "isActivated",
                    "isProcessing",
                    "locked",
                    "startValidityDate",
                    "endValidityDate",
                    "articleIds",
                )
            }
            for p in promotion_rows(data)
        }

    def summary(self, row):
        if self.lidl:
            return self.parser.parse(row, {})
        return Receipt(
            str(row["Id"]),
            row["DateTime"],
            "PLN",
            money(row["TotalValue"]),
            [],
            {"summary": row},
            savings=money(row.get("Discount")),
        )

    async def detail(self, row, old):
        r = self.summary(row)
        key = segment(r.external)
        if self.lidl:
            payload = await self.fetch(
                LIDL_TICKETS + "/" + key,
                params={"country": "PL", "languageCode": "pl-PL"},
            )
            ticket = payload["ticket"]
            if str(ticket["id"]) != r.external:
                raise ValueError("source_conflict")
            r = self.parser.parse(row, payload)
            amount = money(ticket.get("totalAmount"))
            if amount not in (0, None, r.total) and r.total is not None:
                r.conflict = "total"
            if r.total is None:
                r.total = amount
            return r
        raw = r.raw
        if not old.get("json_unavailable"):
            try:
                fiscal = fiscal_document(
                    await self.fetch("/panel/download/json/" + key, binary=True)
                )
                if fiscal is None:
                    raw["json_unavailable"] = True
                else:
                    raw["fiscal"] = fiscal
                    lines = bm.slim_receipt_lines(fiscal)
                    totals = next(
                        (x["sumInCurrency"] for x in lines if "sumInCurrency" in x), {}
                    )
                    r = self.parser.parse(
                        dict(
                            id=r.external,
                            date=r.purchased,
                            total_price=row["TotalValue"],
                        ),
                        raw,
                        lines,
                        True,
                        {},
                        totals,
                    )
            except ClientError, ValueError, TimeoutError:
                raw["json_error"] = True
        if not old.get("receiptPdf"):
            try:
                raw.update(
                    await asyncio.to_thread(
                        pdf_document,
                        await self.fetch("/panel/download/" + key, binary=True),
                    )
                )
            except ClientError, ValueError, TimeoutError:
                raw["pdf_error"] = True
        if not r.items and (text := raw.get("pdf_text") or old.get("pdf_text")):
            r.items = printed_products(text)
            raw["extraction"] = "pdf_candidate"
        return r


def promotion_rows(value):
    if isinstance(value, list):
        for v in value:
            yield from promotion_rows(v)
    elif isinstance(value, dict):
        if value.get("id") and "isActivated" in value:
            yield value
        else:
            for v in value.values():
                yield from promotion_rows(v)


async def original(db, account, key):
    async with db.transaction() as conn:
        return json.loads(
            await conn.scalar(
                sa.select(s.raw.c.payload).where(s.raw.c.id == uid(account, key))
            )
            or "{}"
        )


async def verify(portal, db, account, rows):
    # Bind each new Biedronka session before storing any downloaded data.
    for row in rows:
        key = str(row["Id"])
        old = await original(db, account, key)
        if (
            not fiscal_hash(old)
            or not old.get("summary")
            or str(old["summary"].get("id")) != key
        ):
            continue
        fiscal = fiscal_document(
            await portal.fetch("/panel/download/json/" + segment(key), binary=True)
        )
        if fiscal is None:
            continue
        if fiscal_hash({"fiscal": clean(fiscal)}) != fiscal_hash(old):
            raise ValueError("source_conflict")
        return
    raise PermissionError("account_mismatch")


async def backfill(sync, portal, *, verify_lidl=False, on_verified=None):
    db, key = sync.db, sync.key
    state = await db.job(key, "web")
    if state.get("retry", 0) > datetime.now().timestamp():
        return
    if state.get("start") != portal.start or state.get("status") == "success":
        state = {}
    first = state.get("base", int(portal.lidl))
    page = state.get("page", first)
    seen = set(state.get("seen", []))
    expected = state.get("expected")
    sync.cancel_history = False
    await db.job(
        key,
        "web",
        status="running",
        auth="pending",
        start=portal.start,
        base=first,
        page=page,
        seen=list(seen),
        count=len(seen),
        expected=expected,
    )
    try:
        initial = None
        if not portal.lidl:
            initial = await portal.page(0)
            await verify(portal, db, key, initial[0])
        else:
            initial = await portal.page(1)
            anchor = uid([str(row["id"]) for row in initial[0]], initial[1])
            if verify_lidl:
                summaries = [portal.summary(row) for row in initial[0]]
                existing = await db.fingerprints(key, [r.external for r in summaries])
                if not any(
                    r.total is not None
                    and existing.get(r.external, {}).get("total") == r.total
                    for r in summaries
                ):
                    raise PermissionError("account_mismatch")
            if page != first and state.get("anchor") not in (None, anchor):
                page, seen, expected = first, set(), None
                state = {}
            await db.job(
                key,
                "web",
                anchor=anchor,
                page=page,
                seen=sorted(seen),
                expected=expected,
                pages=state.get("pages"),
                count=len(seen),
            )
        if on_verified is not None:
            await on_verified()
        declared = state.get("pages")
        details_authorized = True
        for _ in range(100):
            rows, total, pages = (
                initial
                if initial and page == int(portal.lidl)
                else await portal.page(page)
            )
            if declared is not None and declared != pages:
                await db.job(
                    key,
                    "web",
                    page=int(portal.lidl),
                    base=int(portal.lidl),
                    pages=None,
                    seen=[],
                    expected=None,
                )
                raise ValueError("partial_history")
            declared = pages
            if pages < 0 or (not portal.lidl and pages == 0 and rows):
                raise ValueError("invalid_pagination")
            if expected is not None and total != expected:
                await db.job(key, "web", page=first, seen=[], expected=None)
                raise ValueError("partial_history")
            expected = total
            if any(r.get("id" if portal.lidl else "Id") in ("", None) for r in rows):
                raise ValueError("invalid_response")
            ids = [str(r["id" if portal.lidl else "Id"]) for r in rows]
            hashes = {uid(x) for x in ids}
            # Only probe a one-based continuation when page one is exactly page zero.
            if (
                not portal.lidl
                and page == 1
                and first == 0
                and pages > 1
                and hashes == seen
                and hashes
            ):
                first = 1
                page = 2
                await db.job(key, "web", base=first, page=page)
                continue
            if (
                len(hashes) != len(rows)
                or seen.intersection(hashes)
                or (not rows and pages > page - first)
            ):
                raise ValueError("invalid_pagination")
            await db.job(key, "web", auth="connected")
            # Import the whole page before any optional detail request.
            if portal.lidl:
                known = await db.fingerprints(key, ids)
                for row in rows:
                    summary = portal.summary(row)
                    if (
                        summary.external in known
                        and known[summary.external]["total"] == summary.total
                    ):
                        continue
                    summary.source = "web"
                    await db.save(key, sync.name, summary, uid(clean(row)))
            for row, external in zip(rows, ids, strict=True):
                if not details_authorized:
                    break
                if sync.cancel_history:
                    await db.job(key, "web", status="paused")
                    return
                old = {} if portal.lidl else await original(db, key, external)
                if not portal.lidl:
                    receipt = portal.summary(row)
                    receipt.source = "web"
                    await db.save(key, sync.name, receipt, uid(clean(row)))
                try:
                    receipt = await portal.detail(row, old)
                except PermissionError:
                    if not portal.lidl:
                        raise
                    # The next list request determines whether the session still works.
                    details_authorized = False
                    break
                except (
                    ClientError,
                    ValueError,
                    TimeoutError,
                    TypeError,
                    KeyError,
                ) as exc:
                    if str(exc) == "source_conflict":
                        raise
                    await asyncio.sleep(0.2)
                    continue
                receipt.source = "web"
                await db.save(key, sync.name, receipt, uid(clean(row)))
                await asyncio.sleep(0.2)
            seen.update(hashes)
            page += 1
            await db.job(
                key,
                "web",
                page=page,
                pages=pages,
                count=len(seen),
                expected=total,
                seen=sorted(seen),
            )
            if page - first >= pages:
                if total is not None and total != len(seen):
                    raise ValueError("partial_history")
                await db.job(key, "web", status="success", seen=[], page=first)
                if portal.lidl:
                    try:
                        await save_promotions(db, key, portal)
                    except (
                        ClientError,
                        ValueError,
                        TypeError,
                        TimeoutError,
                        PermissionError,
                    ):
                        await db.job(key, "web_offers", status="partial")
                return
        raise ValueError("partial_history")
    except RateLimited as exc:
        await db.job(
            key,
            "web",
            status="rate_limited",
            retry=datetime.now().timestamp() + exc.wait,
        )
    except PermissionError as exc:
        await db.job(
            key,
            "web",
            status="account_mismatch"
            if str(exc) == "account_mismatch"
            else "partial_history",
            auth="reauth_required",
        )
    except Exception as exc:
        code = (
            str(exc)
            if str(exc) in ("account_mismatch", "source_conflict", "invalid_pagination")
            else "partial_history"
        )
        await db.job(key, "web", status=code)
    finally:
        if not verify_lidl:
            await db.job(key, "web", auth="reauth_required")


async def save_promotions(db, key, portal):
    promotions = await portal.promotions()
    offers = []
    for external, p in promotions.items():
        status = (
            "active"
            if p.get("isActivated") is True
            else "unavailable"
            if p.get("locked") or p.get("isProcessing")
            else "unknown"
        )
        offers.append(
            Coupon(
                "web_" + external,
                p.get("title"),
                status,
                "web",
                p.get("startValidityDate"),
                p.get("endValidityDate"),
                False,
                "web_offer",
                tuple(str(x) for x in p.get("articleIds") or []),
            ).evaluate(ZoneInfo("Europe/Warsaw"))
        )
    await db.coupon_state(key, offers, portal=True)
    await db.job(key, "web_offers", count=len(offers), status="success")
