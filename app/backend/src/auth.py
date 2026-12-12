"""Who is calling.

Local mode (STORAGE=sqlite, the default) has no accounts: every request is the one local user and no
token is needed. Supabase mode verifies the Supabase JWT from the Authorization header (or ?token=).
"""
import functools
from typing import Optional

import jwt
from dotenv import load_dotenv
from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel, ValidationError

from config import LOCAL_USER_ID, Settings, get_settings

# Must run before settings are read: uvicorn does not load .env by itself.
load_dotenv()


class TokenPayload(BaseModel):
    sub: str  # user id
    aud: str
    exp: int
    iat: int
    role: Optional[str] = None


LOCAL_USER = TokenPayload(sub=LOCAL_USER_ID, aud="local", exp=0, iat=0)


def local_mode() -> bool:
    return get_settings().storage == "sqlite"


def verify_jwt(token: str) -> TokenPayload:
    """Validate a Supabase JWT and return its payload.

    Raises HTTPException(401) if verification fails.
    """
    secret = get_settings().supabase_jwt_secret
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], audience="authenticated")
        return TokenPayload(**payload)
    except (jwt.InvalidTokenError, ValidationError) as exc:
        raise HTTPException(status_code=401, detail="Invalid authentication token") from exc


def user_for_token(token: Optional[str]) -> TokenPayload:
    """The caller for a WebSocket's ?token=: the local user in local mode, else a verified JWT."""
    if local_mode():
        return LOCAL_USER
    if not token:
        raise HTTPException(status_code=401, detail="Authentication token missing")
    return verify_jwt(token)


async def get_raw_jwt(authorization: Optional[str] = Header(None)) -> str:
    if local_mode():
        return ""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header missing or malformed")
    token = authorization.split(" ", 1)[1]
    verify_jwt(token)
    return token


async def get_current_user(token: str = Depends(get_raw_jwt)) -> TokenPayload:
    return user_for_token(token)


@functools.lru_cache(maxsize=128)
def supabase_for_user(user_jwt: str):
    """A Supabase client bound to one user's token (Supabase mode only), so RLS applies."""
    from supabase import create_client
    from supabase.lib.client_options import SyncClientOptions

    settings: Settings = get_settings()
    # supabase-py 2.x has no auth.set_auth; the user's JWT goes in as the Authorization
    # header so PostgREST evaluates RLS as that user.
    options = SyncClientOptions(headers={"Authorization": f"Bearer {user_jwt}"})
    return create_client(settings.supabase_url, settings.supabase_anon_key, options=options)
