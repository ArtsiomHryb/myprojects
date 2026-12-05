import re

CODE_PATTERNS = [
    r"\b(напиши|реализуй|сделай)\b.*\b(функци|скрипт|класс|код|программ)",
    r"\b(python|javascript|typescript|go|rust|java|c\+\+|sql)\b",
    r"\b(def |class |function |import |return )",
    r"\b(алгоритм|парсинг|api|json|regex|сортировк)",
]
RESEARCH_PATTERNS = [
    r"\b(найди|найти|поищи|поиск|погугли|загугли)\b",
    r"\b(свежи|актуальн|последн|текущ)\w*\s+(данн|новост|статистик|инфляц|курс|цена)",
    r"\b(инфляц|ввп|статистик|новост|исследован)\w*\b.*\b(20[2-9]\d|сегодня|сейчас)",
]


def _match_any(text: str, patterns: list) -> bool:
    t = text.lower()
    return any(re.search(p, t) for p in patterns)


def rule_based_intent(text: str):
    if _match_any(text, CODE_PATTERNS):
        return "code"
    if _match_any(text, RESEARCH_PATTERNS):
        return "research"
    return None
