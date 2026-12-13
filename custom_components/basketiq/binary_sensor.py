from homeassistant.components.binary_sensor import BinarySensorEntity

from .entity import Entity, keys


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(Item(c, key) for key in keys(c, "binary_sensor"))


class Item(Entity, BinarySensorEntity):
    @property
    def is_on(self):
        if not self.coordinator.last_update_success:
            return self.key == "problems"
        return self.coordinator.data.get(self.key)
