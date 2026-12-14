from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class Entity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.unique_id)},
            name=coordinator.entry.title,
            manufacturer="BasketIQ",
            model=coordinator.entry.data.get("retailer", "Household"),
            via_device_id=coordinator.household_device_id if coordinator.sync else None,
        )

    @property
    def available(self):
        return True

    @property
    def extra_state_attributes(self):
        if self.key == "status":
            return {
                "account": self.coordinator.key,
                "feature_status": self.coordinator.data.get("sync_features", {}),
                "last_error": self.coordinator.sync.report.get("last_error"),
                "retry_deadline": self.coordinator.sync.report.get("retry_deadline"),
            }
        return None


def keys(c, platform):
    if not c.sync:
        return {
            "sensor": [
                "receipts",
                "today",
                "week",
                "month",
                "year",
                "savings",
                "active",
                "last_sync",
                "average_basket",
                "unmapped_products",
                "pending_suggestions",
                "budget_remaining",
                "budget_utilization",
                "forecast_spending",
            ],
            "binary_sensor": ["problems", "analytics_available"],
            "button": ["refresh"],
        }.get(platform, [])
    caps = c.sync.client.caps
    fields = {
        "sensor": ["receipts", "spending", "last_purchase", "last_sync", "status"],
        "binary_sensor": ["connected"],
        "button": ["refresh"],
        "switch": ["enabled"],
        "event": ["new_receipt"],
    }
    if caps.balance:
        fields["sensor"].append("balance")
    if caps.coupons:
        fields["sensor"].extend(["available", "active"])
        fields["event"].append("new_coupon")
    if caps.activation or caps.shake:
        fields["switch"].append("auto_shake" if caps.shake else "auto")
        fields["button"].append("shake" if caps.shake else "activate_all")
    if caps.activation or caps.shake:
        fields["event"].append("action_confirmed")
    if caps.shake:
        fields["switch"].append("auto_shakeomarka")
    if c.sync.name == "lidl_plus" and c.entry.data.get("country") == "PL":
        fields["switch"].extend(["auto_gift", "auto_scratch"])
    return fields[platform]
