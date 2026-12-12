from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings

# Local mode has no accounts: every session and key belongs to this one user.
LOCAL_USER_ID = "local"


class Settings(BaseSettings):
    # Server-owned provider keys. Used only when ALLOW_SERVER_KEYS is true (self-hosting / local dev);
    # otherwise every user brings their own keys from the dashboard profile.
    deepgram_api_key: str = ""
    nvidia_nim_api_key: str = ""
    allow_server_keys: bool = False
    # Fernet key that encrypts users' saved API keys. Generate one with:
    #   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    # Left empty in local mode, a secret is generated into DATA_DIR on first use.
    key_encryption_key: str = ""
    # Lifetime of the Deepgram tokens the extension uses to open its speech-to-text socket.
    stt_token_ttl_s: int = 60
    # How long a dropped interview waits for the client to reconnect before it is wrapped up.
    resume_grace_s: float = 45.0
    nvidia_nim_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_nim_model: str = "nvidia/llama-3.1-nemotron-70b-instruct"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct"
    # USD per million tokens for the configured model; 0 leaves the LLM share of cost_usd at zero.
    llm_input_price_per_mtok: float = 0.0
    llm_output_price_per_mtok: float = 0.0
    # "mock" replays canned files from sample_responses/; use it only for offline UI work.
    llm_provider: str = "nvidia_nim"
    # "sqlite" (default): one local file, no sign-in. "supabase": hosted mode, experimental.
    storage: Literal["sqlite", "supabase"] = "sqlite"
    # Where the SQLite file and the generated key-encryption secret live (a Docker volume).
    data_dir: str = "/data"
    # Built dashboard and extension zip served by the backend; missing paths are skipped.
    frontend_dir: str = ""
    extension_zip: str = ""
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    # Comma-separated browser origins that may call the API from another site (the extension runs on
    # leetcode.com). The dashboard is same-origin and the extension popup has host permissions, so
    # neither needs to be listed. Never "*" in local mode: there is no sign-in, so any page could use your keys.
    cors_origins: str = "https://leetcode.com"
    # Comma-separated Host names the server answers to (ports ignored). Blocks DNS rebinding.
    # Add a name here to reach the server under another one; "*" turns the check off.
    allowed_hosts: str = "localhost,127.0.0.1"

    @model_validator(mode="after")
    def _supabase_needs_its_settings(self):
        if self.storage == "supabase":
            missing = [
                name
                for name in ("supabase_url", "supabase_service_role_key", "supabase_anon_key", "supabase_jwt_secret")
                if not getattr(self, name)
            ]
            if missing:
                raise ValueError(f"STORAGE=supabase needs {', '.join(n.upper() for n in missing)}")
        return self

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
