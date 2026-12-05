import logging
from typing import Optional
from core.memory.store import MemoryStore

logger = logging.getLogger(__name__)


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _jaccard(a: str, b: str) -> float:
    sa, sb = set(_normalize(a).split()), set(_normalize(b).split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


class MemGov:
    def __init__(self, store: MemoryStore):
        self.store = store

    def propose(self, text: str, topic: Optional[str] = None,
                source: str = "user", confidence: float = 0.8) -> dict:
        text = text.strip()
        if not text or len(text) < 3:
            return {"action": "rejected", "reason": "too_short", "id": None}

        cur = self.store._conn.cursor()
        cur.execute(
            "SELECT id FROM facts WHERE text = ? AND COALESCE(topic,'') = COALESCE(?,'')",
            (text, topic),
        )
        exact = cur.fetchone()
        if exact:
            self.store.add_fact(text, topic, source, confidence)
            self.store.log_merge("skip_duplicate", text, text, "exact_match")
            return {"action": "duplicate", "id": exact["id"], "reason": "exact_match"}

        candidates = self.store.search_facts(text, limit=10)
        for c in candidates:
            sim = _jaccard(text, c["text"])
            if sim >= 0.9:
                self.store.add_fact(c["text"], c.get("topic"), source, confidence)
                self.store.log_merge("skip_duplicate", text, c["text"], f"jaccard={sim:.2f}")
                return {"action": "duplicate", "id": c["id"], "reason": f"sim={sim:.2f}"}

        for c in candidates:
            sim = _jaccard(text, c["text"])
            if 0.5 <= sim < 0.9 and c.get("topic") and topic and c["topic"] == topic:
                self.store.log_merge(
                    "conflict", text, c["text"],
                    f"same topic='{topic}', sim={sim:.2f}, manual review required"
                )
                logger.warning(f"MemGov: конфликт в теме '{topic}': {text!r} vs {c['text']!r}")
                return {
                    "action": "conflict",
                    "id": None,
                    "reason": f"possible_contradiction topic='{topic}' sim={sim:.2f}",
                }

        fid = self.store.add_fact(text, topic, source, confidence)
        self.store.log_merge("insert", text, None, "new_fact")
        return {"action": "inserted", "id": fid, "reason": "new"}
