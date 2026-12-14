"""Action mobile gateway. Persisted operation revision 2026-12-14."""

from decimal import Decimal
from time import time

from ..core.models import Product, Receipt, clean, money
from ..database.store import uid
from .graphql import ACTION, LoginRequired, execute
from .lidl_plus.auth import jwt_payload

QUERIES = {
    "Login": "fdadbefb3f77b135686494bf30dff1b50448af10b51ef263b35641018ef044c1",
    "GetReceiptList": "efb535771187ba5f52dc8d69640bd6604c1d8f43e279de492bf6caf8fdf3c50b",
    "GetReceiptDetails": "52ab71f798d6f34d7e39d035a8bc17b657976657b18fc8055b02dca2128e0010",
    "GetProductsByCodes": "b01f0324ce83ad96e48f47f934ba7eafc3e91815baf41da0be7d10514d074356",
    "SearchProducts": "ec1229df59e829d74c4ad033aad0eb538454b04ded5ff6aaf42a5c111cfcf91d",
    "GetCmsWeekdealsOverviewPage": "e6b3c055de18113245922093799968c662721658d05c96f799a5a26b15c12fc3",
    "GetCurrentUser": "f5bc7c5009174cd7301e1e2fab8bb88eb0e8870c6def6d08bb7716c89dae6c71",
}


def operation(name, variables):
    if name not in QUERIES or name == "GetCurrentUser":
        raise ValueError("operation_unavailable")
    return dict(
        operationName=name,
        variables=variables,
        extensions={"persistedQuery": {"version": 1, "sha256Hash": QUERIES[name]}},
    )


async def login(session, email, password):
    data = await execute(
        session,
        ACTION,
        operation("Login", {"input": {"email": email.strip(), "password": password}}),
    )
    info = data.get("login") or {}
    result = info.get("result") or {}
    if (
        info.get("error")
        or not isinstance(result.get("accessToken"), str)
        or not result["accessToken"]
    ):
        raise LoginRequired("token_rejected")
    access = result["accessToken"]
    # Email digest is only the account key, never proof of authentication.
    credentials = dict(
        user_id=uid("action-login", email.strip().casefold()), access_token=access
    )
    if isinstance(result.get("refreshToken"), str):
        credentials["refresh_token"] = result["refreshToken"]
    expiry = jwt_payload(access).get("exp")
    if isinstance(expiry, int):
        credentials["expiry"] = expiry
    return credentials


def exact(value):
    if isinstance(value, (bool, float)):
        raise ValueError("invalid_response")
    return money(value)


def parse(row, detail):
    from .adapters import gtin, string

    if detail and str(detail.get("id")) != str(row["id"]):
        raise ValueError("source_conflict")
    price = row.get("price") or {}
    actual = detail.get("price") or {}
    currency = price.get("currency") or actual.get("currency")
    total = exact(price.get("total"))
    paid = exact(actual.get("total"))
    conflict = total is not None and paid is not None and total != paid
    if actual.get("currency", currency) != currency:
        conflict = True
    items = []
    for p in detail.get("products") or []:
        prices = p["price"] if isinstance(p.get("price"), dict) else p
        code = string(p.get("productCode", p.get("code")))
        quantity = string(p.get("quantity"))
        if (
            isinstance(p.get("quantity"), (bool, float))
            or quantity is not None
            and not Decimal(quantity).is_finite()
        ):
            raise ValueError("invalid_response")
        # Retain regular price, VAT and discounts only as source fields.
        line = exact(prices.get("total", p.get("totalAmount")))
        items.append(
            Product(
                p.get("name"),
                quantity,
                p.get("unit"),
                exact(prices.get("adjustedSalePrice", prices.get("salePrice"))),
                line,
                external=code,
                gtin=gtin(p.get("gtin") or p.get("ean")),
                refund=bool(line is not None and line < 0),
            )
        )

    def private(data):
        return {
            k: v
            for k, v in data.items()
            if k not in ("barcode", "qrCode", "membershipId")
        }

    return Receipt(
        str(row["id"]),
        detail.get("dateTime") or row.get("dateTime"),
        currency,
        total if total is not None else paid,
        items,
        {"summary": private(row), "detail": private(detail)},
        conflict="total" if conflict else None,
    )


class Client:
    def __init__(self, session, data):
        self.session = session
        self.data = data
        self.rejected = False
        self.cache: dict[str, dict] = {}
        self.observed: dict[str, float] = {}

    def check(self):
        if self.rejected or self.data.get("expiry", time() + 60) <= time() + 5:
            raise LoginRequired("unauthorized")

    async def read(self, name, **variables):
        self.check()
        if name == "Login":
            raise ValueError("operation_unavailable")
        try:
            return await execute(
                self.session,
                ACTION,
                operation(name, variables),
                self.data["access_token"],
                read=True,
            )
        except LoginRequired:
            self.rejected = True
            raise

    async def page(self, cursor):
        variables = {"limit": 14}
        if cursor:
            variables["offset"] = cursor
        data = (await self.read("GetReceiptList", **variables))["receiptList"]
        batch, offset = data["receipts"], data["offset"]
        if (
            not isinstance(batch, list)
            or len(batch) > 100
            or (
                offset is not None
                and (
                    not batch
                    or type(offset) not in (str, int)
                    or isinstance(offset, int)
                    and offset < 0
                    or offset == cursor
                    or not offset
                )
            )
        ):
            raise ValueError("invalid_pagination")
        return batch, offset

    async def detail(self, row):
        detail = (await self.read("GetReceiptDetails", receiptId=row["id"]))["receipt"]
        return parse(row, detail or {})

    async def enrich(self, codes):
        pending = sorted(
            code for code in set(codes) if self.observed.get(code, 0) < time() - 21600
        )[:100]
        for first in range(0, len(pending), 20):
            batch = pending[first : first + 20]
            products = (await self.read("GetProductsByCodes", codes=batch))["products"]
            for item in products:
                code = str(item.get("code", item.get("productCode")))
                if code in batch:
                    self.cache[code] = public_product(item)
                    self.observed[code] = time()

    async def product_search(self, query, filters=None, pagination=None, sort_by=None):
        data = await self.read(
            "SearchProducts",
            input={
                "filters": filters or [],
                "pagination": pagination or {"limit": 20},
                "searchTerm": query,
                "sortBy": sort_by,
            },
        )
        results = data.get("searchProducts", data.get("products", []))
        if isinstance(results, dict):
            results = results.get("products", results.get("items", []))
        return [public_product(p) for p in results[:40]]

    async def weekly(self):
        data = await self.read("GetCmsWeekdealsOverviewPage")
        page = data.get("cmsWeekdealsOverviewPage", data)
        result = {}
        for period, key in (("current", "currentWeek"), ("upcoming", "nextWeek")):
            section = page.get(key, page.get(period))
            if isinstance(section, dict):
                section = section.get("products", section.get("promotions"))
            if isinstance(section, list):
                result[period] = [public_product(item) for item in section[:100]]
        if not result:
            raise ValueError("invalid_response")
        for field in ("catalog", "leaflet"):
            if isinstance(section := page.get(field), dict):
                result[field] = [public_product(section)]
        return result


def public_product(item):
    return clean(
        {
            k: item[k]
            for k in (
                "code",
                "productCode",
                "name",
                "title",
                "price",
                "currency",
                "category",
                "images",
                "image",
                "gtin",
                "ean",
                "startDate",
                "endDate",
            )
            if k in item
        }
    )
