"""Where interviews and keys are kept: SQLite by default, Supabase when STORAGE=supabase.

The module-level functions have the same names, arguments and results as
services/supabase_client.py, so callers only change their import.
"""
import functools
import os

from config import get_settings


@functools.lru_cache(maxsize=1)
def get_store():
    settings = get_settings()
    if settings.storage == "supabase":
        from storage.supabase_store import SupabaseStore

        return SupabaseStore()
    from storage.sqlite_store import SqliteStore

    os.makedirs(settings.data_dir, exist_ok=True)
    return SqliteStore(os.path.join(settings.data_dir, "leeview.db"))


def create_session(*args, **kwargs):
    return get_store().create_session(*args, **kwargs)


def update_session(*args, **kwargs):
    return get_store().update_session(*args, **kwargs)


def get_session(*args, **kwargs):
    return get_store().get_session(*args, **kwargs)


def log_transcript(*args, **kwargs):
    return get_store().log_transcript(*args, **kwargs)


def save_code_snapshot(*args, **kwargs):
    return get_store().save_code_snapshot(*args, **kwargs)


def log_state_transition(*args, **kwargs):
    return get_store().log_state_transition(*args, **kwargs)


def save_debrief(*args, **kwargs):
    return get_store().save_debrief(*args, **kwargs)


def load_resume_state(*args, **kwargs):
    return get_store().load_resume_state(*args, **kwargs)


def save_turn_metrics(*args, **kwargs):
    return get_store().save_turn_metrics(*args, **kwargs)


def upsert_session_usage(*args, **kwargs):
    return get_store().upsert_session_usage(*args, **kwargs)
