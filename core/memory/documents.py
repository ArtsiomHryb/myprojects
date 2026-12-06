import sqlite3
import numpy as np
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from core.memory.embeddings import (
    embed_passages, embed_query, vec_to_blob, blob_to_vec,
)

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
            "ALTER TABLE document_chunks ADD COLUMN embedding BLOB",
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

        # Эмбеддинги — батчами, чтобы не жечь память
        vectors = None
        try:
            logger.info(f"Индексация {len(chunks)} чанков...")
            vectors = embed_passages(chunks)
            logger.info(f"Эмбеддинги готовы: shape={vectors.shape}")
        except Exception as e:
            logger.warning(f"Эмбеддинги не удались ({e}) — индексирую только текст")

        for i, chunk in enumerate(chunks):
            emb_blob = None
            if vectors is not None and i < len(vectors):
                emb_blob = vec_to_blob(vectors[i])
            cur.execute(
                "INSERT INTO document_chunks (document_id, chunk_index, text, embedding) "
                "VALUES (?, ?, ?, ?)",
                (doc_id, i, chunk, emb_blob),
            )
        self._conn.commit()
        logger.info(f"Документ добавлен: {title} (id={doc_id}, type={file_type}, chunks={len(chunks)})")
        return doc_id

    def list_documents(self) -> list:
        cur = self._conn.cursor()
        cur.execute("SELECT id, title, path, char_count, chunk_count, added_at, file_type "
                    "FROM documents ORDER BY added_at DESC")
        return [dict(r) for r in cur.fetchall()]

    def _keyword_search(self, query: str, limit: int,
                        doc_id: Optional[int]) -> list:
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
            f"SELECT c.id, c.text, c.document_id, c.chunk_index, d.title, c.embedding "
            f"FROM document_chunks c JOIN documents d ON c.document_id = d.id "
            f"WHERE {where} LIMIT ?",
            params + [limit * 3],
        )
        rows = [dict(r) for r in cur.fetchall()]
        for r in rows:
            t = r["text"].lower()
            r["kw_score"] = sum(1 for tok in tokens if tok in t)
        rows.sort(key=lambda r: r["kw_score"], reverse=True)
        return rows

    def _semantic_search(self, query: str, limit: int,
                         doc_id: Optional[int]) -> list:
        try:
            q_vec = embed_query(query)
        except Exception as e:
            logger.warning(f"Semantic search недоступен ({e})")
            return []

        cur = self._conn.cursor()
        sql = ("SELECT c.id, c.text, c.document_id, c.chunk_index, d.title, c.embedding "
               "FROM document_chunks c JOIN documents d ON c.document_id = d.id "
               "WHERE c.embedding IS NOT NULL")
        params = []
        if doc_id is not None:
            sql += " AND c.document_id = ?"
            params.append(doc_id)
        cur.execute(sql, params)
        rows = cur.fetchall()
        if not rows:
            return []

        scored = []
        for r in rows:
            d = dict(r)
            emb = blob_to_vec(d["embedding"])
            if emb.shape[0] != q_vec.shape[0]:
                continue
            d["sem_score"] = float(np.dot(q_vec, emb))
            scored.append(d)
        scored.sort(key=lambda x: x["sem_score"], reverse=True)
        return scored[:limit * 3]

    def search_chunks(self, query: str, limit: int = 3,
                      doc_id: Optional[int] = None) -> list:
        if not query.strip():
            return []

        # Guard: без осмысленных токенов (>2 символов) — не ищем.
        # Иначе semantic search вернёт top-K на любой мусор вроде «и я он».
        tokens = [t for t in query.lower().split() if len(t) > 2]
        if not tokens:
            return []

        kw = self._keyword_search(query, limit, doc_id)
        sem = self._semantic_search(query, limit, doc_id)

        # RRF (Reciprocal Rank Fusion) — k=60 стандарт
        K = 60
        scores = {}
        data = {}
        for rank, r in enumerate(kw):
            rid = r["id"]
            scores[rid] = scores.get(rid, 0) + 1.0 / (K + rank + 1)
            data[rid] = r
        for rank, r in enumerate(sem):
            rid = r["id"]
            scores[rid] = scores.get(rid, 0) + 1.0 / (K + rank + 1)
            data[rid] = r

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:limit]
        result = []
        for rid, score in ranked:
            row = data[rid].copy()
            row.pop("embedding", None)
            row["rrf_score"] = score
            result.append(row)
        return result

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
