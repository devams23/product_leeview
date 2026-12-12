"""Which browser pages may use this server.

Local mode has no sign-in, so the browser itself is the boundary: only LeetCode (where the extension
runs), the extension, and the dashboard served by this server may reach the API. CORS covers fetch;
WebSockets ignore CORS, so their Origin is checked here.
"""
from typing import Optional
from urllib.parse import urlsplit


def split_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def websocket_origin_allowed(origin: Optional[str], host: Optional[str], cors_origins: list[str]) -> bool:
    if not origin:
        return True  # not a browser page: browsers always send Origin on a WebSocket
    if "*" in cors_origins or origin in cors_origins:
        return True
    if origin.startswith("chrome-extension://"):
        return True
    # Same origin: the dashboard served from this server.
    return bool(host) and urlsplit(origin).netloc == host
