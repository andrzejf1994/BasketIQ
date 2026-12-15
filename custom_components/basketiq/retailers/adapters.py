from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from ..core.models import Coupon, Product, Receipt, clean, money
from ..core.policy import metadata, reason
from . import action, dm
from .biedronka import models as bm
from .biedronka.api import BiedronkaApi
from .biedronka.exceptions import BiedronkaAuthError, BiedronkaError
from .graphql import LoginRequired
from .kaufland import Kaufland, Unauthorized
from .lidl_plus import models as lm
from .lidl_plus.api import LidlPlusApi
from .lidl_plus.countries import COUNTRIES
from .lidl_plus.exceptions import LidlPlusAuthError, LidlPlusError
from .rossmann import models as rm
from .rossmann.api import RossmannApi
from .rossmann.auth import RossmannAuth
from .rossmann.exceptions import RossmannAuthError

AUTH_ERRORS = (
    dm.Expired,
    LoginRequired,
    BiedronkaAuthError,
    LidlPlusAuthError,
    RossmannAuthError,
    Unauthorized,
)


@dataclass(frozen=True)
class Capabilities:
    auth: str
    history: str
    coupons: bool = False
    activation: bool = False
    shake: bool = False
    card: bool = False
    balance: bool = False
    transactions: bool = False
    products: tuple[str, ...] = ()
    refunds: bool = False
    deposits: bool = False
    details: bool = True


def cost_signal(value: Any) -> bool:
    """Fail closed on payment, points or redemption requirements."""
    if isinstance(value, list):
        return any(cost_signal(v) for v in value)
    if not isinstance(value, dict):
        return False
    for name, item in value.items():
        key = name.lower().replace("_", "")
        if any(
            term in key
            for term in (
                "cost",
                "points",
                "payment",
                "activationprice",
                "redeemprice",
                "paid",
            )
        ) and item not in (False, None, "", 0, "0"):
            return True
        if key == "isfree" and item is not True:
            return True
        if cost_signal(item):
            return True
    return False


def string(value):
    return None if value is None else str(value)


def gtin(value):
    value = str(value)
    if (
        len(value) in (8, 12, 13, 14)
        and value.isascii()
        and value.isdigit()
        and sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(reversed(value)))
        % 10
        == 0
    ):
        return value
    return None


@dataclass
class Profile:
    user_id: str
    card: str | None = None
    balance: str | None = None
    campaigns: tuple[dict, ...] = ()
    transactions: tuple[dict, ...] = ()
    opening_hours: tuple = ()
    history_unavailable: bool = False


class Adapter:
    historical = False
    caps: Capabilities
    api: Any
    zone = ZoneInfo("Europe/Warsaw")

    def __init__(self, api):
        self.api = api

    async def profile(self) -> Profile:
        raise NotImplementedError

    async def loyalty(self, profile):
        """Fill optional loyalty fields after verifying identity."""

    async def page(self, cursor: int) -> tuple[list[dict], int | None]:
        raise NotImplementedError

    async def detail(self, row: dict) -> Receipt:
        raise NotImplementedError

    def key(self, row: dict) -> str:
        if row.get("id") in (None, ""):
            raise ValueError("Missing id")
        return str(row["id"])

    async def offers(self) -> list[Coupon]:
        raise NotImplementedError

    async def activate(self, offer: Coupon) -> None:
        raise NotImplementedError

    async def product(self, operation: str, **params) -> Any:
        if operation not in self.caps.products:
            raise NotImplementedError
        return clean(await getattr(self.api, operation)(**params))


class KauflandAdapter(Adapter):
    caps = Capabilities("password", "offset", refunds=True, details=False)

    async def profile(self):
        info = await self.api.profile()
        return Profile(str(info["sub"]))

    async def page(self, cursor):
        rows = await self.api.page(cursor)
        return rows, cursor + 50 if len(rows) == 50 else None

    async def detail(self, row):
        items = []
        for key in ("positions", "refundPositions"):
            refund = key == "refundPositions"
            for line in row.get(key) or []:
                total = money(line.get("total"), True)
                items.append(
                    Product(
                        line.get("name"),
                        string(line.get("quantity")),
                        line.get("quantityUnit"),
                        money(line.get("unitPrice"), True),
                        -abs(total) if refund and total is not None else total,
                        gtin=gtin(line.get("gtin")),
                        refund=refund,
                    )
                )
        return Receipt(
            self.key(row),
            string(row.get("timestamp")),
            row.get("currency"),
            money(row.get("sum"), True),
            items,
            row,
            money(row.get("saving"), True),
            (row.get("store") or {}).get("name"),
        )


