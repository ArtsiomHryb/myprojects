import logging
from core.memory.store import MemoryStore

logger = logging.getLogger(__name__)


def retrieval_for_prompt(store: MemoryStore, query: str, limit: int = 5) -> str:
    facts = store.search_facts(query, limit=limit)
    if not facts:
        return ""
    lines = [f"- {f['text']}" for f in facts]
    logger.info(f"retrieval: {len(facts)} фактов для '{query[:50]}'")
    return "Что ты помнишь о пользователе (используй естественно, не перечисляй списком):\n" + "\n".join(lines)
