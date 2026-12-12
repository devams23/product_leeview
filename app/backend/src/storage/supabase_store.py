"""Hosted mode (STORAGE=supabase). Experimental: kept for a future hosted LeeView, not tested in CI.

Session writes go through services/supabase_client.py (per-user clients, so RLS applies). The
dashboard in this mode reads Supabase directly, so the /api read endpoints are SQLite-only.
"""
from typing import Optional

from services import supabase_client as sb

KEYS_TABLE = "user_api_keys"
SETTINGS_TABLE = "user_settings"


class SupabaseStore:
    create_session = staticmethod(sb.create_session)
    update_session = staticmethod(sb.update_session)
    get_session = staticmethod(sb.get_session)
    log_transcript = staticmethod(sb.log_transcript)
    save_code_snapshot = staticmethod(sb.save_code_snapshot)
    log_state_transition = staticmethod(sb.log_state_transition)
    save_debrief = staticmethod(sb.save_debrief)
    load_resume_state = staticmethod(sb.load_resume_state)
    save_turn_metrics = staticmethod(sb.save_turn_metrics)
    upsert_session_usage = staticmethod(sb.upsert_session_usage)

    def list_sessions_full(self, user_id: str) -> list[dict]:
        raise NotImplementedError("In Supabase mode the dashboard reads Supabase directly")

    def get_session_full(self, user_id: str, session_id: str) -> Optional[dict]:
        raise NotImplementedError("In Supabase mode the dashboard reads Supabase directly")

    def history_page(self, user_id: str, **kwargs) -> dict:
        raise NotImplementedError("In Supabase mode the dashboard reads Supabase directly")

    # Keys use the service role (the table has RLS on and no policies).
    def get_key_rows(self, user_id: str) -> list[dict]:
        result = sb.supabase.table(KEYS_TABLE).select("provider, ciphertext, hint, updated_at").eq("user_id", user_id).execute()
        return result.data or []

    def put_key_row(self, user_id: str, provider: str, ciphertext: str, hint: str) -> None:
        from datetime import datetime, timezone

        sb.supabase.table(KEYS_TABLE).upsert({
            "user_id": user_id, "provider": provider, "ciphertext": ciphertext, "hint": hint,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).execute()

    def delete_key_row(self, user_id: str, provider: str) -> None:
        sb.supabase.table(KEYS_TABLE).delete().eq("user_id", user_id).eq("provider", provider).execute()

    def get_setting(self, user_id: str, name: str) -> Optional[str]:
        result = sb.supabase.table(SETTINGS_TABLE).select("value").eq("user_id", user_id).eq("name", name).execute()
        return result.data[0]["value"] if result.data else None

    def put_setting(self, user_id: str, name: str, value: str) -> None:
        sb.supabase.table(SETTINGS_TABLE).upsert({"user_id": user_id, "name": name, "value": value}).execute()
