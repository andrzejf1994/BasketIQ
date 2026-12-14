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

# Revision 3 keeps catalog edits separate from retailer-owned data.
category_options = table("category_options", parent="categories", archived=sa.Boolean)
assignments = table(
    "catalog_assignments",
    scope=ShortText,
    target=ShortText,
    canonical="canonical_products",
)
sa.Index(
    "uq_catalog_scope_target", assignments.c.scope, assignments.c.target, unique=True
)
mapping_log = table(
    "catalog_mapping_log",
    assignment="catalog_assignments",
    previous=sa.String(64),
    current=sa.String(64),
    stamp=ShortText,
)
rules = table(
    "catalog_rules",
    scope=ShortText,
    target=ShortText,
    purpose=ShortText,
    included=sa.Boolean,
)
sa.Index("ix_catalog_rules", rules.c.purpose, rules.c.scope, rules.c.target)
revision_3 = (category_options, assignments, mapping_log, rules)
purchase_date = sa.Index("ix_basketiq_purchase_date", receipts.c.purchased)

# Revision 4 stores budget limits and historical monthly overrides.
budgets = table(
    "budget_limits",
    name=ShortText,
    currency=sa.String(8),
    scope=ShortText,
    target=ShortText,
    period=sa.String(7),
    amount=Integer,
    threshold=sa.Integer,
)
revision_4 = (budgets,)

# Revision 5 persists suggestion feedback and the owned To-do list.
suggestions = table(
    "shopping_suggestions",
    equivalent="equivalent_groups",
    unit=ShortText,
    last_purchase=ShortText,
    predicted=ShortText,
    status=ShortText,
    name=ShortText,
    quantity=ShortText,
    confidence=ShortText,
    snooze=ShortText,
    todo_id=sa.String(64),
)
todo_items = table(
    "shopping_todo",
    name=ShortText,
    description=text,
    status=ShortText,
    due=ShortText,
    created=ShortText,
)
ai_cache = table(
    "ai_classification_cache", entity=ShortText, stamp=ShortText, payload=text
)
revision_5 = (suggestions, todo_items, ai_cache)
MIGRATIONS = {3: revision_3, 4: revision_4, 5: revision_5}


# Revision 6 preserves notification deduplication and To-do policy.
notification_log = table(
    "basketiq_notification_log",
    kind=ShortText,
    stamp=ShortText,
)
automation = table(
    "shopping_automation",
    equivalent="equivalent_groups",
    add_enabled=sa.Boolean,
    lead_days=sa.Integer,
    minimum_confidence=sa.Integer,
)
MIGRATIONS[6] = (notification_log, automation)


# Revision 7 stores only allocated basket-discount deltas.
line_discounts = table("allocated_line_discounts", amount=Integer)
MIGRATIONS[7] = (line_discounts,)


# Revision 8 contains user-confirmed package definitions keyed by retailer product.
packages = table(
    "catalog_packages",
    size=ShortText,
    unit=ShortText,
    count=sa.Integer,
)
MIGRATIONS[8] = (packages,)


# Revision 9 stores explicitly approved coupon associations.
coupon_targets = table(
    "catalog_coupon_targets",
    coupon="coupons",
    scope=ShortText,
    target=ShortText,
)
MIGRATIONS[9] = (coupon_targets,)


# Revision 10 contains explicit stock corrections and recurrence overrides.
stock_overrides = table(
    "shopping_stock_overrides",
    equivalent="equivalent_groups",
    unit=ShortText,
    quantity=ShortText,
    observed=ShortText,
    interval=sa.Integer,
)
MIGRATIONS[10] = (stock_overrides,)
product_splits = table("catalog_product_splits", changes=text)
external_todo = table(
    "shopping_external_todo",
    suggestion="shopping_suggestions",
    entity=ShortText,
    item_uid=text,
    status=ShortText,
    created=ShortText,
)
package_successors = table("price_package_successors", stamp=ShortText)
ai_queue = table(
    "classification_queue",
    entity=ShortText,
    item=sa.String(64),
    status=ShortText,
    batch_size=sa.Integer,
    attempts=sa.Integer,
    payload=text,
    stamp=ShortText,
)
MIGRATIONS[11] = (product_splits, external_todo, package_successors, ai_queue)
sync_reports = table("sync_reports", account="accounts", payload=text)
MIGRATIONS[12] = (sync_reports,)
sources = table(
    "receipt_sources",
    receipt="receipts",
    source=ShortText,
    external=ShortText,
    parser=sa.Integer,
    conflict=ShortText,
    amount=Integer,
    stamp=ShortText,
)
jobs = table("source_jobs", account="accounts", source=ShortText, payload=text)
catalog_snapshots = table(
    "catalog_snapshots",
    retailer="retailers",
    external=ShortText,
    stamp=ShortText,
    payload=text,
)
MIGRATIONS[13] = (sources, jobs, catalog_snapshots)
offer_details = table("offer_details", coupon="coupons", payload=text)
actions = table(
    "reward_actions",
    account="accounts",
    kind=ShortText,
    external=ShortText,
    state=ShortText,
    decision=ShortText,
    requested=ShortText,
    confirmed=ShortText,
    retry=ShortText,
    payload=text,
)
MIGRATIONS[14] = (offer_details, actions)
category_labels = table("category_labels", source_id=text, english=ShortText)
names = table(
    "catalog_names",
    retailer=sa.String(32),
    label=ShortText,
    digest=sa.String(64),
    prefix=sa.String(64),
    candidates=text,
)
sa.Index("uq_name_retailer_digest", names.c.retailer, names.c.digest, unique=True)
sa.Index("ix_name_digest", names.c.digest)
sa.Index("ix_name_prefix", names.c.prefix)
classified = table(
    "classified_items",
    target="catalog_names",
    method=ShortText,
    digest=sa.String(64),
    retailer=sa.String(32),
)
sa.Index("ix_classified_digest", classified.c.digest)
catalog_state = table("catalog_state", payload=text)
MIGRATIONS[15] = (category_labels, names, classified, catalog_state)
REVISION = max(MIGRATIONS)
