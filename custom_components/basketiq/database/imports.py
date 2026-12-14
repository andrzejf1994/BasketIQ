"""Validated, local-only receipt imports in minor units."""

import csv
import io
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation

import probatio as vol
import sqlalchemy as sa

from ..core.models import Product, Receipt
from ..core.reconcile import reconcile
from . import schema as s
from .store import put, uid

MANUAL = uid("manual-account")
TEXT = vol.All(str, vol.Length(min=1, max=191))
MONEY = vol.All(int, vol.Range(min=-(10**12), max=10**12))
LINE = vol.Schema(
    {
        vol.Required("name"): TEXT,
        vol.Required("quantity"): TEXT,
        vol.Required("unit"): TEXT,
        vol.Required("total"): MONEY,
        vol.Optional("price"): MONEY,
        vol.Optional("net"): MONEY,
        vol.Optional("refund", default=False): bool,
    }
)
RECEIPT = vol.Schema(
    {
        vol.Required("external"): TEXT,
        vol.Required("purchased"): vol.All(
            str, datetime.fromisoformat, datetime.isoformat
        ),
        vol.Required("currency"): vol.Match(r"^[A-Z]{3}$"),
        vol.Required("total"): MONEY,
        vol.Required("items"): vol.All([LINE], vol.Length(min=1, max=200)),
        vol.Optional("adjustments", default=[]): vol.All(
            [
                {
                    vol.Required("kind"): vol.In(("discount", "deposit", "correction")),
                    vol.Required("amount"): MONEY,
                    vol.Optional("name"): TEXT,
                }
            ],
            vol.Length(max=50),
        ),
    }
)


def csv_receipts(source):
    purchases = {}
    reader = csv.DictReader(io.StringIO(source))
    required = {
        "external",
        "purchased",
        "currency",
        "total",
        "name",
        "quantity",
        "unit",
        "line_total",
    }
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError("Missing CSV columns")
    for row in reader:
        key = row["external"]
        header = {field: row[field] for field in ("external", "purchased", "currency")}
        header["total"] = int(row["total"])
        receipt = purchases.setdefault(key, {**header, "items": []})
        if any(receipt[field] != value for field, value in header.items()):
            raise ValueError("Inconsistent CSV receipt header")
        receipt["items"].append(
            {
                "name": row["name"],
                "quantity": row["quantity"],
                "unit": row["unit"],
                "total": int(row["line_total"]),
                "refund": row.get("refund", "").lower() == "true",
            }
        )
    return list(purchases.values())


def parse(source, format):
    data = csv_receipts(source) if format == "csv" else json.loads(source)
    if isinstance(data, dict):
        data = [data]
    validated = vol.All([RECEIPT], vol.Length(min=1, max=100))(data)
    result = []
    for row in validated:
        items = [Product(**item) for item in row["items"]]
        for item in items:
            try:
                quantity = Decimal(item.quantity)
            except InvalidOperation as exc:
                raise ValueError("Invalid line quantity") from exc
            if not quantity.is_finite() or not 0 < quantity <= 1_000_000:
                raise ValueError("Invalid line quantity")
        adjustments = row["adjustments"]
        if any(a["kind"] == "discount" and a["amount"] > 0 for a in adjustments):
            raise ValueError("Discount adjustments must be negative")
        receipt = Receipt(
            row["external"],
            row["purchased"],
            row["currency"],
            row["total"],
            items,
            {"source": "manual"},
            source="manual",
            adjustments=[(a["kind"], a.get("name"), a["amount"]) for a in adjustments],
        )
        check = reconcile(
            {
                **vars(receipt),
                "complete": True,
                "items": [vars(item) for item in items],
                "adjustments": adjustments,
            }
        )
        if check["status"] != "reconciled":
            raise ValueError("Imported receipt must reconcile")
        result.append((receipt, uid(row)))
    if len({receipt.external for receipt, _ in result}) != len(result):
        raise ValueError("Duplicate receipt identifiers")
    return result


async def import_receipts(db, purchases):
    inserted = 0
    async with db.transaction() as conn:
        if not await conn.scalar(
            sa.select(s.retailers.c.id).where(s.retailers.c.id == "manual")
        ):
            await put(conn, s.retailers, "manual", name="Zakupy ręczne")
        if not await conn.scalar(
            sa.select(s.accounts.c.id).where(s.accounts.c.id == MANUAL)
        ):
            await put(conn, s.accounts, MANUAL, retailer="manual", name="Zakupy ręczne")
        for receipt, fingerprint in purchases:
            existing = await conn.scalar(
                sa.select(s.receipts.c.fingerprint).where(
                    s.receipts.c.id == uid(MANUAL, receipt.external)
                )
            )
            if existing is not None:
                if existing != fingerprint:
                    raise ValueError("Manual receipt identifier already in use")
                continue
            inserted += await db.save_receipt(
                conn, MANUAL, "manual", receipt, fingerprint
            )
    return {"imported": inserted}
