from homeassistant.components.sensor import SensorEntity

from .entity import Entity, keys


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(Item(c, key) for key in keys(c, "sensor"))


class Item(Entity, SensorEntity):
    def __init__(self, c, key):
        super().__init__(c, key)
        if key in (
            "today",
            "week",
            "month",
            "year",
            "savings",
            "spending",
            "average_basket",
            "budget_remaining",
            "forecast_spending",
        ):
            self._attr_device_class = "monetary"
            self._attr_native_unit_of_measurement = c.currency
        if key == "budget_utilization":
            self._attr_native_unit_of_measurement = "%"
        if key in ("last_purchase", "last_sync"):
            self._attr_device_class = "timestamp"
        if key == "status":
            self._attr_device_class = "enum"
            self._attr_options = [
                "ready",
                "pending",
                "paused",
                "error",
                "partial",
                "authentication_failure",
                "api_failure",
                "parsing_failure",
                "database_failure",
                "rate_limited",
            ]

    @property
    def native_value(self):
        if self.key == "status" and not self.coordinator.last_update_success:
            return "error"
        return self.coordinator.data.get(self.key)