class Rossmann(Adapter):
    caps = Capabilities(
        "password",
        "date",
        True,
        True,
        card=True,
        balance=True,
        products=("get_coupon_products", "check_availability"),
    )

    async def profile(self):
        user = await self.api.get_user()
        return Profile(str(user["id"]))

    async def loyalty(self, profile):
        card = await self.api.get_loyalty_card(int(profile.user_id))
        profile.card = string(card.get("Number"))
        profile.balance = string(card.get("LoyaltyPointsAmount"))

    def key(self, row):
        field = "orderId" if int(row["orderType"]) == 5 else "transactionId"
        if not row.get(field):
            raise ValueError("Missing order ID")
        return rm.order_key(row)

    async def page(self, cursor):
        from .cursors import anchor

        size = 100 if self.historical else 15
        previous = cursor if isinstance(cursor, str) else ""

        async def fetch(count):
            result = await self.api.get_orders(
                self.api.user_id, start_index=0, rows_count=count, last_date=previous
            )
            return result["orders"]

        rows = await fetch(size)
        next_date = anchor(rows, "orderDate", previous)
        if len(rows) == size:
            # Exclusion at lastDate could hide the first record on the next page.
            probe = await fetch(size + 1)

            def identity(row):
                return (rm.order_key(row), row.get("orderDate"))

            if list(map(identity, probe[:size])) != list(map(identity, rows)) or (
                len(probe) > size
                and datetime.fromisoformat(probe[size]["orderDate"])
                >= datetime.fromisoformat(next_date)
            ):
                raise ValueError("uncertain_boundary")
        done = [
            r
            for r in rows
            if str(r.get("orderType")) == "7"
            or (
                str(r.get("orderType")) == "5"
                and (
                    str(r.get("orderStatusId")) == "420"
                    or str(r.get("status")).casefold() == "zrealizowane"
                )
            )
        ]
        return done, next_date

    async def detail(self, row):
        if int(row["orderType"]) == 5:
            key = int(row["orderId"])
            data = await self.api.get_online_order(key)
            receipt = rm.RossmannReceipt.from_online(key, data)
        else:
            key = int(row["transactionId"])
            data = await self.api.get_offline_order(key)
            receipt = rm.RossmannReceipt.from_offline(key, data)
        items = [
            Product(
                p.name,
                string(p.quantity),
                p.unit,
                money(p.unit_price),
                money(p.total_price),
                string(p.id),
                brand=p.brand,
                image=p.picture,
                link=p.product_url,
            )
            for p in receipt.products
        ]
        return Receipt(
            self.key(row),
            receipt.date or row.get("orderDate"),
            "PLN",
            money(receipt.total if receipt.total is not None else row.get("price")),
            items,
            dict(summary=row, detail=data),
            money(receipt.discount_total),
            string(receipt.shop_number),
            [("discount", d.name, money(d.value)) for d in receipt.discounts],
        )

    async def offers(self):
        offers = []
        for row in await self.api.get_coupons():
            c = rm.RossmannCoupon.from_payload(row)
            if not c:
                continue
            free = (
                row.get("IsActivable") is True
                and c.status_id in (None, 0)
                and not c.is_active
                and not cost_signal(row)
                and not reason(row)
            )
            status = "active" if c.is_active else "available" if free else "unknown"
            offers.append(
                Coupon(
                    str(c.id),
                    c.headline,
                    status,
                    string(c.status_id),
                    c.valid_from,
                    c.valid_to,
                    free,
                    products=tuple(map(str, row.get("ProductIds") or [])),
                    metadata=metadata(row),
                )
            )
        return offers

    async def check_offer(self, offer):
        row = await self.api.get_coupon(int(offer.external))
        parsed = rm.RossmannCoupon.from_payload(row) if isinstance(row, dict) else None
        if (
            not parsed
            or str(parsed.id) != offer.external
            or parsed.status_id not in (0, None)
            or parsed.is_active
            or row.get("IsActivable") is not True
        ):
            offer.metadata["blocked"] = "ineligible_coupon"
            return
        offer.metadata.update(metadata(row))
        offer.start, offer.end = (
            parsed.valid_from or offer.start,
            parsed.valid_to or offer.end,
        )
        offer.products = tuple(map(str, row.get("ProductIds") or offer.products))
        offer.evaluate(self.zone)

    async def activate(self, offer):
        await self.api.activate_coupon(int(offer.external))


