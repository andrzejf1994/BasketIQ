"""Explicit, silent maintenance. Checkpoints never advance past a failed write."""

import asyncio
import json

import sqlalchemy as sa

from ..database import schema as s
from ..database.store import rows
from ..retailers.lidl_plus.models import PARSER_VERSION
from .reconcile import reconcile


def reconciles(receipt):
    return (
        reconcile(
            {
                "items": [vars(item) for item in receipt.items],
                "adjustments": [
                    {"kind": kind, "amount": amount}
                    for kind, _, amount in receipt.adjustments
                ],
                "complete": bool(receipt.items),
                "total": receipt.total,
            }
        )["status"]
        == "reconciled"
    )


async def repair(sync):
    if sync.name != "lidl_plus":
        raise ValueError("invalid_response")
    db, key = sync.db, sync.key
    job = await db.job(key, "repair")
    if job.get("revision") != PARSER_VERSION:
        job = await db.job(
            key, "repair", revision=PARSER_VERSION, cursor=None, count=0, conflicts=0
        )
    cursor = job.get("cursor") or ""
    conflicts = job.get("conflicts", 0) if cursor else 0
    count = job.get("count", 0) if cursor else 0
    await db.job(key, "repair", status="running", count=count)
    while not sync.cancel_history:
        async with db.transaction() as conn:
            query = (
                sa.select(s.receipts, s.raw.c.payload)
                .join(s.raw)
                .where(s.receipts.c.account == key, s.receipts.c.id > cursor)
                .order_by(s.receipts.c.id)
                .limit(1)
            )
            found = await rows(conn, query)
            if not found:
                break
            row = found[0]
            cursor = row["id"]
            version = await conn.scalar(
                sa.select(sa.func.max(s.sources.c.parser)).where(
                    s.sources.c.receipt == cursor
                )
            )
        raw = json.loads(row["payload"])
        if (version or 0) < PARSER_VERSION and raw.get("detail") and raw.get("summary"):
            r = sync.client.parse(raw["summary"], raw["detail"])
            if r.external != row["external"]:
                raise ValueError("source_conflict")
            if r.items:
                if row["total"] is not None:
                    r.total = row["total"]
                r.purchased = row["purchased"]
                r.currency = row["currency"]
                if reconciles(r):
                    r.source = "repair"
                try:
                    await db.save(key, sync.name, r, row["fingerprint"])
                except ValueError as exc:
                    if str(exc) != "source_conflict":
                        raise
                    # A duplicate may have its own manual mapping or exclusion.
                    # Keep this receipt intact and continue repairing others.
                    conflicts += 1
                else:
                    count += 1
        await db.job(key, "repair", cursor=cursor, count=count, conflicts=conflicts)
        await asyncio.sleep(0.01)
    await db.job(
        key,
        "repair",
        status="paused"
        if sync.cancel_history
        else "source_conflict"
        if conflicts
        else "success",
        cursor=cursor if sync.cancel_history else None,
    )


async def ensure_lidl_repaired(sync):
    job = await sync.db.job(sync.key, "repair")
    if job.get("revision") != PARSER_VERSION or job.get("status") in (
        "pending",
        "running",
    ):
        await maintain(sync, "repair", lambda: repair(sync), resume_on_cancel=True)


async def maintain(sync, job, work, *, resume_on_cancel=False):
    if sync.stopped or sync.lock.locked():
        return
    async with sync.lock:
        sync.task = asyncio.current_task()
        sync.cancel_history = False
        try:
            await work()
        except asyncio.CancelledError:
            await sync.db.job(
                sync.key, job, status="pending" if resume_on_cancel else "paused"
            )
            raise
        except Exception as exc:
            await sync.db.job(
                sync.key,
                job,
                status="source_conflict"
                if str(exc) == "source_conflict"
                else "partial_history",
            )
        finally:
            sync.task = None


async def statuses(sync, *, portal_configured=False):
    result = {}
    for job in await sync.db.list_rows(s.jobs, sync.key):
        if job["source"] not in ("web", "web_offers", "history", "repair", "current"):
            continue
        data = json.loads(job["payload"])
        result[job["source"]] = {
            k: data[k]
            for k in (
                "status",
                "auth",
                "count",
                "expected",
                "duplicates",
                "retry_deadline",
            )
            if k in data
        }
    for name, value in result.items():
        if value.get("status") == "running" and not sync.lock.locked():
            value["status"] = (
                "pending" if name == "web" and portal_configured else "paused"
            )
            if name == "web" and not portal_configured:
                value["auth"] = "reauth_required"
    if sync.name == "biedronka":
        result.setdefault(
            "web", {"auth": "pending" if portal_configured else "reauth_required"}
        )
    if sync.name == "dm":
        result.setdefault("current", {})["auth"] = (
            "reauth_required" if sync.client.api.reauth_required else "connected"
        )
    async with sync.db.transaction() as conn:
        receipts = s.receipts.c
        stored, missing = (
            await conn.execute(
                sa.select(
                    sa.func.count(),
                    sa.func.count(sa.case((receipts.complete.is_not(True), 1))),
                ).where(receipts.account == sync.key)
            )
        ).one()
    result.setdefault("history", {}).update(
        stored_unique=stored, missing_details=missing
    )
    return result
