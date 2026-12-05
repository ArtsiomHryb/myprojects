import sqlite3
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_DB = Path("data/memory.db")


class MemoryStore:
    def __init__(self, db_path: Path = DEFAULT_DB):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        cur = self._conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                topic TEXT,
                source TEXT,
                confidence REAL DEFAULT 0.8,
                created_at TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                seen_count INTEGER DEFAULT 1,
                UNIQUE(text, topic)
            );
            CREATE INDEX IF NOT EXISTS idx_facts_topic ON facts(topic);
            CREATE INDEX IF NOT EXISTS idx_facts_last_seen ON facts(last_seen);

            CREATE TABLE IF NOT EXISTS merge_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                action TEXT NOT NULL,
                candidate TEXT NOT NULL,
                existing TEXT,
                reason TEXT
            );
        """)
        self._conn.commit()

    def add_fact(self, text: str, topic: Optional[str] = None,
                 source: str = "user", confidence: float = 0.8) -> int:
        now = datetime.now(timezone.utc).isoformat()
        cur = self._conn.cursor()
        cur.execute(
            "SELECT id, seen_count FROM facts WHERE text = ? AND COALESCE(topic,'') = COALESCE(?,'')",
            (text, topic),
        )
        row = cur.fetchone()
        if row:
            cur.execute(
                "UPDATE facts SET last_seen = ?, seen_count = seen_count + 1 WHERE id = ?",
                (now, row["id"]),
            )
            self._conn.commit()
            return row["id"]
        cur.execute(
            "INSERT INTO facts (text, topic, source, confidence, created_at, last_seen) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (text, topic, source, confidence, now, now),
        )
        self._conn.commit()
        return cur.lastrowid

    def search_facts(self, query: str, limit: int = 5) -> list:
        tokens = [t for t in query.lower().split() if len(t) > 2]
        if not tokens:
            return []
        cur = self._conn.cursor()
        where = " OR ".join(["LOWER(text) LIKE ?" for _ in tokens])
        params = [f"%{t}%" for t in tokens]
        cur.execute(
            f"SELECT id, text, topic, confidence, seen_count FROM facts "
            f"WHERE {where} ORDER BY seen_count DESC, last_seen DESC LIMIT ?",
            params + [limit],
        )
        return [dict(r) for r in cur.fetchall()]

    def all_facts(self, limit: int = 1000) -> list:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM facts ORDER BY last_seen DESC LIMIT ?", (limit,))
        return [dict(r) for r in cur.fetchall()]

    def log_merge(self, action: str, candidate: str,
                  existing: Optional[str] = None, reason: str = ""):
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO merge_log (timestamp, action, candidate, existing, reason) "
            "VALUES (?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), action, candidate, existing, reason),
        )
        self._conn.commit()

    def close(self):
        self._conn.close()