LIDL_HISTORY_REVISION = 1


class Lidl(Adapter):
    parser_version = lm.PARSER_VERSION
    caps = Capabilities("companion", "year", True, True, card=True)

    def __init__(self, api):
        super().__init__(api)
        self.country = COUNTRIES[api.country]
        self.zone = ZoneInfo(self.country.time_zone)
        self.store_id = None

    async def profile(self):
        card = await self.api.loyalty_id()
        return Profile(card, card)

    async def page(self, cursor):
        rows = await self.api.tickets(cursor)
        if cursor == 0:
            self.store_id = lm.store_id_from_payloads(rows)
        last_window = 5 if self.api.country == "PL" else 1
        return rows, cursor + 1 if self.historical and cursor < last_window else None

    async def detail(self, row):
        try:
            data = await self.api.ticket(self.key(row))
        except LidlPlusError as exc:
            if exc.status not in (404, 410):
                raise
            data = {}
        return self.parse(row, data)

    def parse(self, row, data):
        ticket = data.get("ticket") or data
        lines = lm.slim_ticket_lines(ticket)
        printed_discount, packaging = lm.printed_adjustments(data)
        discount = money(ticket.get("totalDiscount"))
        discount = abs(discount) if discount is not None else printed_discount
        currency = ticket.get("currency") or row.get("currency")
        if isinstance(currency, dict):
            currency = currency.get("code")
        items = []
        applied = 0
        has_item_discount = False
        for line in lines:
            gross = money(line.get("originalAmount"))
            net = money(line.get("totalAmount"))
            reduction = lm.line_discount(line)
            if reduction is not None or (
                gross is not None and net is not None and gross > net >= 0
            ):
                has_item_discount = True
                if net is None and gross is not None and 0 <= reduction <= gross:
                    net = gross - reduction
                applied += (
                    gross - net
                    if gross is not None and net is not None and gross >= net >= 0
                    else 0
                )
            elif gross is not None:
                net = None
            quantity = string(line.get("quantity"))
            items.append(
                Product(
                    line.get("name"),
                    quantity,
                    "kg" if lm._as_bool(line.get("isWeight")) else None,
                    money(line.get("currentUnitPrice")),
                    gross,
                    net=net,
                    external=string(line.get("codeInput")),
                    refund=any(
                        amount is not None and amount < 0 for amount in (gross, net)
                    )
                    or bool(quantity and quantity.startswith("-")),
                )
            )
        if discount is None and has_item_discount:
            discount = applied
        adjustments = []
        if (
            discount is not None
            and discount > applied
            and all(p.total is not None for p in items)
        ):
            adjustments.append(("discount", None, discount - applied))
        if packaging is not None:
            adjustments.append(("packaging_balance", None, packaging))
        total = money(row.get("totalAmount"))
        if total is None:
            total = money(row.get("total_price"))
        detail_total = money(ticket.get("totalAmount"))
        if total is None:
            total = detail_total if lines or detail_total != 0 else None
        date = next(
            (
                row[k]
                for k in ("date", "ticketDate", "purchaseDate", "printedDate")
                if row.get(k)
            ),
            None,
        )
        return Receipt(
            self.key(row),
            date,
            currency or self.country.currency,
            total,
            items,
            dict(summary=row, **({"detail": data} if data else {})),
            store=(row.get("vendor") or {}).get("name")
            if isinstance(row.get("vendor"), dict)
            else None,
            parser=lm.PARSER_VERSION,
            savings=discount,
            adjustments=adjustments,
        )

    async def offers(self):
        offers = []
        for row in lm.flatten_promotions(await self.api.promotions_list(self.store_id)):
            c = lm.Coupon.from_payload(row)
            if not c:
                continue
            status = (
                "used"
                if c.is_redeemed
                else "active"
                if c.is_activated
                else "available"
                if c.can_activate()
                else "unavailable"
            )
            offers.append(
                Coupon(
                    c.coupon_id,
                    c.title,
                    status,
                    c.promo_type,
                    c.valid_from or row.get("startValidityDate"),
                    c.valid_to or row.get("endValidityDate"),
                    c.can_activate()
                    and c.promo_type == "Standard"
                    and not cost_signal(row)
                    and not reason(row),
                    products=tuple(map(str, row.get("articleIds") or [])),
                    metadata=metadata(row),
                )
            )
        return offers

    async def check_offer(self, offer):
        row = await self.api.promotion_detail(offer.external)
        parsed = lm.Coupon.from_payload(row) if isinstance(row, dict) else None
        if (
            not parsed
            or parsed.coupon_id != offer.external
            or not parsed.can_activate()
            or parsed.promo_type != "Standard"
            or row.get("isActivated") is not False
        ):
            offer.metadata["blocked"] = "ineligible_coupon"
            return
        offer.metadata.update(metadata(row))
        offer.products = tuple(map(str, row.get("articleIds") or offer.products))
        offer.start, offer.end = (
            parsed.valid_from or row.get("startValidityDate") or offer.start,
            parsed.valid_to or row.get("endValidityDate") or offer.end,
        )
        offer.evaluate(self.zone)

    async def activate(self, offer):
        await self.api.activate_promotion(offer.external)


