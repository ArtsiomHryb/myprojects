import sqlite3
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_DB = Path("data/documents.db")


class DocumentStore:
    def __init__(self, db_path: Path = DEFAULT_DB):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        self._migrate()

    def _init_schema(self):
        cur = self._conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                full_text TEXT NOT NULL,
                char_count INTEGER,
                chunk_count INTEGER,
                added_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                text TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(document_id);
        """)
        self._conn.commit()

    def _migrate(self):
        cur = self._conn.cursor()
        for sql in (
            "ALTER TABLE documents ADD COLUMN file_type TEXT DEFAULT 'pdf'",
            "ALTER TABLE documents ADD COLUMN structured_metadata TEXT",
        ):
            try:
                cur.execute(sql)
            except sqlite3.OperationalError:
                pass
        self._conn.commit()

    def add_document(self, title: str, path: str, full_text: str, chunks: list,
                     file_type: str = "pdf", structured: Optional[dict] = None) -> int:
        cur = self._conn.cursor()
        cur.execute("SELECT id FROM documents WHERE path = ?", (path,))
        existing = cur.fetchone()
        if existing:
            logger.info(f"Документ уже загружен: {path} (id={existing['id']})")
            return existing["id"]

        now = datetime.now(timezone.utc).isoformat()
        struct_json = json.dumps(structured, ensure_ascii=False) if structured else None
        cur.execute(
            "INSERT INTO documents (title, path, full_text, char_count, chunk_count, added_at, file_type, structured_metadata) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (title, path, full_text, len(full_text), len(chunks), now, file_type, struct_json),
        )
        doc_id = cur.lastrowid
        for i, chunk in enumerate(chunks):
            cur.execute(
                "INSERT INTO document_chunks (document_id, chunk_index, text) VALUES (?, ?, ?)",
                (doc_id, i, chunk),
            )
        self._conn.commit()
        logger.info(f"Документ добавлен: {title} (id={doc_id}, type={file_type}, chunks={len(chunks)})")
        return doc_id

    def list_documents(self) -> list:
        cur = self._conn.cursor()
        cur.execute("SELECT id, title, path, char_count, chunk_count, added_at, file_type "
                    "FROM documents ORDER BY added_at DESC")
        return [dict(r) for r in cur.fetchall()]

    def search_chunks(self, query: str, limit: int = 3, doc_id: Optional[int] = None) -> list:
        tokens = [t for t in query.lower().split() if len(t) > 2]
        if not tokens:
            return []
        cur = self._conn.cursor()
        where = " OR ".join(["LOWER(c.text) LIKE ?" for _ in tokens])
        params = [f"%{t}%" for t in tokens]
        if doc_id is not None:
            where = f"({where}) AND c.document_id = ?"
            params.append(doc_id)
        cur.execute(
            f"SELECT c.id, c.text, c.document_id, c.chunk_index, d.title "
            f"FROM document_chunks c JOIN documents d ON c.document_id = d.id "
            f"WHERE {where} LIMIT ?",
            params + [limit * 3],
        )
        rows = [dict(r) for r in cur.fetchall()]
        for r in rows:
            t = r["text"].lower()
            r["score"] = sum(1 for tok in tokens if tok in t)
        rows.sort(key=lambda r: r["score"], reverse=True)
        return rows[:limit]

    def get_document(self, doc_id: int) -> Optional[dict]:
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
        r = cur.fetchone()
        if not r:
            return None
        d = dict(r)
        if d.get("structured_metadata"):
            try:
                d["structured_metadata"] = json.loads(d["structured_metadata"])
            except json.JSONDecodeError:
                pass
        return d

    def get_all_chunks(self, doc_id: int, limit: int = 20) -> list:
        cur = self._conn.cursor()
        cur.execute(
            "SELECT * FROM document_chunks WHERE document_id = ? ORDER BY chunk_index LIMIT ?",
            (doc_id, limit),
        )
        return [dict(r) for r in cur.fetchall()]

    def delete_document(self, doc_id: int):
        cur = self._conn.cursor()
        cur.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        self._conn.commit()

    def close(self):
        self._conn.close()
