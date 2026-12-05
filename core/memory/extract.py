import json
import logging
import re
from core.memory.memgov import MemGov

logger = logging.getLogger(__name__)

FACT_TRIGGERS = [
    r"\b(меня зовут|моё имя|я живу|я работаю|я учусь)\b",
    r"\b(я люблю|мне нравится|я предпочитаю|я не люблю|ненавижу)\b",
    r"\b(я (хочу|планирую|собираюсь))\b",
    r"\b(мой|моя|моё|мои)\b.*\b(проект|цель|план|бюджет|работа|семья)\b",
    r"\b(запомни|запиши|не забудь)\b",
]

EXTRACT_PROMPT = """Extract stable, verifiable facts about the user from this exchange.
Output JSON only: {{"facts": [{{"text": "...", "topic": "..."}}]}}
Rules:
- Only facts the user stated directly (not assistant's guesses)
- Only stable facts (name, preferences, situation, goals) — not transient ("I'm tired today")
- topic: short English lowercase label (identity, preferences, goals, work, family, tech, budget)
- If nothing to extract, return {{"facts": []}}
- Max 3 facts.

User: {user}
Assistant: {assistant}
"""


def should_try_extract(user_text: str) -> bool:
    t = user_text.lower()
    return any(re.search(p, t) for p in FACT_TRIGGERS)


def extract_facts(cloud_client, user_text: str, assistant_text: str) -> list:
    if not should_try_extract(user_text):
        return []
    prompt = EXTRACT_PROMPT.format(user=user_text[:500], assistant=assistant_text[:500])
    try:
        raw = cloud_client.chat(
            [{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.0,
        )
        start, end = raw.find("{"), raw.rfind("}") + 1
        if start == -1 or end == 0:
            return []
        data = json.loads(raw[start:end])
        facts = data.get("facts", [])
        return [f for f in facts if isinstance(f, dict) and f.get("text")]
    except Exception as e:
        logger.warning(f"extract_facts failed: {e}")
        return []


def persist_facts(memgov: MemGov, facts: list, source: str = "dialogue") -> dict:
    results = {"inserted": 0, "duplicate": 0, "conflict": 0, "rejected": 0}
    for f in facts:
        r = memgov.propose(
            text=f["text"],
            topic=f.get("topic"),
            source=source,
            confidence=0.75,
        )
        results[r["action"]] = results.get(r["action"], 0) + 1
    return results