class Biedronka(Adapter):
    caps = Capabilities(
        "companion",
        "page",
        True,
        shake=True,
        refunds=True,
        deposits=True,
        card=True,
        transactions=True,
        products=(
            "product_search",
            "product_price",
            "product_stock",
            "product_stock_nearby",
        ),
    )

    async def profile(self):
        user = await self.api.users_me()
        card = string(user.get("card_number"))
        hours = tuple(
            {k: day.get(k) for k in ("date", "opening_time", "closing_time", "closed")}
            for day in (user.get("store") or {}).get("opening_hours", [])
            if isinstance(day, dict)
        )
        return Profile(card, card, opening_hours=hours)

    async def loyalty(self, profile):
        wallets = await self.api.wallets()
        actions = await self.api.loyalty_actions()
        if not isinstance(wallets, list) or not isinstance(actions, list):
            raise ValueError("invalid_response")
        if any(not isinstance(row, dict) for row in [*wallets, *actions]):
            raise ValueError("invalid_response")
        balances = bm.wallet_balances(wallets)
        campaigns = []
        moves = []
        for row in actions:
            action = bm.LoyaltyAction.from_payload(row, balances)
            if not action:
                continue
            campaign = asdict(action)
            if action.balance is not None:
                costs = [
                    Decimal(str(r["cost"]))
                    for r in action.rewards
                    if r["cost"] is not None
                ]
                campaign["available_rewards"] = sum(c <= action.balance for c in costs)
                campaign["remaining"] = min(
                    (c - action.balance for c in costs if c > action.balance),
                    default=None,
                )
            campaigns.append(campaign)
            if action.wallet_id and action.active:
                now = datetime.now(self.zone)
                if getattr(self, "wallet_retry", {}).get(action.wallet_id, now) > now:
                    profile.history_unavailable = True
                    continue
                try:
                    data = await self.api.wallet_history(
                        action.wallet_id, now.isoformat(timespec="seconds")
                    )
                except BiedronkaError as exc:
                    if exc.status != 503:
                        raise
                    profile.history_unavailable = True
                    self.wallet_retry = {
                        **getattr(self, "wallet_retry", {}),
                        action.wallet_id: now + timedelta(days=1),
                    }
                    continue
                if not isinstance(data, dict) or not isinstance(
                    data.get("transactions"), list
                ):
                    raise ValueError("invalid_response")
                moves.extend(
                    asdict(m) for m in bm.wallet_moves(data, action.wallet_id, action)
                )
        profile.campaigns = tuple(campaigns)
        profile.transactions = tuple(moves)

    async def page(self, cursor):
        page = cursor or 1
        data = (
            await self.api.archived(page)
            if self.historical
            else await self.api.transactions(page)
        )
        if not isinstance(data, dict) or not isinstance(data.get("transactions"), list):
            raise ValueError("invalid_response")
        next_page = data.get("next_page")
        if (
            not next_page
            and "next_page" not in data
            and int(data.get("page_count") or 1) > page
        ):
            next_page = page + 1
        if (
            next_page is None
            and int(data.get("page_count") or 1) > page
            or next_page is not None
            and (
                type(next_page) not in (int, str)
                or not str(next_page).isdigit()
                or int(next_page) <= page
            )
        ):
            raise ValueError("partial_history")
        return data["transactions"], int(next_page) if next_page else None

    async def detail(self, row, old=None):
        import asyncio
        from dataclasses import replace

        from .documents import pdf_document
        from .web import printed_products

        old = old or {}
        key = self.key(row)
        raw = {"summary": row}

        async def optional(fetch):
            try:
                return await fetch(key)
            except BiedronkaAuthError:
                raise
            except BiedronkaError, ValueError, TimeoutError:
                return None

        fiscal = old.get("fiscal")
        if not fiscal and (
            self.historical or row.get("is_e_receipt_available") is not False
        ):
            fiscal = await optional(self.api.e_receipt)
        if isinstance(fiscal, dict) and str(fiscal.get("transaction_id", key)) != key:
            raise ValueError("source_conflict")
        lines = bm.slim_receipt_lines(fiscal)
        structured = any("sellLine" in line for line in lines)
        if lines:
            raw["fiscal"] = fiscal
        totals = next((x["sumInCurrency"] for x in lines if "sumInCurrency" in x), {})
        details = old.get("detail") or await optional(self.api.transaction_details)
        if not isinstance(details, dict):
            details = {}
        if details:
            if str(details.get("id", key)) != key:
                raise ValueError("source_conflict")
            raw["detail"] = details
        additional = bm.slim_receipt_lines(details)
        if not structured:
            lines = additional
        r = self.parse(row, raw, lines, structured, details, totals)
        r.source = "archive" if self.historical else "mobile"
        if structured:
            # Never match by ordinal. Only use unambiguous exact product labels.
            codes = {}
            for line in additional:
                sale = line.get("sellLine", {})
                if (name := sale.get("name")) and (code := gtin(sale.get("ean"))):
                    codes.setdefault(name, set()).add(code)
            for i, item in enumerate(r.items):
                matched = codes.get(item.name, set())
                if (
                    not item.gtin
                    and len(matched) == 1
                    and sum(p.name == item.name for p in r.items) == 1
                ):
                    r.items[i] = replace(item, gtin=next(iter(matched)))
        if not old.get("receiptPdf"):
            content = await optional(self.api.receipt_pdf)
            if isinstance(content, bytes):
                raw.update(await asyncio.to_thread(pdf_document, content))
        if not r.items and (text := raw.get("pdf_text") or old.get("pdf_text")):
            r.items = printed_products(text)
            raw["extraction"] = "pdf_candidate"
        return r

    from .fiscal import parse as _parse

    parse = staticmethod(_parse)

    async def offers(self):
        offers = {}
        payload = await self.api.coupons()
        if not isinstance(payload, dict) or not isinstance(
            payload.get("coupons"), list
        ):
            raise ValueError("invalid_response")
        for row in payload["coupons"]:
            if not isinstance(row, dict):
                raise ValueError("invalid_response")
            v = bm.Voucher.from_payload(row)
            if v.number:
                offers[v.key] = Coupon(
                    v.key,
                    v.discount,
                    {
                        "READY_TO_USE": "active",
                        "PENDING": "upcoming",
                        "BURNED": "used",
                    }.get(v.status, "unknown"),
                    v.status,
                    v.valid_from,
                    v.valid_to,
                    kind="voucher",
                )
        dashboard = await self.api.dashboard()
        sections = (
            dashboard.get("sections") if isinstance(dashboard, dict) else dashboard
        )
        if not isinstance(sections, list):
            raise ValueError("invalid_response")
        for section in sections:
            if not isinstance(section, dict):
                continue
            if str(section.get("type") or "").upper() != "CAROUSELS" or not section.get(
                "param"
            ):
                continue
            carousel = await self.api.carousel(str(section["param"]))
            if not isinstance(carousel, dict) or not isinstance(
                carousel.get("items"), list
            ):
                raise ValueError("invalid_response")
            for item in carousel["items"]:
                if not isinstance(item, dict):
                    continue
                kind = str(item.get("type") or "").upper()
                key = item.get("offer_id") or item.get("id")
                if not key:
                    continue
                if item.get("from_shakeomat") is True or (
                    str(carousel.get("type") or "").lower() == "j4u"
                    and kind in ("SINGLE_PRODUCT_PROMOTION", "ACTION")
                ):
                    external = "personal_" + str(key)
                    offers.setdefault(
                        external,
                        Coupon(
                            external,
                            kind,
                            "active",
                            kind,
                            item.get("available_from"),
                            item.get("available_to"),
                            kind="personal",
                        ),
                    )
                elif kind in ("SHAKEOMAT", "SHAKEOMAT_2", "SHAKEOMARKA"):
                    external = "shake_" + str(key)
                    offers.setdefault(
                        external,
                        Coupon(
                            external,
                            kind,
                            "available",
                            kind,
                            item.get("available_from"),
                            item.get("available_to"),
                            not cost_signal(item),
                            "shake",
                            metadata=metadata(item),
                        ),
                    )
        return list(offers.values())

    async def activate(self, offer):
        if offer.kind != "shake":
            raise ValueError
        await self.api.reveal_and_activate(offer.external.removeprefix("shake_"))


