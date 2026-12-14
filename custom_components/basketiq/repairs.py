from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN


def database_issue(hass, broken):
    if broken:
        ir.async_create_issue(
            hass,
            DOMAIN,
            "database",
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="database",
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, "database")


def portal_issue(hass, entry, required):
    key = "portal_" + entry.entry_id
    if required:
        ir.async_create_issue(
            hass,
            DOMAIN,
            key,
            config_entry_id=entry.entry_id,
            data={"entry_id": entry.entry_id},
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="portal",
            translation_placeholders={"name": entry.title},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, key)


async def async_create_fix_flow(hass, issue_id, data):
    from homeassistant.components.repairs import RepairsFlow

    from .config_flow import AccountSteps

    class PortalRepair(AccountSteps, RepairsFlow):
        async def async_step_init(self, user_input=None):
            self.existing = self.hass.config_entries.async_get_entry(data["entry_id"])
            if not self.existing or self.existing.data.get("retailer") != "lidl_plus":
                return self.async_abort(reason="wrong_account")
            return await self.async_step_portal_connection()

    return PortalRepair()
