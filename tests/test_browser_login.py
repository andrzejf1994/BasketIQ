"""Supervisor discovery and Browser Companion config-flow regressions."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from aiohasupervisor.exceptions import SupervisorError
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from homeassistant.components import hassio
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.basketiq import config_flow
from custom_components.basketiq.auth import browser
from custom_components.basketiq.database.store import uid


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("supervisor", "state", "reason"),
    [
        (False, None, "requires_supervisor"),
        (True, None, "requires_companion"),
        (True, "stopped", "companion_stopped"),
        (True, "started", "companion_unreachable"),
    ],
)
async def test_supervisor_discovery_failures(monkeypatch, supervisor, state, reason):
    addons = SimpleNamespace(
        list=AsyncMock(
            return_value=[SimpleNamespace(slug="repo_browser_companion", state=state)]
            if state
            else []
        ),
        addon_info=AsyncMock(side_effect=SupervisorError("Test failure")),
    )
    get_client = Mock(return_value=SimpleNamespace(addons=addons))
    health = AsyncMock(return_value=False)
    monkeypatch.setattr(browser, "is_hassio", lambda hass: supervisor)
    monkeypatch.setattr(hassio, "get_supervisor_client", get_client)
    monkeypatch.setattr(browser, "async_health_ok", health)
    monkeypatch.setenv("SUPERVISOR_TOKEN", "unused-fixture")
    http = object()
    with pytest.raises(browser.DiscoveryError, match=reason):
        await browser.discover(object(), http)
    assert get_client.call_count == int(supervisor)
    if state == "started":
        health.assert_awaited_once_with(http, "http://repo-browser-companion:8100")
    else:
        health.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("retailer", ["lidl_plus", "biedronka"])
async def test_companion_reauth_uses_supervisor_hostname_and_closes(
    tmp_path, monkeypatch, retailer
):
    hass = HomeAssistant(str(tmp_path))
    flow = config_flow.Flow()
    flow.hass = hass
    entry = SimpleNamespace(unique_id=uid(retailer, "42"), title="Custom name")
    data = {
        "retailer": retailer,
        "country": "PL",
        "language": "pl-PL",
        "name": entry.title,
    }
    requested = []

    async def health(request):
        requested.append(("health", dict(request.headers)))
        return web.json_response({"ok": True})

    async def create(request):
        requested.append(("create", await request.json()))
        return web.json_response({"id": "test-session"})

    async def capture(request):
        requested.append(("capture", request.match_info["session"]))
        return web.json_response(
            {
                "status": "captured",
                "query": {
                    "code": "test-code",
                    "state": getattr(flow.login, "state", None),
                },
            }
        )

    async def delete(request):
        requested.append(("delete", request.match_info["session"]))
        return web.Response(status=204)

    app = web.Application()
    app.router.add_get("/v1/health", health)
    app.router.add_post("/v1/sessions", create)
    app.router.add_get("/v1/sessions/{session}", capture)
    app.router.add_delete("/v1/sessions/{session}", delete)
    addons = SimpleNamespace(
        list=AsyncMock(
            return_value=[
                SimpleNamespace(slug="repo_browser_companion", state="started")
            ]
        ),
        addon_info=AsyncMock(return_value=SimpleNamespace(hostname="127.0.0.1")),
    )
    async with TestServer(app) as server, ClientSession() as session:
        monkeypatch.setattr(browser, "is_hassio", lambda hass: True)
        monkeypatch.setattr(
            hassio,
            "get_supervisor_client",
            Mock(return_value=SimpleNamespace(addons=addons)),
        )
        monkeypatch.setattr(browser, "API_PORT", server.port)
        monkeypatch.setattr(
            config_flow, "async_get_clientsession", lambda hass: session
        )
        monkeypatch.setattr(flow, "_get_reauth_entry", lambda: entry)
        monkeypatch.setattr(flow, "async_set_unique_id", AsyncMock())
        update = Mock(return_value={"reason": "reauth_successful"})
        monkeypatch.setattr(flow, "async_update_reload_and_abort", update)
        login_class = (
            config_flow.OAuthLogin
            if retailer == "lidl_plus"
            else config_flow.KeycloakLogin
        )
        exchange = AsyncMock(return_value={"token": "synthetic-token"})
        monkeypatch.setattr(login_class, "exchange_code", exchange)
        monkeypatch.setattr(
            config_flow,
            "adapter",
            Mock(
                return_value=SimpleNamespace(
                    profile=AsyncMock(return_value=SimpleNamespace(user_id="42"))
                )
            ),
        )
        assert (await flow.async_step_reauth(data))["step_id"] == "reauth_confirm"
        start = await flow.async_step_reauth_confirm({})
        assert start["type"] == FlowResultType.SHOW_PROGRESS
        await start["progress_task"]
        assert (await flow.async_step_companion_starting())["step_id"] == "companion"
        progress = await flow.async_step_companion()
        assert progress["description_placeholders"]["companion_href"].endswith(
            "/app/repo_browser_companion"
        )
        await progress["progress_task"]
        assert (await flow.async_step_companion())["step_id"] == "companion_done"
        assert (await flow.async_step_companion_done())["reason"] == "reauth_successful"

    addons.addon_info.assert_awaited_once_with("repo_browser_companion")
    assert [action for action, _ in requested] == [
        "health",
        "create",
        "capture",
        "delete",
    ]
    assert "Authorization" not in requested[0][1]
    create_args = requested[1][1]
    assert (
        create_args["client_id"] == "basketiq"
        and "code_challenge=" in create_args["start_url"]
    )
    exchange.assert_awaited_once()
    flow.async_set_unique_id.assert_awaited_once_with(entry.unique_id)
    assert (
        update.call_args.args == (entry,)
        and update.call_args.kwargs["data"]["name"] == entry.title
    )
    assert "basketiq_browser" not in hass.data


@pytest.mark.asyncio
async def test_cancel_during_session_creation_deletes_late_session(
    tmp_path, monkeypatch
):
    hass = HomeAssistant(str(tmp_path))
    flow = config_flow.Flow()
    flow.hass = hass
    flow.data = {"retailer": "biedronka"}
    creating = asyncio.Event()
    release = asyncio.Event()

    async def create(**kwargs):
        creating.set()
        await release.wait()
        return {"id": "late-session"}

    client = SimpleNamespace(create_session=create, delete_session=AsyncMock())
    endpoint = SimpleNamespace(client=lambda session: client)
    monkeypatch.setattr(config_flow, "async_get_clientsession", lambda hass: object())
    monkeypatch.setattr(config_flow, "discover", AsyncMock(return_value=endpoint))
    start = await flow.authenticate()
    await creating.wait()
    start[
        "progress_task"
    ].cancel()  # Home Assistant cancels progress before calling the removal callback.
    flow.async_remove()
    release.set()
    await hass.async_block_till_done()
    client.delete_session.assert_awaited_once_with("late-session")
    assert "basketiq_browser" not in hass.data


def test_browser_errors_are_distinguished():
    assert (
        browser.session_failure(browser.CompanionError("browser_unavailable"))
        == "companion_browser_unavailable"
    )
    assert (
        browser.session_failure(browser.CompanionError("expired"))
        == "companion_timeout"
    )
    assert (
        browser.session_failure(browser.CompanionError("cannot_connect"))
        == "companion_unreachable"
    )
    assert (
        browser.session_failure(browser.CompanionError("unexpected backend detail"))
        == "companion_session_failed"
    )


@pytest.mark.parametrize(
    ("retailer", "title"),
    [
        ("biedronka", "Biedronka"),
        ("lidl_plus", "Lidl Plus"),
        ("rossmann", "Rossmann"),
        ("kaufland", "Kaufland"),
    ],
)
def test_numbered_default_names(monkeypatch, retailer, title):
    flow = config_flow.Flow()
    flow.data = {"retailer": retailer}
    entries = [SimpleNamespace(data={}, title="Household")]
    monkeypatch.setattr(flow, "_async_current_entries", lambda: entries)
    for count in range(1, 4):
        expected = title if count == 1 else f"{title} {count}"
        assert flow.default_account_name() == expected
        entries.append(SimpleNamespace(data={"retailer": retailer}, title=expected))


@pytest.mark.asyncio
@pytest.mark.parametrize("retailer", ["rossmann", "kaufland"])
async def test_direct_login_does_not_discover_companion(
    tmp_path, monkeypatch, retailer
):
    flow = config_flow.Flow()
    flow.hass = HomeAssistant(str(tmp_path))
    flow.data = {"retailer": retailer}
    discovery = AsyncMock(side_effect=AssertionError("Unexpected Supervisor request"))
    monkeypatch.setattr(config_flow, "discover", discovery)
    assert (await flow.authenticate())["step_id"] == "credentials"
    discovery.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("flow_class", [config_flow.Flow, config_flow.Options])
async def test_dm_capture_form_keeps_link_visible_until_capture(
    tmp_path, monkeypatch, flow_class
):
    from custom_components.basketiq.retailers import dm

    hass = HomeAssistant(str(tmp_path))
    flow = flow_class()
    flow.hass = hass
    flow.data = {"retailer": "dm", "user_id": "42"}
    flow.existing = SimpleNamespace(user_id="42")
    captured = {
        "status": "captured",
        "url": dm.CAPTURE,
        "cookies": dict.fromkeys(dm.COOKIE_NAMES, "fixture"),
    }
    client = SimpleNamespace(
        create_session=AsyncMock(return_value={"id": "test-session"}),
        get_session=AsyncMock(side_effect=[{"status": "pending"}, captured]),
        delete_session=AsyncMock(),
    )
    endpoint = SimpleNamespace(slug="repo_browser_companion", client=lambda _: client)
    monkeypatch.setattr(config_flow, "discover", AsyncMock(return_value=endpoint))
    monkeypatch.setattr(config_flow, "async_get_clientsession", lambda _: object())
    exchange = AsyncMock(return_value={"user_id": "42"})
    monkeypatch.setattr(flow, "_account_exchange", exchange)
    finish = AsyncMock(return_value={"reason": "reauth_successful"})
    monkeypatch.setattr(flow, "finish", finish)

    start = await flow.authenticate()
    assert start["type"] == FlowResultType.FORM
    assert start["step_id"] == "dm_start"
    client.create_session.assert_not_awaited()

    form = await flow.async_step_dm_start({})
    assert form["step_id"] == "dm_capture"
    assert client.create_session.await_args.kwargs["start_url"] == dm.PURCHASES
    assert client.create_session.await_args.kwargs["wait"] == {
        "event": "navigation",
        "url_prefixes": [dm.CAPTURE],
        "cookies": list(dm.COOKIE_NAMES),
    }
    assert "navigate_after" not in client.create_session.await_args.kwargs
    assert form["type"] == FlowResultType.FORM
    assert form["description_placeholders"] == {
        "companion_href": "/app/repo_browser_companion",
        "capture_url": dm.CAPTURE,
    }
    client.get_session.assert_not_awaited()

    pending = await flow.async_step_dm_capture({})
    assert pending["errors"] == {"base": "dm_capture_pending"}
    assert pending["description_placeholders"] == form["description_placeholders"]
    client.delete_session.assert_not_awaited()
    exchange.assert_not_awaited()

    assert (await flow.async_step_dm_capture({}))["reason"] == "reauth_successful"
    exchange.assert_awaited_once_with(dm.renew_sso, dm.capture_session(captured), "42")
    client.delete_session.assert_awaited_once_with("test-session")
    assert "basketiq_browser" not in hass.data
