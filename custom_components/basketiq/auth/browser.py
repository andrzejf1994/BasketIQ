"""Browser Companion login shared by two retailers."""

from urllib.parse import parse_qs, urlsplit

from ha_browser_companion import captured_query


def callback_value(captured: dict, key: str) -> str | None:
    value = captured_query(captured, key)
    if value:
        return value
    url = urlsplit(str(captured.get("url") or ""))
    return (parse_qs(url.query or url.fragment).get(key) or [None])[0]
