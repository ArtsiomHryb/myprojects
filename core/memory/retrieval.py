import logging
from core.memory.store import MemoryStore
from core.memory.documents import DocumentStore

logger = logging.getLogger(__name__)


def retrieval_for_prompt(store: MemoryStore, query: str,
                         doc_store: DocumentStore = None, limit: int = 5) -> str:
    parts = []

    facts = store.search_facts(query, limit=limit)
    if facts:
        logger.info(f"retrieval: {len(facts)} фактов")
        parts.append(
            "Что ты помнишь о пользователе (используй естественно):\n"
            + "\n".join(f"- {f['text']}" for f in facts)
        )

    if doc_store is not None:
        chunks = doc_store.search_chunks(query, limit=3)
        if chunks:
            logger.info(f"retrieval: {len(chunks)} фрагментов из документов")
            fragment_lines = []
            for c in chunks:
                preview = c["text"].strip().replace("\n", " ")[:400]
                fragment_lines.append(f"[{c['title']}, фрагмент {c['chunk_index'] + 1}] {preview}...")
            parts.append(
                "Из загруженных документов (релевантные фрагменты):\n"
                + "\n".join(fragment_lines)
            )

    return "\n\n".join(parts)
