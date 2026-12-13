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
