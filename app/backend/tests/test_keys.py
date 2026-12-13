"""Bring-your-own-keys: encryption, masking, validation, resolution and the HTTP endpoints. No network."""

import asyncio

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

import main
from auth import TokenPayload, get_current_user, get_raw_jwt
from config import get_settings
from services import deepgram, keys
from storage.sqlite_store import SqliteStore

OR_KEY = "sk-or-" + "a" * 40
DG_KEY = "d" * 40


@pytest.fixture
def store(monkeypatch, tmp_path):
    db = SqliteStore(str(tmp_path / "keys.db"))
    monkeypatch.setattr(keys, "_store", lambda: db)
    monkeypatch.setattr(get_settings(), "key_encryption_key", Fernet.generate_key().decode())
    monkeypatch.setattr(get_settings(), "allow_server_keys", False)
    monkeypatch.setattr(get_settings(), "llm_provider", "openai_compatible")
    return db


def test_keys_are_encrypted_at_rest(store):
    keys.save_key("u1", "openrouter", f"  {OR_KEY}  ")

    row = store.get_key_rows("u1")[0]
    assert OR_KEY not in row["ciphertext"]
    assert row["hint"] == "…aaaa"
    assert keys.load_user_keys("u1") == {"openrouter": OR_KEY}
    assert keys.load_user_keys("someone-else") == {}


def test_saving_again_replaces_the_key(store):
    keys.save_key("u1", "deepgram", DG_KEY)
    keys.save_key("u1", "deepgram", "e" * 40)
    assert keys.load_user_keys("u1") == {"deepgram": "e" * 40}


def test_rotated_secret_skips_undecryptable_rows(store, monkeypatch):
    keys.save_key("u1", "deepgram", DG_KEY)
    monkeypatch.setattr(get_settings(), "key_encryption_key", Fernet.generate_key().decode())
    assert keys.load_user_keys("u1") == {}


@pytest.mark.parametrize("bad", ["", "short", "has a space in the middle of it", "x" * 600])
def test_validation_rejects_paste_mistakes(bad):
    with pytest.raises(ValueError):
        keys.validate_key("deepgram", bad)


def test_resolve_uses_server_keys_only_when_allowed(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "deepgram_api_key", "server-dg")
    monkeypatch.setattr(settings, "openrouter_api_key", "server-or")

    monkeypatch.setattr(settings, "allow_server_keys", False)
    mine = keys.resolve_keys("u", user_keys={"openrouter": "my-or"})
    assert (mine.openrouter, mine.deepgram) == ("my-or", "")
    assert mine.missing() == ["deepgram"]

    monkeypatch.setattr(settings, "allow_server_keys", True)
    topped = keys.resolve_keys("u", user_keys={})
    assert (topped.openrouter, topped.deepgram) == ("server-or", "server-dg")
    assert topped.missing() == []


def test_missing_encryption_secret_is_a_server_error(monkeypatch):
    monkeypatch.setattr(get_settings(), "storage", "supabase")
    monkeypatch.setattr(get_settings(), "key_encryption_key", "")
    monkeypatch.setattr(get_settings(), "allow_server_keys", False)
    with pytest.raises(keys.KeyStoreUnavailable):
        keys.resolve_keys("u")


def test_local_secret_generated_once_and_reused(monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "storage", "sqlite")
    monkeypatch.setattr(get_settings(), "key_encryption_key", "")
    monkeypatch.setattr(get_settings(), "data_dir", str(tmp_path))
    token = keys.encrypt("hello")
    assert (tmp_path / "secret.key").exists()
    assert keys.decrypt(token) == "hello"
    first = (tmp_path / "secret.key").read_text()
    keys.encrypt("again")
    assert (tmp_path / "secret.key").read_text() == first


def test_env_secret_overrides_generated_file(monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "storage", "sqlite")
    monkeypatch.setattr(get_settings(), "data_dir", str(tmp_path))
    monkeypatch.setattr(get_settings(), "key_encryption_key", Fernet.generate_key().decode())
    keys.encrypt("hello")
    assert not (tmp_path / "secret.key").exists()


def test_openai_compatible_settings_roundtrip(store):
    keys.save_key("u1", "openai_compatible", "sk-" + "o" * 40)
    keys.save_provider_settings("u1", "openai_compatible", " https://api.openai.com/v1/ ", " gpt-4o-mini ")
    assert keys.get_provider_settings("u1", "openai_compatible") == {
        "base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini",
    }
    resolved = keys.resolve_keys("u1")
    assert resolved.openai_compatible == "sk-" + "o" * 40
    assert resolved.openai_base_url == "https://api.openai.com/v1"
    assert resolved.openai_model == "gpt-4o-mini"
    assert resolved.missing() == ["deepgram"]


def test_provider_settings_reject_bad_url(store):
    with pytest.raises(ValueError):
        keys.save_provider_settings("u1", "openai_compatible", "not a url", "gpt-4o-mini")
    with pytest.raises(ValueError):
        keys.save_provider_settings("u1", "openai_compatible", "https://api.openai.com/v1", "")
    with pytest.raises(ValueError):
        keys.save_provider_settings("u1", "deepgram", "https://x.y", "m")


def test_openai_compatible_without_settings_is_not_an_llm(store):
    keys.save_key("u1", "openai_compatible", "sk-" + "o" * 40)
    keys.save_key("u1", "deepgram", DG_KEY)
    assert keys.resolve_keys("u1").missing() == ["llm"]


def test_resolved_keys_never_print_their_values():
    assert "secret-value" not in repr(keys.ResolvedKeys(openrouter="secret-value"))


# --- HTTP endpoints ---

