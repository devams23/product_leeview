"""Bring-your-own-keys: NVIDIA NIM, OpenRouter, any OpenAI-compatible API, and Deepgram.

Keys are encrypted here (Fernet) before they reach the store. The secret is KEY_ENCRYPTION_KEY, or
in local mode a secret generated once into DATA_DIR/secret.key. In Supabase mode the table is
readable only with the service role (RLS on, no policies). Nothing ever sends a stored key
back to a browser: the dashboard sees a masked hint, and the extension gets short-lived Deepgram
tokens minted from the key instead of the key itself.
"""

import logging
import os
import re
import threading
from dataclasses import dataclass
from typing import Optional

import httpx
from cryptography.fernet import Fernet, InvalidToken

from config import get_settings

logger = logging.getLogger(__name__)

PROVIDERS = ("nvidia_nim", "openrouter", "openai_compatible", "deepgram")
LLM_PROVIDERS = ("nvidia_nim", "openrouter", "openai_compatible")
# Providers that need more than a key: the OpenAI-compatible one needs its base URL and model.
CONFIGURABLE_PROVIDERS = ("openai_compatible",)
SECRET_FILE = "secret.key"
_secret_lock = threading.Lock()

# Printable, no whitespace. Real keys are 32-100 characters; the bounds only catch paste mistakes.
_KEY_PATTERN = re.compile(r"^[\x21-\x7e]{16,512}$")


class MissingKeysError(Exception):
    """The session owner has no usable key for something the interview needs.

    `missing` holds "llm" (no usable AI provider) and/or "deepgram".
    """

    def __init__(self, missing: list[str]):
        self.missing = missing
        super().__init__(f"Missing API keys: {', '.join(missing)}")


class KeyStoreUnavailable(Exception):
    """No encryption secret is available, so keys cannot be stored or read."""


KEY_STORE_MESSAGE = (
    "This LeeView server can't read saved API keys yet: KEY_ENCRYPTION_KEY is not set. "
    "If you run the server, set it in the backend .env and restart."
)


def missing_keys_message(missing: list[str]) -> str:
    """Says which key the user still has to add, and what it is for."""
    if "llm" in missing and "deepgram" in missing:
        return (
            "No API keys yet. Add a Deepgram key and an AI key (NVIDIA NIM, OpenRouter or an "
            "OpenAI-compatible provider) in LeeView Settings, then start the interview."
        )
    if "deepgram" in missing:
        return "Your Deepgram key is missing. Add it in LeeView Settings: it hears you and gives the interviewer a voice."
    return (
        "Your AI key is missing. Add an NVIDIA NIM, OpenRouter or an OpenAI-compatible key "
        "in LeeView Settings: it runs the interviewer."
    )


def rejected_key_message(exc: BaseException) -> Optional[str]:
    """If a provider refused the user's key (HTTP 401/403), says which one. Otherwise None."""
    if not isinstance(exc, httpx.HTTPStatusError) or exc.response.status_code not in (401, 403):
        return None
    host = exc.request.url.host or ""
    if "nvidia" in host:
        name = "NVIDIA NIM"
    elif "openrouter" in host:
        name = "OpenRouter"
    elif "deepgram" in host:
        name = "Deepgram"
    else:
        name = "Your AI provider"
    return f"{name} rejected your API key. Check or replace it in LeeView Settings."


@dataclass(frozen=True)
class ResolvedKeys:
    nvidia_nim: str = ""
    openrouter: str = ""
    deepgram: str = ""
    openai_compatible: str = ""
    openai_base_url: str = ""
    openai_model: str = ""

    @property
    def has_openai_compatible(self) -> bool:
        return bool(self.openai_compatible and self.openai_base_url and self.openai_model)

    def missing(self) -> list[str]:
        gaps = []
        if not (self.nvidia_nim or self.openrouter or self.has_openai_compatible):
            gaps.append("llm")
        if not self.deepgram:
            gaps.append("deepgram")
        return gaps

    def __repr__(self) -> str:  # never print keys, even in a traceback
        held = [name for name in PROVIDERS if getattr(self, name)]
        return f"ResolvedKeys(held={held})"


def _local_secret() -> str:
    """The secret generated on first use into DATA_DIR, so a local install needs no setup."""
    path = os.path.join(get_settings().data_dir, SECRET_FILE)
    with _secret_lock:
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(Fernet.generate_key().decode())
        with open(path) as f:
            return f.read().strip()


def _fernet() -> Fernet:
    settings = get_settings()
    secret = settings.key_encryption_key
    if not secret and settings.storage == "sqlite":
        try:
            secret = _local_secret()
        except OSError as e:
            raise KeyStoreUnavailable(f"Cannot create the key secret in {settings.data_dir}") from e
    if not secret:
        raise KeyStoreUnavailable("KEY_ENCRYPTION_KEY is not set")
    try:
        return Fernet(secret.encode())
    except (ValueError, TypeError) as e:
        raise KeyStoreUnavailable("KEY_ENCRYPTION_KEY is not a valid Fernet key") from e


