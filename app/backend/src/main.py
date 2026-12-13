import asyncio
import re
import sys
import logging
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field

from config import get_settings
from request_guard import split_list, websocket_origin_allowed
from auth import TokenPayload, get_current_user, get_raw_jwt, local_mode, user_for_token
from websocket.handler import handle_interview_websocket
from services.deepgram import DeepgramKeyRejected, mint_stt_token
from services.keys import (
    PROVIDERS as KEY_PROVIDERS,
    KEY_STORE_MESSAGE,
    KeyStoreUnavailable,
    missing_keys_message,
    ResolvedKeys,
    delete_key,
    get_provider_settings,
    key_status,
    resolve_keys,
    save_key,
    save_provider_settings,
)
import storage
from storage import create_session
from static_files import mount_frontend

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class RedactTokens(logging.Filter):
    """uvicorn logs websocket URLs in full, and in Supabase mode ours carry the user's JWT as ?token=."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if "token=" in message:
            record.msg = re.sub(r"token=[^\s&\"']+", "token=[redacted]", message)
            record.args = None
        return True


for _name in ("uvicorn.error", "uvicorn.access"):
    logging.getLogger(_name).addFilter(RedactTokens())

settings = get_settings()

# In Supabase mode, check SUPABASE_SERVICE_ROLE_KEY looks like a service_role key
# (starts with "eyJ" and is long enough), not the anon key.
_service_key = settings.supabase_service_role_key
if settings.storage == "supabase" and (not _service_key.startswith("eyJ") or len(_service_key) < 100):
    print(
        "\n*** WARNING: SUPABASE_SERVICE_ROLE_KEY looks incorrect.\n"
        "    Make sure you copied the **service_role** key (NOT the anon key)\n"
        "    from Project Settings → API in the Supabase dashboard.\n"
        "    The service_role key starts with 'eyJ' and is ~400 chars long.\n",
        file=sys.stderr,
    )

app = FastAPI(title="LeeView", version="0.1.0")
# Every backend route is under /api, so the same port can serve the dashboard at every other path.
api = APIRouter(prefix="/api")

if settings.llm_provider.lower() == "mock":
    logger.warning("LLM_PROVIDER=mock: interviewer replies and debriefs are canned sample data, not real evaluations")
else:
    logger.info("LLM provider: %s", settings.llm_provider)

_cors_origins = split_list(settings.cors_origins)
_allowed_hosts = split_list(settings.allowed_hosts) or ["localhost", "127.0.0.1"]
if "*" not in _allowed_hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=_allowed_hosts)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,  # auth is a Bearer header, never a cookie
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateSessionRequest(BaseModel):
    # Deprecated and ignored: the owner is always the verified token's subject.
    user_id: Optional[str] = None
    # Bounded so one request cannot bloat every prompt of the session (and its token bill).
    leetcode_slug: str = Field(max_length=200)
    leetcode_title: str = Field(max_length=300)
    problem_difficulty: Optional[str] = Field(default=None, max_length=20)
    problem_description: str = Field(default="", max_length=20_000)
    problem_topics: list[Annotated[str, Field(max_length=80)]] = Field(default=[], max_length=30)
    problem_language: str = Field(default="python", max_length=40)


class CreateSessionResponse(BaseModel):
    session_id: str


class SaveKeyRequest(BaseModel):
    key: str = Field(max_length=1024)


class ProviderSettingsRequest(BaseModel):
    base_url: str = Field(max_length=500)
    model: str = Field(max_length=200)


def _keys_for(user_id: str) -> ResolvedKeys:
    """The user's keys, or the HTTP error the dashboard and extension know how to explain."""
    try:
        return resolve_keys(user_id)
    except KeyStoreUnavailable:
        logger.error("No key encryption secret is available; user keys cannot be read")
        raise HTTPException(status_code=503, detail={"code": "KEY_STORE_UNAVAILABLE", "message": KEY_STORE_MESSAGE})


def _require_keys(keys: ResolvedKeys, needs_llm: bool = True) -> None:
    missing = keys.missing()
    if not needs_llm or settings.llm_provider.lower() == "mock":
        missing = [m for m in missing if m != "llm"]
    if missing:
        raise HTTPException(
            status_code=412,
            detail={"code": "KEYS_MISSING", "missing": missing, "message": missing_keys_message(missing)},
        )


