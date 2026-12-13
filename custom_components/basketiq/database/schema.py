import sqlalchemy as sa
from sqlalchemy.dialects.mysql import LONGTEXT

meta = sa.MetaData()
text = sa.Text().with_variant(LONGTEXT(), "mysql", "mariadb")


def table(table_name, **fields):
    columns = [sa.Column("id", sa.String(64), primary_key=True)]
    for key, kind in fields.items():
        if isinstance(kind, str):
            col = sa.Column(key, sa.String(64), sa.ForeignKey(kind + ".id"), index=True)
        else:
            col = sa.Column(key, kind)
        columns.append(col)
    return sa.Table(table_name, meta, *columns)


ShortText = sa.String(191)
Integer = sa.BigInteger
version = table("basketiq_schema", revision=sa.Integer)
retailers = table("retailers", name=ShortText)
members = table("members", person=ShortText)
accounts = table("accounts", retailer="retailers", member="members", name=ShortText)
stores = table("stores", retailer="retailers", name=ShortText)
receipts = table(
    "receipts",
    account="accounts",
    external=ShortText,
    store="stores",
    purchased=ShortText,
    currency=sa.String(8),
    total=Integer,
    net=Integer,
    savings=Integer,
    complete=sa.Boolean,
    fingerprint=ShortText,
)
sa.Index("ix_purchase", receipts.c.account, receipts.c.purchased)
raw = table("raw_receipts", receipt="receipts", payload=text)
categories = table("categories", name=ShortText)
groups = table("equivalent_groups", name=ShortText)
canonical = table(
    "canonical_products",
    name=ShortText,
    category="categories",
    equivalent="equivalent_groups",
)
products = table(
    "products",
    retailer="retailers",
    external=ShortText,
    name=text,
    brand=ShortText,
    image=text,
    link=text,
    package=ShortText,
)
identifiers = table("identifiers", product="products", kind=ShortText, value=ShortText)
mappings = table(
    "mappings", product="products", canonical="canonical_products", provenance=ShortText
)
items = table(
    "items",
    receipt="receipts",
    product="products",
    name=text,
    quantity=ShortText,
    unit=ShortText,
    price=Integer,
    total=Integer,
    net=Integer,
    refund=sa.Boolean,
    gtin=ShortText,
    position=sa.Integer,
)
adjustments = table(
    "adjustments", receipt="receipts", kind=ShortText, name=text, amount=Integer
)
coupons = table(
    "coupons",
    account="accounts",
    external=ShortText,
    title=text,
    status=ShortText,
    source=ShortText,
    start=ShortText,
    end=ShortText,
    free=sa.Boolean,
    kind=ShortText,
    products=text,
)
history = table("coupon_history", coupon="coupons", stamp=ShortText, status=ShortText)
loyalty = table("loyalty", account="accounts", balance=ShortText, payload=text)
moves = table(
    "loyalty_transactions",
    account="accounts",
    external=ShortText,
    stamp=ShortText,
    amount=ShortText,
    payload=text,
)
state = table(
    "sync_state",
    account="accounts",
    success=ShortText,
    cursor=Integer,
    problem=ShortText,
)
runs = table("sync_runs", account="accounts", stamp=ShortText, status=ShortText)
sa.Index("uq_line", items.c.receipt, items.c.position, unique=True)
sa.Index("uq_payload", raw.c.receipt, unique=True)
sa.Index("uq_state", state.c.account, unique=True)
sa.Index("ix_identifiers", identifiers.c.kind, identifiers.c.value)
sa.Index("ix_coupon_status", coupons.c.account, coupons.c.status)
audit = table("audit", account="accounts", stamp=ShortText, action=ShortText)
