from homeassistant.components.switch import SwitchEntity

from .entity import Entity, keys


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities(Item(c, key) for key in keys(c, "switch"))


class Item(Entity, SwitchEntity):
    @property
    def is_on(self):
        return (
            self.coordinator.enabled
            if self.key == "enabled"
            else self.coordinator.automatic
            if self.key in ("auto", "auto_shake")
            else self.coordinator.entry.options.get(self.key, False)
        )

    async def change(self, value):
        c = self.coordinator
        key = "auto" if self.key == "auto_shake" else self.key
        self.hass.config_entries.async_update_entry(
            c.entry, options={**c.entry.options, key: value}
        )
        if value:
            await c.async_refresh()
        else:
            c.async_set_updated_data(await c.read())

    async def async_turn_on(self, **kwargs):
        await self.change(True)

    async def async_turn_off(self, **kwargs):
        await self.change(False)
