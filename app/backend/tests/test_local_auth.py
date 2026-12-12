"""Local mode: no Supabase settings, no sign-in. Every request is the single local user."""
import asyncio

import pytest
from pydantic import ValidationError

import auth
from config import LOCAL_USER_ID, Settings

SUPABASE_ENV = ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_ANON_KEY", "SUPABASE_JWT_SECRET")


def test_settings_load_without_supabase_env(monkeypatch):
    for name in SUPABASE_ENV + ("DATA_DIR",):
        monkeypatch.delenv(name, raising=False)
    s = Settings(_env_file=None)
    assert s.storage == "sqlite"
    assert s.data_dir == "/data"


def test_supabase_mode_requires_supabase_env(monkeypatch):
    for name in SUPABASE_ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, storage="supabase")


def test_current_user_is_local_without_token(monkeypatch):
    monkeypatch.setattr(auth, "local_mode", lambda: True)
    token = asyncio.run(auth.get_raw_jwt(None))
    user = asyncio.run(auth.get_current_user(token))
    assert token == ""
    assert user.sub == LOCAL_USER_ID == "local"


def test_supabase_mode_still_rejects_missing_token(monkeypatch):
    monkeypatch.setattr(auth, "local_mode", lambda: False)
    with pytest.raises(auth.HTTPException) as exc:
        asyncio.run(auth.get_raw_jwt(None))
    assert exc.value.status_code == 401


def test_ws_user_is_local_in_local_mode(monkeypatch):
    monkeypatch.setattr(auth, "local_mode", lambda: True)
    assert auth.user_for_token(None).sub == "local"
    assert auth.user_for_token("anything").sub == "local"
