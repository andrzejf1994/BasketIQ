"""Serialized action ledger. A committed request is never blindly resubmitted."""

import asyncio
from datetime import datetime

import sqlalchemy as sa

from ..database import schema as s
from ..database.store import dump, put, rows, stamp, uid
from .policy import reason


async def reserve(sync, kind, external, identity, blocked=None):
    key = uid(sync.key, kind, identity)
    async with sync.db.transaction() as conn:
        old = await conn.scalar(
            sa.select(s.actions.c.state).where(s.actions.c.id == key)
        )
        if old in ("pending", "confirmed"):
            return None
        await put(
            conn,
            s.actions,
            key,
            account=sync.key,
            kind=kind,
            external=external,
            state="blocked" if blocked else "pending",
            decision=blocked or "eligible",
            requested=None if blocked else stamp(),
            retry="none" if blocked else "status_only",
            payload="{}",
        )
    return None if blocked else key


async def confirm(sync, key, external, result):
    async with sync.db.transaction() as conn:
        update = await conn.execute(
            s.actions.update()
            .where(
                s.actions.c.id == key,
                s.actions.c.account == sync.key,
                s.actions.c.state == "pending",
            )
            .values(
                state="confirmed", confirmed=stamp(), retry="none", payload=dump(result)
            )
        )
    if update.rowcount:
        sync.emit("action_confirmed", external)


async def pending(sync, kind=None):
    async with sync.db.transaction() as conn:
        query = s.actions.select().where(
            s.actions.c.account == sync.key, s.actions.c.state == "pending"
        )
        if kind:
            query = query.where(s.actions.c.kind == kind)
        return await rows(conn, query.order_by(s.actions.c.requested).limit(100))


async def recover_coupons(sync, offers):
    for action in await pending(sync):
        if action["kind"] not in ("coupon", "shake"):
            continue
        external = action["external"]
        key = (
            "personal_" + external.removeprefix("shake_")
            if action["kind"] == "shake"
            else external
        )
        if (
            key in offers
            and offers[key].status == "active"
            and (key == external or external not in offers)
        ):
            await confirm(sync, action["id"], external, {"status": "active"})


REWARD_FIELDS = {
    "id",
    "title",
    "name",
    "description",
    "image",
    "country",
    "isEligible",
    "isFree",
    "isEarned",
    "isExpired",
    "isOpened",
    "isRedeemed",
    "isProcessing",
    "locked",
    "startValidityDate",
    "endValidityDate",
    "requiresChoice",
    "choices",
    "activationCost",
    "pricePoints",
    "requiresSelection",
    "requiresPayment",
    "requiresConsent",
}


def reward_reason(row, zone, *, container=False):
    if (
        not isinstance(row, dict)
        or (not container and not row.get("id"))
        or (
            (not container or "isEligible" in row) and row.get("isEligible") is not True
        )
    ):
        return "ineligible_coupon"
    if set(row) - REWARD_FIELDS:
        return "unknown_cost"
    if row.get("country", "PL") != "PL" or row.get("isEarned", True) is not True:
        return "restricted"
    if ((not container or "isFree" in row) and row.get("isFree") is not True) or reason(
        row
    ):
        return "unknown_cost"
    if any(
        row.get(k)
        for k in ("isOpened", "isRedeemed", "requiresChoice", "choices", "isExpired")
    ):
        return "restricted"
    for field in ("startValidityDate", "endValidityDate"):
        if value := row.get(field):
            try:
                dt = datetime.fromisoformat(value)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=zone)
                if (field == "startValidityDate") != (dt <= datetime.now(zone)):
                    return "restricted"
            except TypeError, ValueError:
                return "restricted"
    return None


async def poll(sync, kind, external, key, attempts=3):
    for i in range(attempts):
        if i:
            await asyncio.sleep(i)
        result = await sync.client.api.reward(kind, external, "status")
        if (
            result.get("status") in ("COMPLETED", "CONFIRMED")
            and str(result.get("boxId" if kind == "gift" else "lotteryId", external))
            == external
            and isinstance(result.get("reward"), dict)
            and result["reward"].get("id")
        ):
            await confirm(
                sync,
                key,
                external,
                {
                    "status": "confirmed",
                    "reward_type": str(result["reward"].get("type", ""))[:60],
                },
            )
            return "confirmed"
    return "pending"


