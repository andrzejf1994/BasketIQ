from homeassistant.components.button import ButtonEntity

from .entity import Entity, keys


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(Item(c, key) for key in keys(c, "button"))


class Item(Entity, ButtonEntity):
    async def async_press(self):
        if self.key == "refresh":
            await self.coordinator.refresh()
        else:
            await self.coordinator.activate("*")
