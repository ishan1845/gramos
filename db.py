import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

def _resolve_db_path() -> str:
    env_db = os.getenv("GRAMOS_DB")
    if env_db:
        return env_db
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return "/tmp/gramos.db"
    if not os.access(".", os.W_OK):
        return "/tmp/gramos.db"
    return "gramos.db"


DB_PATH = _resolve_db_path()
_INITIALIZED_FOR: Optional[str] = None


def get_conn() -> sqlite3.Connection:
    global DB_PATH
    try:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    except sqlite3.OperationalError:
        DB_PATH = "/tmp/gramos.db"
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_db() -> None:
    global _INITIALIZED_FOR
    if _INITIALIZED_FOR != DB_PATH:
        init_db()
        _INITIALIZED_FOR = DB_PATH


def init_db() -> None:
    global _INITIALIZED_FOR
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        cur.execute(
            "INSERT OR IGNORE INTO meta (key, value) VALUES ('day_offset', '0')"
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                id TEXT PRIMARY KEY,
                name TEXT DEFAULT '',
                village TEXT DEFAULT '',
                ward TEXT DEFAULT '',
                problem TEXT DEFAULT '',
                problem_original TEXT DEFAULT '',
                department TEXT DEFAULT 'General',
                priority TEXT DEFAULT 'Normal',
                status TEXT DEFAULT 'New',
                deadline TEXT DEFAULT '',
                escalation_level INTEGER DEFAULT 0,
                last_escalated_deadline TEXT DEFAULT '',
                lang TEXT DEFAULT 'en',
                rating TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        # Safe migrations for existing DBs
        cols = {
            r["name"]
            for r in cur.execute("PRAGMA table_info(cases)").fetchall()
        }
        if "lang" not in cols:
            cur.execute("ALTER TABLE cases ADD COLUMN lang TEXT DEFAULT 'en'")
        if "rating" not in cols:
            cur.execute("ALTER TABLE cases ADD COLUMN rating TEXT DEFAULT ''")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                from_status TEXT NOT NULL,
                to_status TEXT NOT NULL,
                actor TEXT NOT NULL,
                note TEXT DEFAULT '',
                at TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                action TEXT NOT NULL,
                reason TEXT NOT NULL,
                at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        _INITIALIZED_FOR = DB_PATH
    finally:
        conn.close()


def get_day_offset() -> int:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT value FROM meta WHERE key = 'day_offset'"
        ).fetchone()
        return int(row["value"]) if row else 0
    finally:
        conn.close()


def skip_days(days: int) -> int:
    conn = get_conn()
    try:
        current = get_day_offset()
        new_offset = current + int(days)
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('day_offset', ?)",
            (str(new_offset),),
        )
        conn.commit()
        return new_offset
    finally:
        conn.close()


def now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=get_day_offset())


def now_iso() -> str:
    return now().isoformat()


def reset_db() -> None:
    conn = get_conn()
    try:
        conn.execute("DELETE FROM cases")
        conn.execute("DELETE FROM history")
        conn.execute("DELETE FROM agent_log")
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('day_offset', '0')"
        )
        conn.commit()
    finally:
        conn.close()


def next_case_id() -> str:
    conn = get_conn()
    try:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM cases").fetchone()
        idx = (row["cnt"] if row else 0) + 1
        while True:
            cid = f"GR-{idx:04d}"
            exists = conn.execute(
                "SELECT 1 FROM cases WHERE id = ?", (cid,)
            ).fetchone()
            if not exists:
                return cid
            idx += 1
    finally:
        conn.close()


def create_case_row(data: Dict[str, Any]) -> Dict[str, Any]:
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO cases (
                id, name, village, ward, problem, problem_original,
                department, priority, status, deadline,
                escalation_level, last_escalated_deadline, lang, rating, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["id"],
                data.get("name", ""),
                data.get("village", ""),
                data.get("ward", ""),
                data.get("problem", ""),
                data.get("problem_original", ""),
                data.get("department", "General"),
                data.get("priority", "Normal"),
                data.get("status", "New"),
                data.get("deadline", ""),
                int(data.get("escalation_level", 0)),
                data.get("last_escalated_deadline", ""),
                data.get("lang", "en"),
                data.get("rating", ""),
                data.get("created_at", now_iso()),
            ),
        )
        conn.commit()
        return get_case(data["id"])  # type: ignore
    finally:
        conn.close()


def get_case(case_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_cases() -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM cases ORDER BY created_at DESC, id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def update_case(case_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not fields:
        return get_case(case_id)
    allowed = {
        "name",
        "village",
        "ward",
        "problem",
        "problem_original",
        "department",
        "priority",
        "status",
        "deadline",
        "escalation_level",
        "last_escalated_deadline",
        "lang",
        "rating",
    }
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return get_case(case_id)
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [case_id]
    conn = get_conn()
    try:
        conn.execute(f"UPDATE cases SET {set_clause} WHERE id = ?", values)
        conn.commit()
        return get_case(case_id)
    finally:
        conn.close()


def add_history(
    case_id: str, from_status: str, to_status: str, actor: str, note: str = ""
) -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO history (case_id, from_status, to_status, actor, note, at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (case_id, from_status, to_status, actor, note, now_iso()),
        )
        conn.commit()
    finally:
        conn.close()


def get_history(case_id: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM history WHERE case_id = ? ORDER BY id ASC", (case_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_agent_log(case_id: str, action: str, reason: str) -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO agent_log (case_id, action, reason, at)
            VALUES (?, ?, ?, ?)
            """,
            (case_id, action, reason, now_iso()),
        )
        conn.commit()
    finally:
        conn.close()


def list_agent_logs(limit: int = 100) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM agent_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
