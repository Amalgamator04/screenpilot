from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import os
import sqlite3
import uuid

# Keep browser/desktop context in memory for the current backend session.
_latest_browser: dict[str, Any] | None = None
_latest_desktop: dict[str, Any] | None = None
_latest_screenshot: bytes | None = None
_history: list[dict[str, Any]] = []

DB_PATH = Path(os.getenv(
    "SCREENPILOT_DB_PATH",
    str(Path(__file__).resolve().parent / "screenpilot.db")
))

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def init_db() -> None:
    with _connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT 'New chat',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id);
        """)

def create_conversation(title: str = "New chat") -> dict:
    init_db()
    conversation_id = str(uuid.uuid4())
    timestamp = now_iso()
    with _connect() as db:
        db.execute(
            """INSERT INTO conversations(id, title, created_at, updated_at)
               VALUES (?, ?, ?, ?)""",
            (conversation_id, title[:80] or "New chat", timestamp, timestamp)
        )
    return get_conversation(conversation_id)

def list_conversations() -> list[dict]:
    init_db()
    with _connect() as db:
        rows = db.execute("""
            SELECT c.id, c.title, c.created_at, c.updated_at,
                   COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        """).fetchall()
    return [dict(row) for row in rows]

def get_conversation(conversation_id: str) -> dict | None:
    init_db()
    with _connect() as db:
        row = db.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()
        if row is None:
            return None
        messages = db.execute("""
            SELECT id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,)).fetchall()
    result = dict(row)
    result["messages"] = [dict(message) for message in messages]
    return result

def get_messages(conversation_id: str, limit: int = 30) -> list[dict]:
    init_db()
    with _connect() as db:
        rows = db.execute("""
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (conversation_id, max(1, min(limit, 100)))).fetchall()
    return [dict(row) for row in reversed(rows)]

def add_message(conversation_id: str, role: str, content: str) -> dict:
    if role not in ("user", "assistant"):
        raise ValueError("role must be 'user' or 'assistant'")
    timestamp = now_iso()
    with _connect() as db:
        exists = db.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()
        if exists is None:
            raise KeyError("Conversation not found")

        db.execute("""
            INSERT INTO messages(conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, role, content, timestamp))

        if role == "user":
            count = db.execute(
                "SELECT COUNT(*) FROM messages WHERE conversation_id = ?",
                (conversation_id,)
            ).fetchone()[0]
            if count == 1:
                title = " ".join(content.split())[:65] or "New chat"
                db.execute(
                    "UPDATE conversations SET title = ? WHERE id = ?",
                    (title, conversation_id)
                )

        db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (timestamp, conversation_id)
        )

    return get_conversation(conversation_id)

def delete_conversation(conversation_id: str) -> bool:
    init_db()
    with _connect() as db:
        cursor = db.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )
        return cursor.rowcount > 0

def set_browser(data: dict) -> None:
    global _latest_browser
    _latest_browser = data
    _history.append({"kind": "browser", "data": data, "at": now_iso()})
    del _history[:-20]

def set_desktop(data: dict) -> None:
    global _latest_desktop
    _latest_desktop = data

def set_screenshot(data: bytes) -> None:
    global _latest_screenshot
    _latest_screenshot = data

def get_context() -> dict:
    return {
        "browser": _latest_browser,
        "desktop": _latest_desktop,
        "recent_events": _history[-10:]
    }

def get_screenshot() -> bytes | None:
    return _latest_screenshot
