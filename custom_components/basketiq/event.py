from homeassistant.components.event import EventEntity

from .entity import Entity, keys


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(Item(c, key) for key in keys(c, "event"))


class Item(Entity, EventEntity):
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.coordinator.events[self.key] = self.receive
        self.async_on_remove(lambda: self.coordinator.events.pop(self.key, None))

    def __init__(self, c, key):
        super().__init__(c, key)
        self._attr_event_types = [key]

    def receive(self, data):
        self._trigger_event(self.key, data)
        self.async_write_ha_state()