class DM(Adapter):
    caps = Capabilities("companion", "date")

    async def profile(self):
        await self.api.ensure_token()
        return Profile(self.api.data["user_id"])

    async def page(self, cursor):
        result = await self.api.page(cursor)
        self.partial = self.api.partial
        return result

    async def detail(self, row):
        return await self.api.detail(row)


class GatewayAdapter(Adapter):
    """GraphQL clients own their opaque pagination contracts."""

    async def page(self, cursor):
        return await self.api.page(cursor)

    async def detail(self, row):
        return await self.api.detail(row)


class Action(GatewayAdapter):
    caps = Capabilities("password", "opaque", products=("product_search",))

    async def profile(self):
        self.api.check()
        return Profile(self.api.data["user_id"])


class Zabka(GatewayAdapter):
    caps = Capabilities(
        "sms", "opaque", coupons=True, balance=True, deposits=True, refunds=True
    )

    async def profile(self):
        if self.api.auth:
            return Profile(await self.api.auth.identity())
        return Profile(str((await self.api.query("UserProfile"))["id"]))

    async def loyalty(self, profile):
        data = await self.api.query("LoyaltyProgram")
        profile.balance = string(data.get("points", data.get("balance")))
        profile.campaigns = tuple(clean(data.get("campaigns", [])))

    async def offers(self):
        return await self.api.offers(self.zone)