@api.get("/health")
async def health_check():
    return {"status": "ok", "storage": settings.storage}


@api.get("/me/keys")
async def list_my_keys(user: TokenPayload = Depends(get_current_user)):
    """Which keys the user has saved, masked. Stored keys are never returned."""
    try:
        status = await asyncio.to_thread(key_status, user.sub)
    except Exception as exc:
        logger.error(f"Could not read key status: {exc}")
        raise HTTPException(status_code=502, detail="Could not load your keys")
    return {"keys": status, "server_keys_allowed": settings.allow_server_keys}


@api.put("/me/keys/{provider}")
async def save_my_key(provider: str, req: SaveKeyRequest, user: TokenPayload = Depends(get_current_user)):
    if provider not in KEY_PROVIDERS:
        raise HTTPException(status_code=404, detail="Unknown provider")
    try:
        await asyncio.to_thread(save_key, user.sub, provider, req.key)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except KeyStoreUnavailable:
        raise HTTPException(status_code=503, detail=KEY_STORE_MESSAGE)
    except Exception as exc:
        logger.error(f"Could not save a {provider} key: {type(exc).__name__}")
        raise HTTPException(status_code=502, detail="Could not save your key")
    return {"keys": await asyncio.to_thread(key_status, user.sub)}


@api.delete("/me/keys/{provider}")
async def delete_my_key(provider: str, user: TokenPayload = Depends(get_current_user)):
    if provider not in KEY_PROVIDERS:
        raise HTTPException(status_code=404, detail="Unknown provider")
    try:
        await asyncio.to_thread(delete_key, user.sub, provider)
    except Exception as exc:
        logger.error(f"Could not delete a {provider} key: {type(exc).__name__}")
        raise HTTPException(status_code=502, detail="Could not remove your key")
    return {"keys": await asyncio.to_thread(key_status, user.sub)}


@api.get("/me/providers/{provider}")
async def get_my_provider_settings(provider: str, user: TokenPayload = Depends(get_current_user)):
    if provider != "openai_compatible":
        raise HTTPException(status_code=404, detail="Unknown provider")
    return {"settings": await asyncio.to_thread(get_provider_settings, user.sub, provider)}


@api.put("/me/providers/{provider}")
async def save_my_provider_settings(
    provider: str, req: ProviderSettingsRequest, user: TokenPayload = Depends(get_current_user)
):
    """Base URL and model of an OpenAI-compatible provider (OpenAI, Groq, Ollama, LM Studio, ...)."""
    if provider != "openai_compatible":
        raise HTTPException(status_code=404, detail="Unknown provider")
    try:
        await asyncio.to_thread(save_provider_settings, user.sub, provider, req.base_url, req.model)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error(f"Could not save {provider} settings: {type(exc).__name__}")
        raise HTTPException(status_code=502, detail="Could not save the provider settings")
    return {"settings": await asyncio.to_thread(get_provider_settings, user.sub, provider)}


