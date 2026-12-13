# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""Constants for the unofficial Lidl Plus integration."""

from typing import Final

AUTH_BASE: Final = "https://accounts.lidl.com"
AUTH_URL: Final = f"{AUTH_BASE}/connect/authorize"
TOKEN_URL: Final = f"{AUTH_BASE}/connect/token"
CLIENT_ID: Final = "LidlPlusNativeClient"
CLIENT_SECRET: Final = "secret"
REDIRECT_URI: Final = "com.lidlplus.app://callback"
AUTH_SCOPES: Final = "openid profile offline_access lpprofile lpapis"
COMPANION_WAIT: Final = {
    "event": "http_redirect",
    "status_codes": [302],
    "location_prefixes": [REDIRECT_URI],
}
APP_VERSION: Final = "17.9.3"
APP_PACKAGE: Final = "com.lidl.eci.lidlplus"
OPERATING_SYSTEM: Final = "Android"
OS_VERSION: Final = "14"
API_USER_AGENT: Final = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
PROFILE_BASE: Final = "https://profile.lidlplus.com/api"
TICKETS_BASE: Final = "https://tickets.lidlplus.com/api"
COUPONS_BASE: Final = "https://coupons.lidlplus.com/app/api"
SEGMENTS_BASE: Final = "https://segments.lidlplus.com/api"
ACTION_LOCATION: Final = "COUPON_LIST"
