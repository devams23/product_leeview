"""The default local store: one SQLite file, no accounts.

Method names, arguments and result shapes copy services/supabase_client.py, so the interview handler
works unchanged on either store. The user_jwt arguments are accepted and ignored here.
"""
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Optional

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS interview_sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    leetcode_slug TEXT NOT NULL,
    leetcode_title TEXT NOT NULL,
    problem_difficulty TEXT,
    status TEXT NOT NULL DEFAULT 'PREPARING',
    started_at TEXT NOT NULL,
    completed_at TEXT,
    total_duration_seconds INTEGER,
    problem_description TEXT,
    problem_topics TEXT NOT NULL DEFAULT '[]',
    problem_language TEXT
);
CREATE TABLE IF NOT EXISTS transcript_logs (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    speaker TEXT NOT NULL,
    text TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    state_at_time TEXT NOT NULL,
    seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS code_snapshots (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    language TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS state_transitions (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    from_state TEXT NOT NULL,
    to_state TEXT NOT NULL,
    transitioned_at TEXT NOT NULL,
    triggered_by TEXT NOT NULL,
    seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS debriefs (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL UNIQUE REFERENCES interview_sessions(id) ON DELETE CASCADE,
    approach_score INTEGER,
    communication_score INTEGER,
    code_correctness_score INTEGER,
    code_quality_score INTEGER,
    time_management_score INTEGER,
    overall_score INTEGER,
    actionable_feedback TEXT NOT NULL DEFAULT '[]',
    similar_problems TEXT NOT NULL DEFAULT '[]',
    real_world_scenario TEXT,
    real_world_naive_approach TEXT,
    real_world_why_wins TEXT,
    senior_follow_up TEXT,
    summary TEXT,
    generated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turn_metrics (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,
    data TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS session_usage (
    session_id TEXT PRIMARY KEY REFERENCES interview_sessions(id) ON DELETE CASCADE,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_api_keys (
    user_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    ciphertext TEXT NOT NULL,
    hint TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, provider)
);
CREATE TABLE IF NOT EXISTS user_settings (
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (user_id, name)
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON interview_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_transcripts_session ON transcript_logs(session_id, seq);
CREATE INDEX IF NOT EXISTS idx_snapshots_session ON code_snapshots(session_id, seq);
CREATE INDEX IF NOT EXISTS idx_transitions_session ON state_transitions(session_id, seq);
"""

_SESSION_JSON = ("problem_topics",)
_DEBRIEF_JSON = ("actionable_feedback", "similar_problems")
_SESSION_COLUMNS = {
    "leetcode_slug", "leetcode_title", "problem_difficulty", "status", "started_at", "completed_at",
    "total_duration_seconds", "problem_description", "problem_topics", "problem_language",
}
_DEBRIEF_COLUMNS = {
    "approach_score", "communication_score", "code_correctness_score", "code_quality_score",
    "time_management_score", "overall_score", "actionable_feedback", "similar_problems",
    "real_world_scenario", "real_world_naive_approach", "real_world_why_wins", "senior_follow_up", "summary",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _result(data) -> SimpleNamespace:
    return SimpleNamespace(data=data)


def _decode(row: sqlite3.Row, json_columns=()) -> dict:
    out = dict(row)
    out.pop("seq", None)
    for col in json_columns:
        if col in out and isinstance(out[col], str):
            out[col] = json.loads(out[col])
    return out


class SqliteStore:
    def __init__(self, path: str):
        self.path = path
        # One writer at a time: the handler persists from several threads at once.
        self._write_lock = threading.Lock()
        self._seq_lock = threading.Lock()
        self._seq = 0
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(_SCHEMA)
            if conn.execute("SELECT count(*) FROM schema_version").fetchone()[0] == 0:
                conn.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
            for table in ("transcript_logs", "code_snapshots", "state_transitions"):
                top = conn.execute(f"SELECT COALESCE(MAX(seq), 0) FROM {table}").fetchone()[0]
                self._seq = max(self._seq, top)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _next_seq(self) -> int:
        # Timestamps can tie inside one millisecond; a counter keeps insertion order exact.
        with self._seq_lock:
            self._seq += 1
            return self._seq

    def _write(self, sql: str, params=()) -> None:
        with self._write_lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(sql, params)
            finally:
                conn.close()

    def _read(self, sql: str, params=()) -> list[sqlite3.Row]:
        conn = self._connect()
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    # --- sessions -------------------------------------------------------------------------------

    def create_session(
        self,
        user_jwt: str,
        user_id: str,
        leetcode_slug: str,
        leetcode_title: str,
        problem_difficulty: Optional[str],
        problem_description: str = "",
        problem_topics: Optional[list[str]] = None,
        problem_language: str = "python",
    ):
        row = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "leetcode_slug": leetcode_slug,
            "leetcode_title": leetcode_title,
            "problem_difficulty": problem_difficulty,
            "status": "PREPARING",
            "started_at": _now(),
            "problem_description": problem_description,
            "problem_topics": json.dumps(problem_topics or []),
            "problem_language": problem_language,
        }
        cols = ", ".join(row)
        self._write(f"INSERT INTO interview_sessions ({cols}) VALUES ({', '.join('?' * len(row))})", tuple(row.values()))
        return _result([{**row, "problem_topics": problem_topics or []}])

    def update_session(self, user_jwt: str, session_id: str, **fields):
        unknown = set(fields) - _SESSION_COLUMNS
        if unknown:
            raise ValueError(f"Unknown session fields: {sorted(unknown)}")
        if not fields:
            return _result([])
        values = [json.dumps(v) if k in _SESSION_JSON else v for k, v in fields.items()]
        sets = ", ".join(f"{k} = ?" for k in fields)
        self._write(f"UPDATE interview_sessions SET {sets} WHERE id = ?", (*values, session_id))
        return _result([{"id": session_id, **fields}])

    def get_session(self, user_jwt: str, session_id: str):
        rows = self._read("SELECT * FROM interview_sessions WHERE id = ?", (session_id,))
        return _result(_decode(rows[0], _SESSION_JSON) if rows else None)

    def log_transcript(self, user_jwt: str, session_id: str, speaker: str, text: str, state_at_time: str):
        self._write(
            "INSERT INTO transcript_logs (id, session_id, speaker, text, timestamp, state_at_time, seq) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), session_id, speaker, text, _now(), state_at_time, self._next_seq()),
        )

    def save_code_snapshot(self, user_jwt: str, session_id: str, code: str, language: str):
        self._write(
            "INSERT INTO code_snapshots (id, session_id, code, language, captured_at, seq) VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), session_id, code, language, _now(), self._next_seq()),
        )

    def log_state_transition(self, user_jwt: str, session_id: str, from_state: str, to_state: str, triggered_by: str):
        self._write(
            "INSERT INTO state_transitions (id, session_id, from_state, to_state, transitioned_at, triggered_by, seq) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), session_id, from_state, to_state, _now(), triggered_by, self._next_seq()),
        )

    def save_debrief(self, user_jwt: str, session_id: str, debrief_data: dict):
        data = {k: v for k, v in debrief_data.items() if k in _DEBRIEF_COLUMNS}
        for col in _DEBRIEF_JSON:
            if col in data:
                data[col] = json.dumps(data[col] if data[col] is not None else [])
        row = {"id": str(uuid.uuid4()), "session_id": session_id, "generated_at": _now(), **data}
        cols = ", ".join(row)
        self._write(f"INSERT INTO debriefs ({cols}) VALUES ({', '.join('?' * len(row))})", tuple(row.values()))

    def load_resume_state(self, user_jwt: str, session_id: str) -> dict:
        transcript = self._read(
            "SELECT speaker, text FROM transcript_logs WHERE session_id = ? ORDER BY seq", (session_id,)
        )
        last = self._read(
            "SELECT to_state FROM state_transitions WHERE session_id = ? ORDER BY seq DESC LIMIT 1", (session_id,)
        )
        snap = self._read(
            "SELECT code, language FROM code_snapshots WHERE session_id = ? ORDER BY seq DESC LIMIT 1", (session_id,)
        )
        return {
            "transcript": [dict(r) for r in transcript],
            "state": last[0]["to_state"] if last else None,
            "code": dict(snap[0]) if snap else None,
        }

    # --- metrics --------------------------------------------------------------------------------

    def save_turn_metrics(self, session_id: str, row: dict):
        self._write(
            "INSERT INTO turn_metrics (id, session_id, data, created_at) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), session_id, json.dumps(row), _now()),
        )

    def upsert_session_usage(self, session_id: str, row: dict):
        self._write(
            "INSERT INTO session_usage (session_id, data, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(session_id) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
            (session_id, json.dumps(row), _now()),
        )

    def session_usage(self, session_id: str) -> Optional[dict]:
        rows = self._read("SELECT data FROM session_usage WHERE session_id = ?", (session_id,))
        return json.loads(rows[0]["data"]) if rows else None

    # --- dashboard reads ------------------------------------------------------------------------

    def _children(self, session_ids: list[str]) -> dict[str, dict[str, list]]:
        out = {sid: {"debriefs": [], "transcript_logs": [], "code_snapshots": []} for sid in session_ids}
        if not session_ids:
            return out
        marks = ", ".join("?" * len(session_ids))
        for row in self._read(f"SELECT * FROM debriefs WHERE session_id IN ({marks})", session_ids):
            out[row["session_id"]]["debriefs"].append(_decode(row, _DEBRIEF_JSON))
        for row in self._read(f"SELECT * FROM transcript_logs WHERE session_id IN ({marks}) ORDER BY seq", session_ids):
            out[row["session_id"]]["transcript_logs"].append(_decode(row))
        for row in self._read(f"SELECT * FROM code_snapshots WHERE session_id IN ({marks}) ORDER BY seq", session_ids):
            out[row["session_id"]]["code_snapshots"].append(_decode(row))
        return out

    def list_sessions_full(self, user_id: str) -> list[dict]:
        """Every session with debriefs, transcript and snapshots: the dashboard's Supabase select."""
        rows = [
            _decode(r, _SESSION_JSON)
            for r in self._read(
                "SELECT * FROM interview_sessions WHERE user_id = ? ORDER BY started_at DESC", (user_id,)
            )
        ]
        children = self._children([r["id"] for r in rows])
        return [{**r, **children[r["id"]]} for r in rows]

    def get_session_full(self, user_id: str, session_id: str) -> Optional[dict]:
        rows = self._read("SELECT * FROM interview_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
        if not rows:
            return None
        row = _decode(rows[0], _SESSION_JSON)
        return {**row, **self._children([session_id])[session_id]}

    def history_page(
        self,
        user_id: str,
        search: str = "",
        difficulty: Optional[str] = None,
        status: Optional[str] = None,
        sort: str = "newest",
        limit: int = 10,
        offset: int = 0,
        timezone_name: str = "UTC",
    ) -> dict:
        """Same result as the history_page SQL function in supabase/migrations/008_history_page.sql."""
        from zoneinfo import ZoneInfo

        try:
            tz = ZoneInfo(timezone_name)
        except Exception:  # noqa: BLE001 - an unknown zone (or no tz database) falls back to UTC
            tz = timezone.utc
        sessions = []
        for r in self._read(
            "SELECT s.id, s.leetcode_slug, s.leetcode_title, s.problem_difficulty, s.status, s.started_at, "
            "s.completed_at, s.total_duration_seconds, d.overall_score, d.summary "
            "FROM interview_sessions s LEFT JOIN debriefs d ON d.session_id = s.id WHERE s.user_id = ?",
            (user_id,),
        ):
            activity = r["completed_at"] or r["started_at"]
            duration = r["total_duration_seconds"]
            if duration is None and r["completed_at"]:
                secs = int((datetime.fromisoformat(r["completed_at"]) - datetime.fromisoformat(r["started_at"])).total_seconds())
                duration = secs if secs > 0 else None
            sessions.append({
                "id": r["id"], "leetcode_slug": r["leetcode_slug"], "leetcode_title": r["leetcode_title"],
                "problem_difficulty": r["problem_difficulty"], "status": r["status"], "activity_at": activity,
                "duration_seconds": duration, "overall_score": r["overall_score"], "summary": r["summary"],
            })

        needle = (search or "").lower()
        matching = [
            {**s, "month_key": datetime.fromisoformat(s["activity_at"]).astimezone(tz).strftime("%Y-%m")}
            for s in sessions
            if (not needle or needle in s["leetcode_title"].lower() or needle in s["leetcode_slug"].lower())
            and (difficulty is None or s["problem_difficulty"] == difficulty)
            and (status is None or s["status"] == status)
            and (sort == "newest" or s["overall_score"] is not None)
        ]
        # activity DESC then id, with the score order layered on top (stable sorts, last key first).
        matching.sort(key=lambda s: s["id"])
        matching.sort(key=lambda s: s["activity_at"], reverse=True)
        if sort == "lowest":
            matching.sort(key=lambda s: s["overall_score"])
        elif sort == "highest":
            matching.sort(key=lambda s: s["overall_score"], reverse=True)
        start = max(offset, 0)
        page = matching[start:start + min(limit, 50)]

        months: dict[str, list[int]] = {}
        for s in matching:
            if s["overall_score"] is not None:
                months.setdefault(s["month_key"], []).append(s["overall_score"])
        counts = lambda key: {  # noqa: E731
            v: sum(1 for s in sessions if s[key] == v) for v in {s[key] for s in sessions if s[key] is not None}
        }
        practiced = [s for s in sessions if s["status"] != "PREPARING"]
        return {
            "rows": page,
            "total": len(matching),
            "month_averages": {m: round(sum(v) / len(v), 1) for m, v in months.items()},
            "all_count": len(sessions),
            "difficulty_counts": counts("problem_difficulty"),
            "status_counts": counts("status"),
            "practice_count": len(practiced),
            "practice_seconds": sum(s["duration_seconds"] or 0 for s in practiced),
        }

    # --- keys and settings ----------------------------------------------------------------------

    def get_key_rows(self, user_id: str) -> list[dict]:
        return [
            dict(r)
            for r in self._read(
                "SELECT provider, ciphertext, hint, updated_at FROM user_api_keys WHERE user_id = ?", (user_id,)
            )
        ]

    def put_key_row(self, user_id: str, provider: str, ciphertext: str, hint: str) -> None:
        self._write(
            "INSERT INTO user_api_keys (user_id, provider, ciphertext, hint, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id, provider) DO UPDATE SET ciphertext = excluded.ciphertext, "
            "hint = excluded.hint, updated_at = excluded.updated_at",
            (user_id, provider, ciphertext, hint, _now()),
        )

    def delete_key_row(self, user_id: str, provider: str) -> None:
        self._write("DELETE FROM user_api_keys WHERE user_id = ? AND provider = ?", (user_id, provider))

    def get_setting(self, user_id: str, name: str) -> Optional[str]:
        rows = self._read("SELECT value FROM user_settings WHERE user_id = ? AND name = ?", (user_id, name))
        return rows[0]["value"] if rows else None

    def put_setting(self, user_id: str, name: str, value: str) -> None:
        self._write(
            "INSERT INTO user_settings (user_id, name, value) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id, name) DO UPDATE SET value = excluded.value",
            (user_id, name, value),
        )
