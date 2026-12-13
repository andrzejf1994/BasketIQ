import asyncio
from pathlib import Path

import probatio as vol
from ha_browser_companion import CompanionLoginFlow, CompanionStart
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import (
    async_create_clientsession,
    async_get_clientsession,
)

from .auth.browser import callback_value
from .const import DOMAIN, HOUSE, RETAILERS
from .database.store import Store, uid
from .retailers.adapters import ADAPTERS, AUTH_ERRORS, adapter
from .retailers.biedronka.auth import KeycloakLogin
from .retailers.biedronka.const import COMPANION_WAIT as B_WAIT
from .retailers.kaufland import Kaufland, Login
from .retailers.lidl_plus.auth import OAuthLogin
from .retailers.lidl_plus.const import COMPANION_WAIT as L_WAIT
from .retailers.lidl_plus.countries import COUNTRIES
from .retailers.rossmann.api import RossmannApi
from .retailers.rossmann.auth import RossmannAuth

password = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
)
required = vol.Required
optional = vol.Optional
ports = {"postgresql": 5432, "mysql": 3306, "mariadb": 3306}


def settings(data):
    return {
        required("name", default=data.get("name", "BasketIQ")): vol.All(
            str, vol.Length(min=1, max=120)
        ),
        optional(
            "person", **({"default": data["person"]} if data.get("person") else {})
        ): selector.EntitySelector(selector.EntitySelectorConfig(domain="person")),
        required("minutes", default=data.get("minutes", 60)): vol.All(
            vol.Coerce(int), vol.Range(min=5, max=1440)
        ),
    }


