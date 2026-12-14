import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal


def money(value: Any, minor=False) -> int | None:
    if value is None or value == "":
        return None
    amount = Decimal(str(value).replace(",", ".").replace(" ", "")) * (
        1 if minor else 100
    )
    if not amount.is_finite() or amount != amount.to_integral_value():
        raise ValueError("Invalid precision")
    return int(amount)


SECRET = re.compile(
    "auth|token|password|secret|cookie|authorization|access.?key|csrf|passwd|passcode|refresh.?key|credential|session|api.?key|bearer|jwt|signature|verifier",
    re.I,
)


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if not SECRET.search(k)}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, str):
        if value.lstrip().startswith(("{", "[")):
            try:
                return clean(json.loads(value, parse_float=str))
            except ValueError:
                pass
        if SECRET.search(value) or re.search(r"eyJ[\w-]+\.[\w-]+\.", value):
            return "[redacted]"
    return value


@dataclass(frozen=True)
class Product:
    name: str | None
    quantity: str | None = None
    unit: str | None = None
    price: int | None = None
    total: int | None = None
    external: str | None = None
    gtin: str | None = None
    refund: bool = False
    brand: str | None = None
    image: str | None = None
    link: str | None = None
    package: str | None = None
    net: int | None = None


@dataclass
class Receipt:
    external: str
    purchased: str | None
    currency: str | None
    total: int | None
    items: list[Product]
    raw: dict = field(repr=False)
    savings: int | None = None
    store: str | None = None
    adjustments: list[tuple[str, str | None, int | None]] = field(default_factory=list)
    net: int | None = None
    source: str = "mobile"
    parser: int = 1
    conflict: str | None = None


Status = Literal[
    "available", "upcoming", "active", "used", "expired", "unavailable", "unknown"
]


@dataclass
class Coupon:
    external: str
    title: str | None
    status: Status
    source: str | None
    start: str | None = None
    end: str | None = None
    free: bool = False
    kind: str = "coupon"
    products: tuple[str, ...] = ()
    metadata: dict = field(default_factory=dict)

    def evaluate(self, zone):
        now = datetime.now(UTC)
        for date, lower in [(self.end, False), (self.start, True)]:
            if not date:
                continue
            try:
                dt = datetime.fromisoformat(date)
            except ValueError, TypeError:
                self.free = False
                continue
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=zone)
            if self.status != "used":
                if not lower and dt <= now:
                    self.status = "expired"
                    break
                if lower and dt > now:
                    self.status = "upcoming"
        return self

    @property
    def eligible(self) -> bool:
        return (
            self.status == "available"
            and self.free is True
            and not self.metadata.get("blocked")
            and self.metadata.get("points", 0) == 0
        )