ADAPTERS = {
    "action": Action,
    "zabka": Zabka,
    "dm": DM,
    "kaufland": KauflandAdapter,
    "rossmann": Rossmann,
    "lidl_plus": Lidl,
    "biedronka": Biedronka,
}


def adapter(session, data, save, provider=None) -> Adapter:
    name = data["retailer"]
    if name == "action":
        return Action(action.Client(session, data))
    if name == "zabka":
        from . import zabka

        if not provider and not data.get("user_id"):
            raise LoginRequired("unsupported_authorization")
        auth = zabka.Authorization(session, provider, data, save)
        return Zabka(
            zabka.Client(
                session,
                None,
                {},
                auth=auth,
                deal_listing_id=getattr(provider, "deal_listing_id", None),
            )
        )
    if name == "dm":
        return DM(dm.Client(session, data, save))
    if name == "kaufland":
        return KauflandAdapter(Kaufland(session, data, save))
    if name == "rossmann":

        async def update(token, expiry):
            await save(dict(token=token, expiry=expiry))

        auth = RossmannAuth(
            session, token=data["token"], expiry=data["expiry"], save_token=update
        )
        return Rossmann(RossmannApi(session, auth, user_id=int(data["user_id"])))
    args = (session, data["access_token"], data["refresh_token"])
    if name == "lidl_plus":
        return Lidl(
            LidlPlusApi(
                *args,
                country=data["country"],
                language=data["language"],
                save_tokens=save,
            )
        )

    async def version(value):
        await save(dict(app_version=value))

    return Biedronka(
        BiedronkaApi(
            *args,
            save_tokens=save,
            app_version=data.get("app_version"),
            save_app_version=version,
        )
    )
