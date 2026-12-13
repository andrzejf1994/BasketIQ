# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""Constants for the unofficial Biedronka integration."""

from typing import Final

API_BASE: Final = "https://api.prod.biedronka.cloud/api/v7"
AUTH_BASE: Final = "https://konto.biedronka.pl"
REALM: Final = "loyalty"
CLIENT_ID: Final = "cma20"
REDIRECT_URI: Final = "app://cma20.biedronka.pl"
COMPANION_WAIT: Final = {
    "event": "http_redirect",
    "status_codes": [302],
    "location_prefixes": [REDIRECT_URI],
}
API_APP_VERSION: Final = "2.56.0"
KEYCLOAK_USER_AGENT: Final = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
ACCEPT_LANGUAGE: Final = "pl-PL"