@api.post("/stt/token")
async def stt_token(user: TokenPayload = Depends(get_current_user)):
    """A short-lived Deepgram token for the extension's speech-to-text socket, minted from the user's key."""
    keys = await asyncio.to_thread(_keys_for, user.sub)
    _require_keys(keys, needs_llm=False)
    try:
        return await mint_stt_token(keys.deepgram, settings.stt_token_ttl_s)
    except DeepgramKeyRejected as exc:
        message = (
            "Your Deepgram key can't create voice tokens. In the Deepgram console, make a new key "
            "with the Member role (or higher) and save it in LeeView Settings."
            if exc.status == 403
            else "Deepgram rejected your API key. Check or replace it in LeeView Settings."
        )
        raise HTTPException(
            status_code=412,
            detail={"code": "KEY_REJECTED", "missing": ["deepgram"], "message": message},
        )
    except Exception as exc:
        logger.error(f"Could not mint a Deepgram token: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="Speech recognition is unavailable right now")


@api.post("/sessions", response_model=CreateSessionResponse)
async def create_interview_session(
    req: CreateSessionRequest,
    token: str = Depends(get_raw_jwt),
    user: TokenPayload = Depends(get_current_user),
):
    # Checked up front, so a user without keys learns it before the mic opens, not mid-interview.
    _require_keys(await asyncio.to_thread(_keys_for, user.sub))
    try:
        result = await asyncio.to_thread(
            create_session,
            user_jwt=token,
            user_id=user.sub,
            leetcode_slug=req.leetcode_slug,
            leetcode_title=req.leetcode_title,
            problem_difficulty=req.problem_difficulty,
            problem_description=req.problem_description,
            problem_topics=req.problem_topics,
            problem_language=req.problem_language,
        )
    except Exception as exc:
        logger.error(f"Failed to insert interview session: {exc}")
        # Supabase mode: a signed JWT outlives its account, so a deleted user's token still verifies until it expires.
        if getattr(exc, "code", None) == "23503" and "interview_sessions_user_id_fkey" in (getattr(exc, "message", "") or ""):
            raise HTTPException(status_code=401, detail="This account no longer exists. Sign in again.")
        raise HTTPException(status_code=502, detail="Could not create interview session")

    if not result.data:
        logger.error("Session insert returned no rows")
        raise HTTPException(status_code=502, detail="Could not create interview session")

    return CreateSessionResponse(session_id=result.data[0]["id"])


def _dashboard_read(fn, *args, **kwargs):
    """Dashboard reads come from the local store; Supabase mode reads Supabase directly instead."""
    try:
        return fn(*args, **kwargs)
    except NotImplementedError:
        raise HTTPException(status_code=501, detail="The dashboard reads Supabase directly in Supabase mode")


@api.get("/sessions")
async def history_page(
    search: str = Query("", max_length=200),
    difficulty: Optional[str] = Query(None, max_length=20),
    status: Optional[str] = Query(None, max_length=20),
    sort: str = Query("newest", max_length=20),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    timezone: str = Query("UTC", max_length=64),
    user: TokenPayload = Depends(get_current_user),
):
    """One page of the History table, with its filter counts and month averages."""
    store = storage.get_store()
    return await asyncio.to_thread(
        _dashboard_read, store.history_page, user.sub,
        search=search, difficulty=difficulty, status=status, sort=sort,
        limit=limit, offset=offset, timezone_name=timezone,
    )


@api.get("/sessions/all")
async def all_sessions(user: TokenPayload = Depends(get_current_user)):
    """Every session with its debrief: the Overview and Analytics data. Transcripts and code stay out."""
    store = storage.get_store()
    rows = await asyncio.to_thread(_dashboard_read, store.list_sessions_full, user.sub)
    heavy = ("transcript_logs", "code_snapshots", "problem_description")
    return {"sessions": [{k: v for k, v in row.items() if k not in heavy} for row in rows]}


@api.get("/sessions/{session_id}")
async def session_detail(session_id: str, user: TokenPayload = Depends(get_current_user)):
    store = storage.get_store()
    row = await asyncio.to_thread(_dashboard_read, store.get_session_full, user.sub, session_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return row


@api.websocket("/ws/interview/{session_id}")
async def interview_ws(websocket: WebSocket, session_id: str, token: Optional[str] = Query(None)):
    # WebSockets skip CORS: refuse pages other than LeetCode, the extension and this dashboard.
    if not websocket_origin_allowed(websocket.headers.get("origin"), websocket.headers.get("host"), _cors_origins):
        await websocket.close(code=1008, reason="Origin not allowed")
        return
    # Local mode has one user and no token; Supabase mode verifies the JWT in ?token=.
    try:
        user = user_for_token(token)
    except Exception:
        await websocket.close(code=1008, reason="Invalid authentication token")
        return

    await handle_interview_websocket(websocket, session_id, "" if local_mode() else token, user.sub)


@api.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
async def unknown_api_route(path: str):
    """An unknown /api path is a JSON 404, never the dashboard's index.html."""
    raise HTTPException(status_code=404, detail="Not found")


app.include_router(api)
# Registered last: the built dashboard and /extension.zip, when present (the Docker image).
mount_frontend(app, settings.frontend_dir, settings.extension_zip)
