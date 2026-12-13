"""Every backend route lives under /api, so one port can also serve the dashboard."""
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import main
import storage
from storage.sqlite_store import SqliteStore


@pytest.fixture
def store(tmp_path, monkeypatch):
    s = SqliteStore(str(tmp_path / "api.db"))
    monkeypatch.setattr(storage, "get_store", lambda: s)
    monkeypatch.setattr(main, "local_mode", lambda: True, raising=False)
    import auth

    monkeypatch.setattr(auth, "local_mode", lambda: True)
    return s


@pytest.fixture
def client(store):
    return TestClient(main.app)


def test_health_under_api(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


@pytest.mark.parametrize("path", ["/health", "/me/keys"])
def test_old_unprefixed_routes_gone(client, path):
    assert client.get(path).status_code == 404


def test_unknown_api_path_returns_json_404(client):
    res = client.get("/api/does-not-exist")
    assert res.status_code == 404
    assert res.headers["content-type"].startswith("application/json")


def test_keys_listed_without_a_token_in_local_mode(client):
    res = client.get("/api/me/keys")
    assert res.status_code == 200
    assert set(res.json()["keys"]) >= {"deepgram", "openai_compatible"}


def test_provider_settings_saved(client, store):
    res = client.put("/api/me/providers/openai_compatible", json={"base_url": "http://localhost:11434/v1/", "model": "llama3"})
    assert res.status_code == 200
    assert res.json()["settings"] == {"base_url": "http://localhost:11434/v1", "model": "llama3"}
    assert client.put("/api/me/providers/openai_compatible", json={"base_url": "nope", "model": "x"}).status_code == 422
    assert client.put("/api/me/providers/deepgram", json={"base_url": "http://x", "model": "x"}).status_code == 404


def test_ws_connects_without_token_in_local_mode(client):
    # No keys saved: getting past auth means the server answers with the keys message, not 1008 auth.
    with client.websocket_connect("/api/ws/interview/some-session") as ws:
        msg = ws.receive_json()
    assert msg["type"] == "ERROR"
    assert msg["code"] == "KEYS_MISSING"


def _seed(store):
    sid = store.create_session("", "local", "two-sum", "Two Sum", "Easy").data[0]["id"]
    store.log_transcript("", sid, "AI", "Hello", "INTRO")
    store.save_code_snapshot("", sid, "print(1)", "python")
    store.update_session("", sid, status="COMPLETED", total_duration_seconds=600)
    return sid


def test_session_full_row_shape(client, store):
    sid = _seed(store)
    res = client.get(f"/api/sessions/{sid}")
    assert res.status_code == 200
    row = res.json()
    assert row["id"] == sid
    assert row["leetcode_title"] == "Two Sum"
    assert [t["text"] for t in row["transcript_logs"]] == ["Hello"]
    assert row["code_snapshots"][0]["code"] == "print(1)"
    assert row["debriefs"] == []
    assert client.get("/api/sessions/unknown-id").status_code == 404


def test_all_sessions_leave_out_transcripts_and_code(client, store):
    sid = _seed(store)
    rows = client.get("/api/sessions/all").json()["sessions"]
    assert [r["id"] for r in rows] == [sid]
    assert "debriefs" in rows[0]
    assert "transcript_logs" not in rows[0]
    assert "code_snapshots" not in rows[0]


def test_history_page(client, store):
    _seed(store)
    res = client.get("/api/sessions", params={"sort": "newest", "limit": 10, "offset": 0, "timezone": "UTC"})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["rows"][0]["leetcode_slug"] == "two-sum"


def test_ws_unknown_session_is_rejected_cleanly(client, monkeypatch):
    from services.keys import ResolvedKeys
    import websocket.handler as handler

    monkeypatch.setattr(handler, "resolve_keys", lambda user_id: ResolvedKeys(openrouter="or", deepgram="dg"))
    with client.websocket_connect("/api/ws/interview/missing") as ws:
        msg = ws.receive_json()
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()
    assert msg["code"] == "SESSION_UNAVAILABLE"
