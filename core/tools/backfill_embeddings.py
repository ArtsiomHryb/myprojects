import logging
import numpy as np
from core.memory.documents import DocumentStore
from core.memory.embeddings import embed_passages, vec_to_blob

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def backfill(batch_size: int = 16):
    store = DocumentStore()
    cur = store._conn.cursor()

    cur.execute("SELECT id, title FROM documents")
    docs = cur.fetchall()
    if not docs:
        print("Документов нет — нечего пересчитывать")
        return

    total_updated = 0
    for doc in docs:
        doc_id, title = doc["id"], doc["title"]
        cur.execute(
            "SELECT id, text FROM document_chunks "
            "WHERE document_id = ? AND embedding IS NULL",
            (doc_id,),
        )
        chunks = cur.fetchall()
        if not chunks:
            print(f"[{doc_id}] {title}: уже проиндексирован")
            continue

        print(f"[{doc_id}] {title}: {len(chunks)} чанков без эмбеддингов")
        chunk_ids = [c["id"] for c in chunks]
        texts = [c["text"] for c in chunks]

        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_ids = chunk_ids[i:i + batch_size]
            try:
                vectors = embed_passages(batch_texts)
            except Exception as e:
                print(f"  ⚠ батч {i}: {e}")
                continue
            for j, cid in enumerate(batch_ids):
                cur.execute(
                    "UPDATE document_chunks SET embedding = ? WHERE id = ?",
                    (vec_to_blob(vectors[j]), cid),
                )
            store._conn.commit()
            print(f"  батч {i}-{i + len(batch_ids)}: OK ({total_updated + len(batch_ids)} всего)")
            total_updated += len(batch_ids)

    store.close()
    print(f"\nГотово. Обновлено чанков: {total_updated}")


if __name__ == "__main__":
    backfill()
