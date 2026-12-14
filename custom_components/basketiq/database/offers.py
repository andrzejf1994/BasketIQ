"""User-confirmed coupon links. Titles alone supply no product identity."""

import json

import sqlalchemy as sa

from . import schema as s
from .store import put, rows, uid

TARGETS = {"product": s.canonical, "group": s.groups, "category": s.categories}


class Offers:
    def __init__(self, db):
        self.db = db

    async def link(self, coupon, scope, target, enabled):
        relation = TARGETS[scope]
        key = uid(coupon, scope, target)
        async with self.db.transaction() as conn:
            if enabled:
                if not await conn.scalar(
                    sa.select(relation.c.id).where(relation.c.id == target)
                ):
                    raise ValueError("Unknown coupon target")
                await put(
                    conn,
                    s.coupon_targets,
                    key,
                    coupon=coupon,
                    scope=scope,
                    target=target,
                )
            else:
                await conn.execute(
                    s.coupon_targets.delete().where(s.coupon_targets.c.id == key)
                )

    async def permits_automatic(self, account, coupon):
        """Keep existing defaults unless the administrator enables filtering."""
        rules = s.rules.alias("coupon_policy")
        async with self.db.transaction() as conn:
            setting = await conn.scalar(
                sa.select(s.rules.c.included).where(
                    s.rules.c.id == uid("account", account, "coupon_auto")
                )
            )
            if setting is None:
                setting = await conn.scalar(
                    sa.select(s.rules.c.included).where(
                        s.rules.c.id == uid("household", "household", "coupon_auto")
                    )
                )
            if not setting:
                return True
            return bool(
                await conn.scalar(
                    sa.select(s.coupon_targets.c.id)
                    .join(
                        rules,
                        sa.and_(
                            rules.c.scope == s.coupon_targets.c.scope,
                            rules.c.target == s.coupon_targets.c.target,
                        ),
                    )
                    .where(
                        s.coupon_targets.c.coupon == coupon,
                        rules.c.purpose == "coupon_auto",
                        rules.c.included.is_(True),
                    )
                    .limit(1)
                )
            )

    async def list(self, account, limit, offset):
        async with self.db.transaction() as conn:
            offers = await rows(
                conn,
                s.coupons.select()
                .where(s.coupons.c.account == account)
                .order_by(s.coupons.c.id)
                .limit(limit)
                .offset(offset),
            )
            details = {
                r["coupon"]: json.loads(r["payload"])
                for r in await rows(
                    conn,
                    s.offer_details.select().where(
                        s.offer_details.c.coupon.in_([offer["id"] for offer in offers])
                    ),
                )
            }
            links = await rows(
                conn,
                s.coupon_targets.select().where(
                    s.coupon_targets.c.coupon.in_([offer["id"] for offer in offers])
                ),
            )
        for offer in offers:
            offer["metadata"] = details.get(offer["id"], {})
            offer["products"] = json.loads(offer["products"])
            offer["matches"] = [link for link in links if link["coupon"] == offer["id"]]
        return offers

    async def for_groups(self, groups):
        canonical = s.canonical.c
        target = s.coupon_targets.c
        matches = sa.or_(
            sa.and_(target.scope == "product", target.target == canonical.id),
            sa.and_(target.scope == "category", target.target == canonical.category),
            sa.and_(target.scope == "group", target.target == canonical.equivalent),
        )
        query = sa.select(
            canonical.equivalent,
            s.coupons.c.id,
            s.coupons.c.title,
            s.coupons.c.status,
            s.coupons.c.start,
            s.coupons.c.end,
            s.accounts.c.retailer,
        ).select_from(
            s.canonical.join(s.coupon_targets, matches).join(s.coupons).join(s.accounts)
        )
        query = query.where(
            canonical.equivalent.in_(groups),
            s.coupons.c.status.in_(("active", "available")),
        ).distinct()
        async with self.db.transaction() as conn:
            return await rows(
                conn, query.order_by(s.coupons.c.end, s.coupons.c.id).limit(200)
            )
