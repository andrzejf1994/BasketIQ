"""Native Home Assistant shopping list for BasketIQ."""

from datetime import date

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.exceptions import HomeAssistantError

from .const import HOUSE
from .database import schema as s
from .database.shopping import Shopping


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.unique_id == HOUSE:
        entity = ShoppingList(entry.runtime_data.db)
        entry.runtime_data.shopping_list = entity
        async_add_entities([entity], update_before_add=True)


class ShoppingList(TodoListEntity):
    _attr_unique_id = "basketiq_household_shopping"
    _attr_name = "Lista zakupów"
    _attr_should_poll = False
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, db):
        self.db = db

    async def async_update(self):
        items = await self.db.list_rows(s.todo_items)
        self._attr_todo_items = [
            TodoItem(
                uid=row["id"],
                summary=row["name"],
                status=TodoItemStatus(row["status"]),
                description=row["description"],
                due=date.fromisoformat(row["due"]) if row["due"] else None,
            )
            for row in sorted(items, key=lambda row: (row["created"], row["id"]))
        ]

    async def async_create_todo_item(self, item):
        await Shopping(self.db).update_item(item, create=True)
        await self.async_refresh_list()

    async def async_update_todo_item(self, item):
        try:
            await Shopping(self.db).update_item(item)
        except ValueError as exc:
            raise HomeAssistantError("Unknown To-do item") from exc
        await self.async_refresh_list()

    async def async_delete_todo_items(self, uids):
        async with self.db.transaction() as conn:
            await conn.execute(s.todo_items.delete().where(s.todo_items.c.id.in_(uids)))
        await self.async_refresh_list()

    async def async_refresh_list(self):
        await self.async_update()
        if self.hass:
            self.async_write_ha_state()