@pytest.fixture
def client(store):
    main.app.dependency_overrides[get_raw_jwt] = lambda: "token"
    main.app.dependency_overrides[get_current_user] = lambda: TokenPayload(sub="u1", aud="authenticated", exp=2, iat=1)
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_key_endpoints_never_return_a_key(client):
    listed = client.get("/api/me/keys").json()
    assert listed["server_keys_allowed"] is False
    assert all(not v["saved"] for v in listed["keys"].values())

    saved = client.put("/api/me/keys/openrouter", json={"key": OR_KEY})
    assert saved.status_code == 200
    assert saved.json()["keys"]["openrouter"] == {"saved": True, "hint": "…aaaa", "updated_at": saved.json()["keys"]["openrouter"]["updated_at"]}
    assert OR_KEY not in saved.text
    assert OR_KEY not in client.get("/api/me/keys").text

    removed = client.delete("/api/me/keys/openrouter").json()
    assert removed["keys"]["openrouter"]["saved"] is False


def test_key_endpoints_reject_bad_input(client):
    assert client.put("/api/me/keys/openai", json={"key": OR_KEY}).status_code == 404
    assert client.put("/api/me/keys/nvidia_nim", json={"key": OR_KEY}).status_code == 404  # provider removed
    assert client.put("/api/me/keys/deepgram", json={"key": "nope"}).status_code == 422
    assert client.put("/api/me/keys/deepgram", json={"key": "x" * 2000}).status_code == 422


def test_session_needs_keys_before_the_mic_opens(client):
    res = client.post("/api/sessions", json={"leetcode_slug": "two-sum", "leetcode_title": "Two Sum"})
    assert res.status_code == 412
    assert res.json()["detail"]["code"] == "KEYS_MISSING"
    assert res.json()["detail"]["missing"] == ["llm", "deepgram"]


def test_stt_token_needs_a_deepgram_key(client):
    res = client.post("/api/stt/token")
    assert res.status_code == 412
    assert res.json()["detail"]["missing"] == ["deepgram"]


def test_stt_token_is_minted_from_the_users_key(client, monkeypatch):
    client.put("/api/me/keys/deepgram", json={"key": DG_KEY})
    seen = {}

    async def fake_mint(api_key, ttl_seconds=60, transport=None):
        seen["key"] = api_key
        return {"access_token": "temp-token", "expires_in": ttl_seconds}

    monkeypatch.setattr(main, "mint_stt_token", fake_mint)
    res = client.post("/api/stt/token")

    assert res.status_code == 200
    assert res.json()["access_token"] == "temp-token"
    assert seen["key"] == DG_KEY
    assert DG_KEY not in res.text


def test_stt_token_reports_a_rejected_key(client, monkeypatch):
    client.put("/api/me/keys/deepgram", json={"key": DG_KEY})

    async def rejected(*_, **__):
        raise deepgram.DeepgramKeyRejected("401")

    monkeypatch.setattr(main, "mint_stt_token", rejected)
    res = client.post("/api/stt/token")
    assert res.status_code == 412
    assert res.json()["detail"]["code"] == "KEY_REJECTED"
    assert "Member" not in res.json()["detail"]["message"]


def test_stt_token_says_a_403_key_lacks_the_member_role(client, monkeypatch):
    # Deepgram answers 403 when the key is valid but its role cannot mint tokens.
    client.put("/api/me/keys/deepgram", json={"key": DG_KEY})
    monkeypatch.setattr(main, "mint_stt_token", lambda *a, **k: deepgram.mint_stt_token(
        DG_KEY, transport=httpx.MockTransport(lambda r: httpx.Response(403, json={"err": "forbidden"}))))
    res = client.post("/api/stt/token")
    assert res.status_code == 412
    assert res.json()["detail"]["code"] == "KEY_REJECTED"
    assert "Member" in res.json()["detail"]["message"]


# --- Deepgram token grant, on a scripted transport ---

def test_mint_stt_token_calls_the_grant_endpoint():
    seen = {}

    def grant(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = request.content
        return httpx.Response(200, json={"access_token": "jwt-like", "expires_in": 30})

    token = asyncio.run(deepgram.mint_stt_token(DG_KEY, 30, transport=httpx.MockTransport(grant)))

    assert token == {"access_token": "jwt-like", "expires_in": 30}
    assert seen["url"] == deepgram.GRANT_URL
    assert seen["auth"] == f"Token {DG_KEY}"
    assert b'"ttl_seconds":30' in seen["body"].replace(b" ", b"")


def test_mint_stt_token_rejected_key():
    transport = httpx.MockTransport(lambda r: httpx.Response(401, json={"err": "bad"}))
    with pytest.raises(deepgram.DeepgramKeyRejected):
        asyncio.run(deepgram.mint_stt_token(DG_KEY, transport=transport))


def test_missing_keys_message_says_what_to_add():
    from services.keys import missing_keys_message

    assert "Deepgram" in missing_keys_message(["deepgram"])
    assert "OpenAI-compatible or OpenRouter" in missing_keys_message(["llm"])
    both = missing_keys_message(["llm", "deepgram"])
    assert "Deepgram" in both and "OpenRouter" in both


def test_rejected_key_message_only_for_auth_failures():
    import httpx

    from services.keys import rejected_key_message

    def error(status, url):
        request = httpx.Request("POST", url)
        return httpx.HTTPStatusError("x", request=request, response=httpx.Response(status, request=request))

    assert rejected_key_message(error(401, "https://openrouter.ai/api/v1/chat/completions")).startswith("OpenRouter")
    assert rejected_key_message(error(403, "https://api.openai.com/v1/chat/completions")).startswith("Your AI provider")
    assert rejected_key_message(error(503, "https://openrouter.ai/api/v1/chat/completions")) is None
    assert rejected_key_message(RuntimeError("boom")) is None