def encrypt(plain: str) -> str:
    return _fernet().encrypt(plain.encode()).decode()


def decrypt(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()


def mask(key: str) -> str:
    return f"…{key[-4:]}" if len(key) >= 8 else "…"


def validate_key(provider: str, key: str) -> str:
    """The trimmed key, or ValueError with a message the dashboard can show."""
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider '{provider}'")
    key = (key or "").strip()
    if not _KEY_PATTERN.match(key):
        raise ValueError("That doesn't look like an API key. Paste the whole key, without spaces.")
    return key


def _store():
    # Imported lazily so this module (and the LLM factory that imports it) loads without a store.
    from storage import get_store

    return get_store()


def _rows(user_id: str) -> list[dict]:
    return _store().get_key_rows(user_id)


def key_status(user_id: str) -> dict[str, dict]:
    """Per provider: whether a key is saved, its masked hint and when it was saved."""
    saved = {row["provider"]: row for row in _rows(user_id)}
    return {
        name: {
            "saved": name in saved,
            "hint": saved[name]["hint"] if name in saved else None,
            "updated_at": saved[name]["updated_at"] if name in saved else None,
        }
        for name in PROVIDERS
    }


def save_key(user_id: str, provider: str, key: str) -> None:
    key = validate_key(provider, key)
    _store().put_key_row(user_id, provider, encrypt(key), mask(key))


def delete_key(user_id: str, provider: str) -> None:
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider '{provider}'")
    _store().delete_key_row(user_id, provider)


def save_provider_settings(user_id: str, provider: str, base_url: str, model: str) -> None:
    """Base URL and model for a provider that needs them. ValueError with a message the dashboard shows."""
    if provider not in CONFIGURABLE_PROVIDERS:
        raise ValueError(f"'{provider}' has no settings besides its key")
    base_url = (base_url or "").strip().rstrip("/")
    model = (model or "").strip()
    if not re.match(r"^https?://[^\s/]+(/\S*)?$", base_url) or len(base_url) > 500:
        raise ValueError("The base URL should look like https://api.openai.com/v1")
    if not model or len(model) > 200 or any(c.isspace() for c in model):
        raise ValueError("Enter the model name, for example gpt-4o-mini")
    _store().put_setting(user_id, f"{provider}.base_url", base_url)
    _store().put_setting(user_id, f"{provider}.model", model)


def get_provider_settings(user_id: str, provider: str) -> dict:
    return {
        "base_url": _store().get_setting(user_id, f"{provider}.base_url") or "",
        "model": _store().get_setting(user_id, f"{provider}.model") or "",
    }


def load_user_keys(user_id: str) -> dict[str, str]:
    """The user's decrypted keys. A row that no longer decrypts (rotated secret) is skipped."""
    fernet = _fernet()  # a missing secret is a server problem, reported before any query
    keys: dict[str, str] = {}
    for row in _rows(user_id):
        try:
            keys[row["provider"]] = fernet.decrypt(row["ciphertext"].encode()).decode()
        except InvalidToken:
            logger.error("Stored %s key for a user does not decrypt; was KEY_ENCRYPTION_KEY rotated?", row["provider"])
    return keys


def resolve_keys(user_id: str, user_keys: Optional[dict[str, str]] = None) -> ResolvedKeys:
    """The keys a session runs on: the user's own, topped up with the server's when allowed.

    ALLOW_SERVER_KEYS=true is for self-hosting and local development. In a public deployment it
    stays false, so nobody's interview is billed to the operator.
    """
    settings = get_settings()
    if user_keys is None:
        try:
            user_keys = load_user_keys(user_id)
        except KeyStoreUnavailable:
            if not settings.allow_server_keys:
                raise
            user_keys = {}

    def pick(name: str, server_value: str) -> str:
        return user_keys.get(name) or (server_value if settings.allow_server_keys else "")

    openai = {"base_url": "", "model": ""}
    if user_keys.get("openai_compatible"):
        try:
            openai = get_provider_settings(user_id, "openai_compatible")
        except Exception:  # noqa: BLE001 - settings are optional; a key without them is not usable
            logger.warning("Could not read OpenAI-compatible settings")
    return ResolvedKeys(
        nvidia_nim=pick("nvidia_nim", settings.nvidia_nim_api_key),
        openrouter=pick("openrouter", settings.openrouter_api_key),
        deepgram=pick("deepgram", settings.deepgram_api_key),
        openai_compatible=user_keys.get("openai_compatible", ""),
        openai_base_url=openai["base_url"],
        openai_model=openai["model"],
    )
