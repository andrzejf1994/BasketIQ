import asyncio
import logging
import re
from pathlib import Path

import probatio as vol
from aiohttp import DummyCookieJar
from ha_browser_companion import CompanionStart
from ha_browser_companion.client import DEFAULT_TIMEOUT
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import (
    async_create_clientsession,
    async_get_clientsession,
)

from .auth.browser import callback_value, discover, session_failure
from .const import DOMAIN, HOUSE
from .database.store import Store, uid
from .retailers import action, dm
from .retailers.adapters import ADAPTERS, AUTH_ERRORS, adapter
from .retailers.biedronka.auth import KeycloakLogin, auth_code_from_redirect
from .retailers.biedronka.const import COMPANION_WAIT as B_WAIT
from .retailers.kaufland import Kaufland, Login
from .retailers.lidl_plus.auth import OAuthLogin
from .retailers.lidl_plus.const import COMPANION_WAIT as L_WAIT
from .retailers.lidl_plus.countries import COUNTRIES
from .retailers.rossmann.api import RossmannApi
from .retailers.rossmann.auth import RossmannAuth

_LOGGER = logging.getLogger(__name__)
_BROWSER_LOCK = "basketiq_browser"
_DISPLAY_NAMES = {
    "biedronka": "Biedronka",
    "lidl_plus": "Lidl Plus",
    "rossmann": "Rossmann",
    "dm": "dm",
    "action": "Action",
    "zabka": "Żabka",
    "kaufland": "Kaufland",
}
password = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
)
required = vol.Required
optional = vol.Optional
ports = {"postgresql": 5432, "mysql": 3306, "mariadb": 3306}


def settings(data):
    return {
        required("name", default=data["name"]): selector.TextSelector(),
        optional(
            "person", **({"default": data["person"]} if data.get("person") else {})
        ): selector.EntitySelector(selector.EntitySelectorConfig(domain="person")),
        required("minutes", default=data.get("minutes", 60)): vol.All(
            vol.Coerce(int), vol.Range(min=5, max=1440)
        ),
    }


