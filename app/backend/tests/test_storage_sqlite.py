"""SqliteStore: the default local store. Same calls and result shapes as services/supabase_client."""
import threading

import pytest

from storage.sqlite_store import SqliteStore


@pytest.fixture
def store(tmp_path):
    return SqliteStore(str(tmp_path / "leeview.db"))


def _new_session(store, **extra):
    result = store.create_session("tok", "local", "two-sum", "Two Sum", "Easy", "Find two.", ["Array"], "python", **extra)
    return result.data[0]["id"]


def test_create_and_get_session(store):
    sid = _new_session(store)
    row = store.get_session("tok", sid).data
    assert row["leetcode_title"] == "Two Sum"
    assert row["problem_topics"] == ["Array"]
    assert row["status"] == "PREPARING"
    assert row["started_at"]


def test_update_session_changes_fields(store):
    sid = _new_session(store)
    store.update_session("tok", sid, status="COMPLETED", total_duration_seconds=90)
    row = store.get_session("tok", sid).data
    assert row["status"] == "COMPLETED"
    assert row["total_duration_seconds"] == 90


def test_load_resume_state_matches_supabase_shape(store):
    sid = _new_session(store)
    store.log_transcript("tok", sid, "AI", "Hello", "INTRO")
    store.log_transcript("tok", sid, "USER", "Hi", "INTRO")
    store.log_state_transition("tok", sid, "INTRO", "AWAITING_CLARIFICATION", "LLM_SUGGESTION")
    store.save_code_snapshot("tok", sid, "a = 1", "python")
    store.save_code_snapshot("tok", sid, "a = 2", "python")
    state = store.load_resume_state("tok", sid)
    assert state == {
        "transcript": [{"speaker": "AI", "text": "Hello"}, {"speaker": "USER", "text": "Hi"}],
        "state": "AWAITING_CLARIFICATION",
        "code": {"code": "a = 2", "language": "python"},
    }


def test_load_resume_state_empty_session(store):
    sid = _new_session(store)
    assert store.load_resume_state("tok", sid) == {"transcript": [], "state": None, "code": None}


def test_save_debrief_then_full_session_contains_it(store):
    sid = _new_session(store)
    store.log_transcript("tok", sid, "AI", "Hello", "INTRO")
    store.save_code_snapshot("tok", sid, "x", "python")
    store.save_debrief("tok", sid, {"overall_score": 7, "actionable_feedback": ["a", "b"], "summary": "ok"})
    full = store.get_session_full("local", sid)
    assert full["debriefs"][0]["overall_score"] == 7
    assert full["debriefs"][0]["actionable_feedback"] == ["a", "b"]
    assert [t["text"] for t in full["transcript_logs"]] == ["Hello"]
    assert full["code_snapshots"][0]["code"] == "x"
    assert store.get_session_full("local", "missing") is None


def test_list_sessions_full_rows(store):
    a = _new_session(store)
    b = _new_session(store)
    rows = store.list_sessions_full("local")
    assert {r["id"] for r in rows} == {a, b}
    assert all("debriefs" in r for r in rows)


def test_history_page_paginates_and_counts(store):
    ids = [_new_session(store) for _ in range(3)]
    store.update_session("tok", ids[0], status="COMPLETED")
    store.save_debrief("tok", ids[0], {"overall_score": 8})
    page = store.history_page("local", limit=2, offset=0)
    assert page["total"] == 3
    assert len(page["rows"]) == 2
    assert page["all_count"] == 3
    assert page["status_counts"] == {"PREPARING": 2, "COMPLETED": 1}
    assert page["difficulty_counts"] == {"Easy": 3}
    best = store.history_page("local", sort="highest")
    assert [r["id"] for r in best["rows"]] == [ids[0]]
    assert store.history_page("local", search="zzz")["total"] == 0


def test_metrics_and_usage_upsert(store):
    sid = _new_session(store)
    store.save_turn_metrics(sid, {"turn_index": 0, "state": "INTRO", "kind": "reply"})
    store.upsert_session_usage(sid, {"turns": 1})
    store.upsert_session_usage(sid, {"turns": 2})
    assert store.session_usage(sid)["turns"] == 2


def test_key_rows_crud(store):
    store.put_key_row("local", "deepgram", "cipher", "…abcd")
    rows = store.get_key_rows("local")
    assert rows[0]["provider"] == "deepgram" and rows[0]["hint"] == "…abcd" and rows[0]["updated_at"]
    store.put_key_row("local", "deepgram", "cipher2", "…wxyz")
    assert store.get_key_rows("local")[0]["ciphertext"] == "cipher2"
    store.delete_key_row("local", "deepgram")
    assert store.get_key_rows("local") == []


def test_settings_roundtrip(store):
    assert store.get_setting("local", "openai_compatible.model") is None
    store.put_setting("local", "openai_compatible.model", "gpt-4o-mini")
    assert store.get_setting("local", "openai_compatible.model") == "gpt-4o-mini"


def test_data_survives_reopen(tmp_path):
    path = str(tmp_path / "leeview.db")
    sid = _new_session(SqliteStore(path))
    assert SqliteStore(path).get_session("tok", sid).data["leetcode_slug"] == "two-sum"


def test_concurrent_writes_do_not_lock(store):
    sid = _new_session(store)
    errors = []

    def worker(n):
        try:
            for i in range(50):
                store.log_transcript("tok", sid, "USER", f"{n}-{i}", "INTRO")
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len(store.load_resume_state("tok", sid)["transcript"]) == 400
