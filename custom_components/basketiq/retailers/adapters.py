from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from ..core.models import Coupon, Product, Receipt, clean, money
from .biedronka import models as bm
from .biedronka.api import BiedronkaApi
from .biedronka.exceptions import BiedronkaAuthError, BiedronkaError
from .kaufland import Kaufland, Unauthorized
from .lidl_plus import models as lm
from .lidl_plus.api import LidlPlusApi
from .lidl_plus.countries import COUNTRIES
from .lidl_plus.exceptions import LidlPlusAuthError
from .rossmann import models as rm
from .rossmann.api import RossmannApi
from .rossmann.auth import RossmannAuth
from .rossmann.exceptions import RossmannAuthError

AUTH_ERRORS = (BiedronkaAuthError, LidlPlusAuthError, RossmannAuthError, Unauthorized)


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


class Adapter:
    caps: Capabilities
    api: Any
    zone = ZoneInfo("Europe/Warsaw")

    def __init__(self, api):
        self.api = api

    async def profile(self) -> Profile:
        raise NotImplementedError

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
        "offset",
        True,
        True,
        card=True,
        balance=True,
        products=("get_coupon_products", "check_availability"),
    )

    async def profile(self):
        user = await self.api.get_user()
        card = await self.api.get_loyalty_card(int(user["id"]))
        return Profile(
            str(user["id"]),
            string(card.get("Number")),
            string(card.get("LoyaltyPointsAmount")),
        )

    def key(self, row):
        field = "orderId" if int(row["orderType"]) == 5 else "transactionId"
        if not row.get(field):
            raise ValueError("Missing order ID")
        return rm.order_key(row)

    async def page(self, cursor):
        result = await self.api.get_orders(
            self.api.user_id, start_index=cursor, rows_count=15
        )
        rows = result["orders"]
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
        return done, cursor + len(rows) if len(rows) >= 15 else None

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
                )
            )
        return offers

    async def activate(self, offer):
        await self.api.activate_coupon(int(offer.external))


class Lidl(Adapter):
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
        return rows, cursor + 1 if rows or cursor == 0 else None

    async def detail(self, row):
        data = await self.api.ticket(self.key(row))
        currency = data.get("currency")
        if isinstance(currency, dict):
            currency = currency.get("code")
        items = [
            Product(
                p.get("name"),
                string(p.get("quantity")),
                "kg" if p.get("isWeight") is True else None,
                money(p.get("currentUnitPrice")),
                money(p.get("originalAmount")),
                string(p.get("codeInput")),
            )
            for p in lm.slim_ticket_lines(data)
        ]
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
            money(row.get("totalAmount", row.get("total_price"))),
            items,
            dict(summary=row, detail=data),
            store=(row.get("vendor") or {}).get("name"),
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
                    c.valid_from,
                    c.valid_to,
                    c.can_activate()
                    and c.promo_type == "Standard"
                    and not cost_signal(row),
                )
            )
        return offers

    async def activate(self, offer):
        await self.api.activate_promotion(offer.external)


class Biedronka(Adapter):
    caps = Capabilities(
        "companion",
        "page",
        True,
        shake=True,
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
        return Profile(card, card)

    async def loyalty(self, profile):
        balances = bm.wallet_balances(await self.api.wallets())
        campaigns = []
        moves = []
        for row in await self.api.loyalty_actions():
            action = bm.LoyaltyAction.from_payload(row, balances)
            if not action:
                continue
            campaigns.append(asdict(action))
            if action.wallet_id and action.unit != "naklejki":
                try:
                    data = await self.api.wallet_history(
                        action.wallet_id,
                        datetime.now(self.zone).isoformat(timespec="seconds"),
                    )
                except BiedronkaAuthError:
                    raise
                except BiedronkaError:
                    continue
                moves.extend(
                    asdict(m) for m in bm.wallet_moves(data, action.wallet_id, action)
                )
        profile.campaigns = tuple(campaigns)
        profile.transactions = tuple(moves)

    async def page(self, cursor):
        page = cursor + 1
        data = await self.api.transactions(page)
        rows = data["transactions"]
        return rows, page if data.get("next_page") or int(
            data.get("page_count") or 1
        ) > page else None

    async def detail(self, row):
        key = self.key(row)
        data = None
        if row.get("is_e_receipt_available"):
            try:
                data = await self.api.e_receipt(key)
            except BiedronkaAuthError:
                raise
            except BiedronkaError:
                pass
        lines = bm.slim_receipt_lines(data)
        fiscal = any("sellLine" in line for line in lines)
        raw = {"summary": row, "fiscal": data}
        if not fiscal:
            raw["detail"] = await self.api.transaction_details(key)
            lines = bm.slim_receipt_lines(raw["detail"])
        items = []
        adjustments = []
        for line in lines:
            if p := line.get("sellLine"):
                items.append(
                    Product(
                        p.get("name"),
                        string(p.get("quantity")),
                        None,
                        money(p.get("price"), fiscal),
                        money(p.get("total"), fiscal),
                        gtin=gtin(p.get("ean")),
                        refund=bool(p.get("isStorno")),
                    )
                )
            if d := line.get("discountLine"):
                adjustments.append(("discount", None, money(d.get("value"), fiscal)))
        return Receipt(
            key,
            row.get("date"),
            "PLN",
            money(row.get("total_price")),
            items,
            raw,
            store=row.get("store_name"),
            adjustments=adjustments,
        )

    async def offers(self):
        offers = []
        for row in (await self.api.coupons())["coupons"]:
            v = bm.Voucher.from_payload(row)
            if v.number:
                offers.append(
                    Coupon(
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
                )
        dashboard = await self.api.dashboard()
        for section in (
            dashboard if isinstance(dashboard, list) else dashboard["sections"]
        ):
            if section.get("type") != "CAROUSELS" or not section.get("param"):
                continue
            carousel = await self.api.carousel(str(section["param"]))
            for item in carousel.get("items", []):
                kind = item.get("type")
                key = item.get("offer_id") or item.get("id")
                if not key:
                    continue
                if kind in ("SHAKEOMAT", "SHAKEOMAT_2", "SHAKEOMARKA"):
                    offers.append(
                        Coupon(
                            "shake_" + str(key),
                            kind,
                            "available",
                            kind,
                            item.get("available_from"),
                            item.get("available_to"),
                            not cost_signal(item),
                            "shake",
                        )
                    )
                elif (
                    item.get("from_shakeomat")
                    or str(carousel.get("type")).lower() == "j4u"
                ):
                    offers.append(
                        Coupon(
                            "personal_" + str(key),
                            kind,
                            "active",
                            kind,
                            item.get("available_from"),
                            item.get("available_to"),
                            kind="personal",
                        )
                    )
        return offers

    async def activate(self, offer):
        if offer.kind != "shake":
            raise ValueError
        await self.api.reveal_and_activate(offer.external.removeprefix("shake_"))


ADAPTERS = {
    "kaufland": KauflandAdapter,
    "rossmann": Rossmann,
    "lidl_plus": Lidl,
    "biedronka": Biedronka,
}


def adapter(session, data, save) -> Adapter:
    name = data["retailer"]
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