class Flow(CompanionLoginFlow, config_entries.ConfigFlow, domain=DOMAIN):
    companion_client_id = DOMAIN
    existing = None
    session = None
    login = None

    async def async_step_user(self, user_input=None):
        if not self.hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, HOUSE):
            return await self.async_step_database()
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {required("retailer"): vol.In(RETAILERS), **settings({})}
                ),
            )
        self.data = dict(user_input, country="PL")
        if self.data["retailer"] in ("lidl_plus", "kaufland"):
            return await self.async_step_region()
        return await self.authenticate()

    async def async_step_database(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="database",
                data_schema=vol.Schema(
                    {
                        required("engine", default="sqlite"): vol.In(
                            ["sqlite", *ports]
                        ),
                        **{
                            required("auto_" + r, default=False): bool
                            for r in RETAILERS
                            if r != "kaufland"
                        },
                    }
                ),
            )
        self.data = dict(user_input)
        if self.data["engine"] != "sqlite":
            return await self.async_step_external()
        return await self.check_db()

    async def async_step_external(self, user_input=None, errors=None):
        if user_input is not None:
            self.data.update(user_input)
            return await self.check_db()
        return self.async_show_form(
            step_id="external",
            errors=errors or {},
            data_schema=vol.Schema(
                {
                    required("host"): str,
                    required("port", default=ports[self.data["engine"]]): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=65535)
                    ),
                    required("database", default="basketiq"): str,
                    required("username"): str,
                    required("password"): password,
                    required("tls", default=True): bool,
                }
            ),
        )

    async def check_db(self):
        try:
            async with asyncio.timeout(25):
                db = await Store.open(
                    self.data, Path(self.hass.config.path("basketiq", "basketiq.db"))
                )
                await db.close()
        except Exception:
            if self.data["engine"] == "sqlite":
                return self.async_abort(reason="cannot_connect")
            return await self.async_step_external(errors={"base": "cannot_connect"})
        await self.async_set_unique_id(HOUSE)
        if self.existing:
            return self.async_update_reload_and_abort(self.existing, data=self.data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Household", data=self.data)

    async def async_step_region(self, user_input=None):
        if user_input is None:
            fields = {
                required("country", default="PL"): vol.In(
                    list(COUNTRIES)
                    if self.data["retailer"] == "lidl_plus"
                    else ["PL", "DE", "CZ", "SK", "RO", "BG", "HR", "MD"]
                )
            }
            if self.data["retailer"] == "lidl_plus":
                fields[optional("language")] = vol.Match("^[a-z]{2}$")
            return self.async_show_form(
                step_id="region", data_schema=vol.Schema(fields)
            )
        self.data.update(user_input)
        if self.data["retailer"] == "lidl_plus":
            country = COUNTRIES[self.data["country"]]
            self.data["language"] = country.locale(user_input.get("language"))
        return await self.authenticate()

    async def authenticate(self):
        if ADAPTERS[self.data["retailer"]].caps.auth == "password":
            return await self.async_step_credentials()
        if not self.companion_supervisor_present():
            return self.async_abort(reason="requires_companion")
        if self.hass.data.get("basketiq_browser"):
            return self.async_abort(reason="busy")
        self.hass.data["basketiq_browser"] = self.flow_id
        return await self.async_step_companion()

    async def async_remove(self):
        task = getattr(self, "_companion_task", None)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await super().async_remove()

    async def async_companion_start(self):
        session = async_get_clientsession(self.hass)
        lidl = self.data["retailer"] == "lidl_plus"
        self.login = (
            OAuthLogin(
                session, country=self.data["country"], language=self.data["language"]
            )
            if lidl
            else KeycloakLogin(session)
        )
        return CompanionStart(
            start_url=self.login.prepare(), wait=L_WAIT if lidl else B_WAIT
        )

    async def async_companion_finish(self, captured):
        try:
            code = callback_value(captured, "code")
            state = callback_value(captured, "state")
            if not code or (
                isinstance(self.login, OAuthLogin) and state != self.login.state
            ):
                return self.async_abort(reason="invalid_auth")
            self.data.update(await self.login.exchange_code(code, self.login.verifier))

            async def save(update):
                self.data.update(update)

            profile = await adapter(
                async_get_clientsession(self.hass), self.data, save
            ).profile()
            return await self.finish(profile.user_id)
        except AUTH_ERRORS:
            return self.async_abort(reason="invalid_auth")
        except Exception:
            return self.async_abort(reason="cannot_connect")

    async def async_companion_on_close(self):
        if self.hass.data.get("basketiq_browser") == self.flow_id:
            self.hass.data.pop("basketiq_browser")
        if self.session:
            self.session.detach()
            self.session = None
        self.login = None

    async def async_step_companion_failed(self, user_input=None):
        await self.async_companion_close()
        return self.async_abort(reason="requires_companion")

    async def async_step_credentials(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="credentials",
                data_schema=vol.Schema(
                    {required("username"): str, required("password"): password}
                ),
            )
        try:
            if self.data["retailer"] == "rossmann":
                session = async_get_clientsession(self.hass)
                auth = RossmannAuth(session)
                await auth.async_login(**user_input)
                user = await RossmannApi(session, auth).get_user()
                self.data.update(token=auth.token, expiry=auth.expiry)
                return await self.finish(str(user["id"]))
            self.session = async_create_clientsession(self.hass, auto_cleanup=False)
            self.login = Login(self.session, self.data["country"])
            return await self.kaufland(
                await self.login.begin(user_input["username"], user_input["password"])
            )
        except AUTH_ERRORS:
            return self.async_abort(reason="invalid_auth")
        except Exception:
            return self.async_abort(reason="cannot_connect")

    async def async_step_otp(self, user_input=None):
        if not user_input:
            return self.async_show_form(
                step_id="otp", data_schema=vol.Schema({required("code"): str})
            )
        try:
            return await self.kaufland(await self.login.submit(user_input["code"]))
        except Exception:
            return self.async_abort(reason="invalid_auth")

    async def kaufland(self, tokens):
        if tokens is None:
            return await self.async_step_otp()
        self.data.update(tokens)

        async def update(values):
            self.data.update(values)

        profile = await Kaufland(self.session, self.data, update).profile()
        return await self.finish(profile["sub"])

    async def finish(self, identity):
        if not identity:
            return self.async_abort(reason="invalid_auth")
        self.data["user_id"] = str(identity)
        key = uid(self.data["retailer"], str(identity))
        await self.async_set_unique_id(key)
        if self.existing:
            if self.existing.unique_id != key:
                return self.async_abort(reason="wrong_account")
            return self.async_update_reload_and_abort(self.existing, data=self.data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=self.data["name"], data=self.data)

    async def async_step_reauth(self, entry_data):
        self.existing = self._get_reauth_entry()
        self.data = dict(entry_data)
        return await self.authenticate()

    async def async_step_reconfigure(self, user_input=None):
        self.existing = self._get_reconfigure_entry()
        if self.existing.unique_id == HOUSE:
            if any(
                e.state == config_entries.ConfigEntryState.LOADED
                and e.unique_id != HOUSE
                for e in self._async_current_entries()
            ):
                return self.async_abort(reason="accounts_loaded")
            return await self.async_step_database()
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=vol.Schema(settings(self.existing.data)),
            )
        data = dict(self.existing.data)
        data.pop("person", None)
        return self.async_update_reload_and_abort(
            self.existing, title=user_input["name"], data={**data, **user_input}
        )
