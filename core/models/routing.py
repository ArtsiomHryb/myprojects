import re

TIER2_PATTERNS = [
    r"\b(проанализируй|сравни|объясни\s+почему|спланируй|спроектируй)\b",
    r"\b(архитектур|стратег|дорожн\w+\s+карт|схем\w+\s+работ)\b",
    r"\bпочему\b.*\b(лучше|хуже|выбрать|предпочт)\b",
    r"\b(подробн\w+\s+разбор|глубок\w+\s+анализ)\b",
]
LENGTH_THRESHOLD = 300


def classify_tier(text: str) -> int:
    if len(text) > LENGTH_THRESHOLD:
        return 2
    t = text.lower()
    if any(re.search(p, t) for p in TIER2_PATTERNS):
        return 2
    return 1