class AccountSteps:
    _companion_task = None
    _companion_client = None
    _companion_endpoint = None
    _companion_session_id = None
    _companion_captured = None
    _companion_failure = "companion_session_failed"
    existing = None
    _kaufland_session = None
    _portal_cookie_names: tuple[str, ...] = ()
    login = None

    async def async_step_user(self, user_input=None):
        if not self.hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, HOUSE):
            return await self.async_step_database()
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {
                        required("retailer"): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=[
                                    {"value": key, "label": name}
                                    for key, name in _DISPLAY_NAMES.items()
                                ]
                            )
                        ),
                    }
                ),
            )
        if user_input["retailer"] == "zabka" and not self.hass.data.get(
            "basketiq_zabka_provider"
        ):
            return self.async_abort(reason="app_check")
        self.data = {"retailer": user_input["retailer"], "country": "PL"}
        return await self.async_step_account()

    def default_account_name(self):
        retailer = self.data["retailer"]
        display = _DISPLAY_NAMES[retailer]
        accounts = [
            entry
            for entry in self._async_current_entries()
            if entry.data.get("retailer") == retailer
        ]
        used = {entry.title.casefold() for entry in accounts}
        number = len(accounts) + 1
        name = display if number == 1 else f"{display} {number}"
        while name.casefold() in used:
            number += 1
            name = f"{display} {number}"
        return name

    async def async_step_account(self, user_input=None):
        name = user_input["name"].strip() if user_input else ""
        if not 1 <= len(name) <= 120:
            return self.async_show_form(
                step_id="account",
                data_schema=vol.Schema(
                    {
                        **settings(user_input or {"name": self.default_account_name()}),
                        **(
                            {optional("manual_code", default=False): bool}
                            if self.data["retailer"] == "biedronka"
                            else {}
                        ),
                    }
                ),
                errors={"name": "invalid_name"} if user_input else None,
            )
        self.data.update({**user_input, "name": name})
        if self.data.pop("manual_code", False) and self.data["retailer"] == "biedronka":
            self.login = KeycloakLogin(async_get_clientsession(self.hass))
            return await self.async_step_manual_code()
        if self.data["retailer"] in ("lidl_plus", "kaufland"):
            return await self.async_step_region()
        return await self.authenticate()

    async def async_step_manual_code(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="manual_code",
                description_placeholders={"url": self.login.prepare()},
                data_schema=vol.Schema({required("code"): password}),
            )
        try:
            code = auth_code_from_redirect(user_input["code"])
        except AUTH_ERRORS:
            return self.async_abort(reason="invalid_auth")
        from urllib.parse import urlencode

        return await self.async_companion_finish(
            {"url": "app://callback?" + urlencode({"code": code})}
        )

    async def async_step_database(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="database",
                data_schema=vol.Schema(
                    {
                        required("engine", default="sqlite"): vol.In(
                            ["sqlite", *ports]
                        ),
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
                    self.data,
                    Path(self.hass.config.path("basketiq", "basketiq.db")),
                    seed=False,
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

    async def async_step_phone(self, user_input=None):
        from .retailers.zabka import Challenge

        if user_input is None:
            self.challenge = Challenge()
            return self.async_show_form(
                step_id="phone",
                data_schema=vol.Schema(
                    {required("phone"): vol.Match(r"^\+[1-9][0-9]{7,14}$")}
                ),
            )
        try:
            await self.challenge.start(user_input["phone"], self.provider.send_code)
        except Exception:
            return self.async_abort(reason="cannot_connect")
        return await self.async_step_sms()

    async def async_step_sms(self, user_input=None):
        from .retailers.zabka import Authorization

        if user_input is None:
            return self.async_show_form(
                step_id="sms", data_schema=vol.Schema({required("code"): password})
            )

        async def save(update):
            self.data.update(update)

        try:
            custom = await self.challenge.verify(
                user_input["code"], self.provider.sign_in
            )
            auth = Authorization(
                async_get_clientsession(self.hass), self.provider, self.data, save
            )
            if not custom:
                return self.async_abort(reason="invalid_auth")
            await auth.firebase(custom)
            identity = await auth.identity()
        except AUTH_ERRORS:
            return self.async_abort(reason="invalid_auth")
        except Exception:
            return self.async_abort(reason="cannot_connect")
        return await self.finish(identity)

    async def authenticate(self):
        if self.data["retailer"] == "zabka":
            self.provider = self.hass.data.get("basketiq_zabka_provider")
            if not self.provider:
                return self.async_abort(reason="app_check")
            return await self.async_step_phone()
        if ADAPTERS[self.data["retailer"]].caps.auth == "password":
            return await self.async_step_credentials()
        if self.data["retailer"] == "dm":
            return await self.async_step_dm_start()
        return await self._start_companion()

    async def _start_companion(self):
        if self.hass.data.get(_BROWSER_LOCK):
            return self.async_abort(reason="busy")
        self.hass.data[_BROWSER_LOCK] = self.flow_id
        return await self.async_step_companion_starting()

    async def _open_browser(self):
        http = async_get_clientsession(self.hass)
        self._companion_endpoint = await discover(self.hass, http)
        self._companion_client = self._companion_endpoint.client(http)
        spec = await self.async_companion_start()

        async def create():
            async with asyncio.timeout(30):
                response = await self._companion_client.create_session(
                    start_url=spec.start_url,
                    wait=spec.wait,
                    client_id=DOMAIN,
                    timeout_seconds=DEFAULT_TIMEOUT,
                    **(
                        {"navigate_after": spec.navigate_after}
                        if spec.navigate_after
                        else {}
                    ),
                )
            session_id = response.get("id")
            if not isinstance(session_id, str) or not session_id:
                raise ValueError("Missing browser session ID")
            self._companion_session_id = session_id

        # A flow abort must still collect the ID when the add-on is creating a session.
        creation = self.hass.async_create_task(create())
        try:
            await asyncio.shield(creation)
        except asyncio.CancelledError:
            await asyncio.gather(creation, return_exceptions=True)
            raise

    async def _wait_browser(self):
        async with asyncio.timeout(DEFAULT_TIMEOUT):
            return await self._companion_client.wait_captured(
                self._companion_session_id
            )

    async def _browser_progress(self, step, action, work, next_step, placeholders=None):
        task = self._companion_task
        if task is None or not task.done():
            if task is None:
                task = self._companion_task = self.hass.async_create_task(work())
            return self.async_show_progress(
                step_id=step,
                progress_action=action,
                progress_task=task,
                description_placeholders=placeholders,
            )
        self._companion_task = None
        try:
            self._companion_captured = task.result()
        except asyncio.CancelledError:
            self._companion_failure = "companion_cancelled"
            next_step = "companion_failed"
        except Exception as exc:
            self._companion_failure = session_failure(exc)
            _LOGGER.debug("Browser Companion step failed (%s)", self._companion_failure)
            next_step = "companion_failed"
        return self.async_show_progress_done(next_step_id=next_step)

    async def async_step_companion_starting(self, user_input=None):
        return await self._browser_progress(
            "companion_starting", "companion_starting", self._open_browser, "companion"
        )

    async def async_step_dm_start(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="dm_start", data_schema=vol.Schema({}), last_step=False
            )
        if self.hass.data.get(_BROWSER_LOCK):
            return self.async_abort(reason="busy")
        self.hass.data[_BROWSER_LOCK] = self.flow_id
        self._companion_task = self.hass.async_create_task(self._open_browser())
        try:
            await self._companion_task
        except asyncio.CancelledError:
            await self._close_login()
            raise
        except Exception as exc:
            self._companion_failure = session_failure(exc)
            return await self.async_step_companion_failed()
        finally:
            self._companion_task = None
        return await self.async_step_dm_capture()

    async def async_step_dm_capture(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                async with asyncio.timeout(10):
                    captured = await self._companion_client.get_session(
                        self._companion_session_id
                    )
            except Exception as exc:
                self._companion_failure = session_failure(exc)
                return await self.async_step_companion_failed()
            status = captured.get("status")
            if status == "captured":
                self._companion_captured = captured
                return await self.async_step_companion_done()
            if status != "pending":
                self._companion_failure = (
                    "companion_timeout"
                    if status == "expired"
                    else "companion_session_failed"
                )
                return await self.async_step_companion_failed()
            errors["base"] = "dm_capture_pending"
        return self.async_show_form(
            step_id="dm_capture",
            data_schema=vol.Schema({}),
            last_step=True,
            errors=errors,
            description_placeholders={
                "companion_href": f"/app/{self._companion_endpoint.slug}",
                "capture_url": dm.CAPTURE,
            },
        )

    async def async_step_companion(self, user_input=None):
        return await self._browser_progress(
            "companion",
            "portal_companion_wait" if self._portal_cookie_names else "companion_wait",
            self._wait_browser,
            "companion_done",
            {
                key: f"/app/{self._companion_endpoint.slug}"
                for key in ("companion_url", "companion_href")
            },
        )

    async def async_step_companion_done(self, user_input=None):
        try:
            return await self.async_companion_finish(self._companion_captured or {})
        finally:
            await self._close_login()

    @callback
    def async_remove(self):
        task = self._companion_task
        if task and not task.done() and not task.cancelling():
            task.cancel()
        if self.hass.data.get(_BROWSER_LOCK) == self.flow_id or self._kaufland_session:
            self.hass.async_create_task(self._close_login(task))

    async def _close_login(self, task=None):
        try:
            if task:
                await asyncio.gather(task, return_exceptions=True)
            session_id, self._companion_session_id = self._companion_session_id, None
            if session_id:
                try:
                    async with asyncio.timeout(8):
                        await self._companion_client.delete_session(session_id)
                except Exception:
                    _LOGGER.debug("Browser Companion session cleanup failed")
            if self._kaufland_session is not None:
                # The flow owns the cookie jar, while HA owns the connector.
                session, self._kaufland_session = self._kaufland_session, None
                session.detach()
        finally:
            self.login = self._companion_captured = self._companion_client = None
            if self.hass.data.get(_BROWSER_LOCK) == self.flow_id:
                self.hass.data.pop(_BROWSER_LOCK)

    async def async_companion_start(self):
        if self._portal_cookie_names:
            from .retailers.web import LIDL, LIDL_HISTORY_URL

            names = list(self._portal_cookie_names)
            return CompanionStart(
                start_url=LIDL,
                wait={
                    "event": "navigation",
                    "url_prefixes": [LIDL_HISTORY_URL],
                    "cookies": names,
                },
                navigate_after={"url": LIDL_HISTORY_URL, "cookies": names},
            )
        session = async_get_clientsession(self.hass)
        if self.data["retailer"] == "dm":
            return CompanionStart(start_url=dm.PURCHASES, wait=dm.WAIT)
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

    async def _account_exchange(self, exchange, *args):
        session = async_create_clientsession(
            self.hass,
            auto_cleanup=False,
            connector_owner=False,
            cookie_jar=DummyCookieJar(),
        )
        try:
            return await exchange(session, *args)
        finally:
            session.detach()

    async def async_companion_finish(self, captured):
        if self._portal_cookie_names:
            return await self._finish_portal_companion(captured)
        if self.data["retailer"] == "dm":
            try:
                credentials = await self._account_exchange(
                    dm.renew_sso,
                    dm.capture_session(captured),
                    self.data.get("user_id") if self.existing else None,
                )
            except dm.Expired as exc:
                return self.async_abort(
                    reason="wrong_account"
                    if str(exc) == "account_mismatch"
                    else "invalid_auth"
                )
            except Exception:
                return self.async_abort(reason="cannot_connect")
            self.data.update(credentials)
            return await self.finish(credentials["user_id"])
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
        except AUTH_ERRORS:
            return self.async_abort(reason="invalid_auth")
        except Exception:
            return self.async_abort(reason="cannot_connect")
        return await self.finish(profile.user_id)

    async def async_step_companion_failed(self, user_input=None):
        await self._close_login()
        return self.async_abort(reason=self._companion_failure)

    async def async_step_credentials(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="credentials",
                data_schema=vol.Schema(
                    {required("username"): str, required("password"): password}
                ),
            )
        try:
            if self.data["retailer"] == "action":
                tokens = await self._account_exchange(
                    action.login,
                    user_input["username"],
                    user_input["password"],
                )
                self.data.pop("expiry", None)
                self.data.pop("refresh_token", None)
                self.data.update(tokens)
                return await self.finish(tokens["user_id"])
            if self.data["retailer"] == "rossmann":
                session = async_get_clientsession(self.hass)
                auth = RossmannAuth(session)
                await auth.async_login(**user_input)
                user = await RossmannApi(session, auth).get_user()
                self.data.update(token=auth.token, expiry=auth.expiry)
                return await self.finish(str(user["id"]))
            self._kaufland_session = async_create_clientsession(
                self.hass, auto_cleanup=False, connector_owner=False
            )
            self.login = Login(self._kaufland_session, self.data["country"])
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

        profile = await Kaufland(self._kaufland_session, self.data, update).profile()
        return await self.finish(profile["sub"])

    async def finish(self, identity):
        if not identity:
            return self.async_abort(reason="invalid_auth")
        self.data["user_id"] = str(identity)
        key = uid(self.data["retailer"], str(identity))
        if isinstance(self, config_entries.ConfigFlow):
            await self.async_set_unique_id(key)
        if self.existing:
            if self.existing.unique_id != key:
                return self.async_abort(reason="wrong_account")
            self.data.pop("login_required", None)
            return self._update_account(self.data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=self.data["name"], data=self.data)

    async def async_step_reauth(self, entry_data):
        self.existing = self._get_reauth_entry()
        self.data = dict(entry_data)
        if ADAPTERS[self.data["retailer"]].caps.auth != "password":
            return await self.async_step_reauth_confirm()
        return await self.authenticate()

    async def async_step_reauth_confirm(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="reauth_confirm", data_schema=vol.Schema({})
            )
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
        retailer = self.existing.data["retailer"]
        web = (
            retailer in ("lidl_plus", "biedronka")
            and self.existing.data.get("country", "PL") == "PL"
        )
        if user_input and user_input.pop("login_again", False):
            self.data = dict(self.existing.data)
            return await self.authenticate()
        if web and user_input and user_input.pop("web_import", False):
            return await self.async_step_web_import()
        name = user_input["name"].strip() if user_input else ""
        if not 1 <= len(name) <= 120:
            defaults = user_input or {**self.existing.data, "name": self.existing.title}
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=vol.Schema(
                    {
                        **settings(defaults),
                        optional("login_again", default=False): bool,
                        **(
                            {optional("web_import", default=False): bool} if web else {}
                        ),
                    }
                ),
                errors={"name": "invalid_name"} if user_input else None,
            )
        data = dict(self.existing.data)
        data.pop("person", None)
        return self.async_update_reload_and_abort(
            self.existing, title=name, data={**data, **user_input, "name": name}
        )

    async def async_step_web_import(self, user_input=None):
        lidl = self.existing.data["retailer"] == "lidl_plus"
        if lidl and user_input is None:
            return await self.async_step_portal_connection()
        return await self.async_step_portal_manual(user_input)

    async def async_step_portal_connection(self, user_input=None):
        return self.async_show_menu(
            step_id="portal_connection",
            menu_options=["portal_companion", "portal_manual"],
        )

    async def async_step_portal_manual(self, user_input=None):
        from datetime import date

        from .retailers.web import Portal

        lidl = self.existing.data["retailer"] == "lidl_plus"
        if user_input is None:
            return self.async_show_form(
                step_id="web_import",
                data_schema=vol.Schema(
                    {
                        required("session"): password,
                        required("confirm_account"): bool,
                        optional("start", default="2020-11-01"): str,
                        **(
                            {optional("remember_session", default=False): bool}
                            if lidl
                            else {}
                        ),
                    }
                ),
            )
        account = self.existing.runtime_data
        sync = account.sync
        if not user_input["confirm_account"]:
            return self.async_abort(reason="wrong_account")
        if sync.lock.locked() or not account.enabled:
            return self.async_abort(reason="busy")
        try:
            start = date.fromisoformat(user_input["start"]).isoformat()
            portal = Portal(
                async_get_clientsession(self.hass),
                user_input["session"],
                sync.name,
                start,
            )
        except ValueError:
            return self.async_abort(reason="invalid_auth")
        return self._schedule_portal_import(
            portal, bool(lidl and user_input.get("remember_session"))
        )

    async def async_step_portal_companion(self, user_input=None):
        errors = {}
        account = getattr(self.existing, "runtime_data", None)
        if not account or not account.enabled:
            return self.async_abort(reason="busy")
        if user_input is not None:
            names = tuple(
                dict.fromkeys(re.split(r"[\s,]+", user_input["cookie_names"].strip()))
            )
            if 1 <= len(names) <= 16 and all(
                re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}", name)
                for name in names
            ):
                self._portal_cookie_names = names
                return await self._start_companion()
            errors["cookie_names"] = "invalid_cookie_names"
        return self.async_show_form(
            step_id="portal_companion",
            data_schema=vol.Schema({required("cookie_names"): str}),
            errors=errors,
        )

    async def _finish_portal_companion(self, captured):
        from .retailers.web import LIDL_HISTORY_URL, Portal

        cookies = captured.get("cookies")
        if captured.get("url") != LIDL_HISTORY_URL or not isinstance(cookies, dict):
            return self.async_abort(reason="invalid_auth")
        parts = []
        for name in self._portal_cookie_names:
            value = cookies.get(name)
            if not isinstance(value, str) or not re.fullmatch(
                r"[\x21\x23-\x2b\x2d-\x3a\x3c-\x5b\x5d-\x7e]{1,4096}", value
            ):
                return self.async_abort(reason="invalid_auth")
            parts.append(f"{name}={value}")
        portal = Portal(
            async_get_clientsession(self.hass), "; ".join(parts), "lidl_plus"
        )
        return self._schedule_portal_import(portal, True)

    def _schedule_portal_import(self, portal, remember):
        from .core.maintenance import maintain
        from .retailers.web import backfill

        entry = self.existing
        account = getattr(entry, "runtime_data", None)
        if not account or account.sync.lock.locked() or not account.enabled:
            return self.async_abort(reason="busy")
        sync = account.sync

        async def save_session():
            from .repairs import portal_issue

            data = dict(entry.data)
            if remember:
                data["portal_session"] = portal.cookie
            else:
                data.pop("portal_session", None)
            self.hass.config_entries.async_update_entry(entry, data=data)
            portal_issue(self.hass, entry, False)

        entry.async_create_background_task(
            self.hass,
            maintain(
                sync,
                "web",
                lambda: backfill(
                    sync,
                    portal,
                    verify_lidl=remember,
                    on_verified=save_session if portal.lidl else None,
                ),
                resume_on_cancel=remember,
            ),
            "BasketIQ portal import",
        )
        return self.async_abort(reason="web_started")

    def _update_account(self, data):
        return self.async_update_reload_and_abort(self.existing, data=data)


class Flow(AccountSteps, config_entries.ConfigFlow, domain=DOMAIN):
    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(AccountSteps, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        entry = self.existing = self.config_entry
        if entry.unique_id == HOUSE:
            if user_input is None:
                return self.async_show_form(
                    step_id="init",
                    data_schema=vol.Schema(
                        {
                            required(
                                "minutes", default=entry.data.get("minutes", 5)
                            ): vol.All(vol.Coerce(int), vol.Range(min=5, max=1440))
                        }
                    ),
                )
            from datetime import timedelta

            self.hass.config_entries.async_update_entry(
                entry, data={**entry.data, **user_input}
            )
            if account := getattr(entry, "runtime_data", None):
                account.update_interval = timedelta(minutes=user_input["minutes"])
            return self.async_abort(reason="reconfigure_successful")
        if user_input is None:
            fields = settings({**entry.data, "name": entry.title})
            caps = ADAPTERS[entry.data["retailer"]].caps
            switches = ["enabled"]
            if caps.activation or caps.shake:
                switches.append("auto")
            if caps.shake:
                switches.append("auto_shakeomarka")
            if (
                entry.data["retailer"] == "lidl_plus"
                and entry.data.get("country") == "PL"
            ):
                switches.extend(["auto_gift", "auto_scratch"])
            if (
                entry.data["retailer"] in ("lidl_plus", "biedronka")
                and entry.data.get("country", "PL") == "PL"
            ):
                fields[optional("web_import", default=False)] = bool
            for key in switches:
                fields[
                    optional(key, default=entry.options.get(key, key == "enabled"))
                ] = bool
            fields[optional("login_again", default=False)] = bool
            return self.async_show_form(step_id="init", data_schema=vol.Schema(fields))
        if user_input.pop("login_again", False):
            if any(entry.async_get_active_flows(self.hass, {"reauth", "reconfigure"})):
                return self.async_abort(reason="busy")
            self.data = dict(entry.data)
            return await self.authenticate()
        if user_input.pop("web_import", False):
            return await self.async_step_web_import()
        name = user_input.pop("name").strip()
        if not 1 <= len(name) <= 120:
            return self.async_abort(reason="invalid_name")
        data = {**entry.data, "name": name, "minutes": user_input.pop("minutes")}
        data.pop("person", None)
        if person := user_input.pop("person", None):
            data["person"] = person
        return self._update_account(data, user_input)

    def _update_account(self, data, options=None):
        entry = self.existing
        self.hass.config_entries.async_update_entry(
            entry,
            title=data.get("name", entry.title),
            data=data,
            options={**entry.options, **(options or {})},
        )
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason="reconfigure_successful")
