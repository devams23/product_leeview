"""Local mode has no sign-in, so other web pages in the user's browser must not be able to drive the API."""
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import main
import storage
from storage.sqlite_store import SqliteStore

EVIL = "https://evil.example"


@pytest.fixture
def client(tmp_path, monkeypatch):
    s = SqliteStore(str(tmp_path / "guard.db"))
    monkeypatch.setattr(storage, "get_store", lambda: s)
    import auth

    monkeypatch.setattr(auth, "local_mode", lambda: True)
    monkeypatch.setattr(main, "local_mode", lambda: True, raising=False)
    return TestClient(main.app, base_url="http://localhost:8000")


def test_foreign_page_cannot_read_responses(client):
    res = client.get("/api/sessions/all", headers={"Origin": EVIL})
    assert "access-control-allow-origin" not in res.headers


def test_foreign_preflight_is_refused(client):
    res = client.options(
        "/api/me/providers/openai_compatible",
        headers={"Origin": EVIL, "Access-Control-Request-Method": "PUT", "Access-Control-Request-Headers": "content-type"},
    )
    assert res.status_code == 400
    assert "access-control-allow-origin" not in res.headers


def test_leetcode_may_call_the_api(client):
    res = client.get("/api/health", headers={"Origin": "https://leetcode.com"})
    assert res.headers["access-control-allow-origin"] == "https://leetcode.com"


def test_foreign_websocket_is_closed(client):
    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect("/api/ws/interview/x", headers={"Host": "localhost:8000", "Origin": EVIL}) as ws:
            ws.receive_json()
    assert exc.value.code == 1008


@pytest.mark.parametrize(
    "origin",
    ["https://leetcode.com", "chrome-extension://abcdefghijklmnop", "http://localhost:8000", None],
)
def test_trusted_websocket_origins_get_through(client, origin):
    # TestClient's WebSocket ignores base_url for Host, so send the one a browser would.
    headers = {"Host": "localhost:8000", **({"Origin": origin} if origin else {})}
    with client.websocket_connect("/api/ws/interview/x", headers=headers) as ws:
        msg = ws.receive_json()
    assert msg["code"] == "KEYS_MISSING"


def test_foreign_host_header_is_refused(client):
    # DNS rebinding: evil.example resolves to 127.0.0.1, so the browser sends Host: evil.example.
    res = client.get("/api/sessions/all", headers={"Host": "evil.example:8000"})
    assert res.status_code == 400


@pytest.mark.parametrize("host", ["localhost:8000", "127.0.0.1:8000", "localhost:5173"])
def test_local_host_headers_pass(client, host):
    assert client.get("/api/health", headers={"Host": host}).status_code == 200