async def rewards(sync, kind, external=None, *, automatic=False, lottery=None):
    """Call only under the account lock after validating the account."""
    api = sync.client.api
    if (
        sync.name != "lidl_plus"
        or api.country != "PL"
        or kind not in ("gift", "scratch")
    ):
        raise ValueError("unsupported_action")
    job = kind + "_offers"
    saved = await sync.db.job(sync.key, job)
    if kind == "gift" and not getattr(api, "reward_user", None):
        raise ValueError("missing_reward_identity")
    if kind == "scratch":
        lottery = (
            lottery or external or getattr(api, "lottery", None) or saved.get("lottery")
        )
        if not lottery:
            return "unavailable"
    outstanding = await pending(sync, kind)
    for action in outstanding[:3]:
        await poll(sync, kind, action["external"], action["id"], 1)
    if outstanding:
        return "pending" if await pending(sync, kind) else "confirmed"
    detail = await api.reward(kind, lottery, "detail")
    choices = detail.get("boxes", []) if kind == "gift" else [detail]
    if not isinstance(choices, list) or len(choices) > 50:
        raise ValueError("invalid_response")
    options = []
    for choice in choices:
        if not isinstance(choice, dict) or not choice.get("id"):
            continue
        why = reward_reason(choice, sync.client.zone)
        if kind == "scratch" and choice.get("isEarned") is not True:
            why = "ineligible_coupon"
        if kind == "gift" and (
            reason(detail)
            or reward_reason(
                {k: v for k, v in detail.items() if k != "boxes"},
                sync.client.zone,
                container=True,
            )
        ):
            why = "restricted"
        options.append({"id": str(choice["id"]), "blocked": why})
    await sync.db.job(sync.key, job, options=options, lottery=lottery)
    if automatic:
        if (
            len(choices) != 1
            or len(options) != 1
            or detail.get("requiresChoice")
            or detail.get("choices")
        ):
            return "selection_required"
        external = options[0]["id"]
    if external is None:
        return "available"
    selected = next((x for x in options if x["id"] == external), None)
    if not selected or (kind == "scratch" and external != lottery):
        raise ValueError("ineligible_coupon")
    key = await reserve(sync, kind, external, external, selected["blocked"])
    if selected["blocked"]:
        raise ValueError("ineligible_coupon")
    if not key:
        return "already_requested"
    await api.reward(kind, external, "open")
    return await poll(sync, kind, external, key)


async def overview(sync):
    """Admin panel only. Credentials and partner identities are never returned."""
    data = {}
    if sync.name == "action":
        data["weekly"] = await sync.db.job(sync.key, "weekly")
    if sync.name == "lidl_plus" and sync.client.api.country == "PL":
        for kind in ("gift", "scratch"):
            data[kind] = (await sync.db.job(sync.key, kind + "_offers")).get(
                "options", []
            )
    async with sync.db.transaction() as conn:
        data["actions"] = await rows(
            conn,
            sa.select(
                s.actions.c.kind,
                s.actions.c.external,
                s.actions.c.state,
                s.actions.c.decision,
                s.actions.c.requested,
                s.actions.c.confirmed,
            )
            .where(s.actions.c.account == sync.key)
            .order_by(s.actions.c.requested.desc())
            .limit(12),
        )
    return data


async def manual(account, operation, value=None):
    """Only explicit open/reveal operations may issue a mutation."""
    from datetime import UTC, timedelta

    from ..retailers.transport import RateLimited

    if not account or not account.enabled:
        raise ValueError("unsupported_action")
    sync = account.sync
    await sync.load_report()
    sync.check_available()
    async with sync.lock, asyncio.timeout(90):
        try:
            if operation == "action_search" and sync.name == "action" and value:
                await sync.profile()
                return {
                    "products": await sync.client.product("product_search", query=value)
                }
            if operation == "coupon_products" and sync.name == "rossmann" and value:
                await sync.profile()
                item = (await sync.coupons()).get(value)
                if not item:
                    raise ValueError("ineligible_coupon")
                await sync.client.check_offer(item)
                data = await sync.client.api.get_coupon_products(int(value))
                products = data.get("Products", data.get("products"))
                if not isinstance(products, list):
                    raise ValueError("invalid_response")
                item.products = tuple(
                    dict.fromkeys(
                        (
                            *item.products,
                            *(str(p["Id"]) for p in products[:20] if p.get("Id")),
                        )
                    )
                )
                async with sync.db.transaction() as conn:
                    await put(
                        conn,
                        s.coupons,
                        uid(sync.key, value),
                        products=dump(item.products),
                    )
                return {"products": list(item.products)}
            if sync.name != "lidl_plus" or operation not in (
                "open_gift",
                "reveal_scratch",
                "gift_status",
                "scratch_status",
            ):
                raise ValueError("unsupported_action")
            await sync.profile()
            kind = "gift" if operation.startswith(("open", "gift")) else "scratch"
            read = operation.endswith("_status")
            if not read and not value:
                raise ValueError("ineligible_coupon")
            result = await rewards(
                sync,
                kind,
                None if read else value,
                lottery=value if kind == "scratch" else None,
            )
            return {"result": result, **await overview(sync)}
        except RateLimited as exc:
            sync.retry_reason = "rate_limited"
            sync.retry = datetime.now(UTC) + timedelta(seconds=exc.wait)
            sync.report.setdefault("status", "rate_limited")
            sync.report.update(
                retry_reason=sync.retry_reason, retry_deadline=sync.retry.isoformat()
            )
            async with sync.db.transaction() as conn:
                await put(
                    conn,
                    s.sync_reports,
                    sync.key,
                    account=sync.key,
                    payload=dump(sync.report),
                )
            raise ValueError("rate_limited") from None
