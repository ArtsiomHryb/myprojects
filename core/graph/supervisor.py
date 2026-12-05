import hashlib
import json
import logging
import re
from langgraph.types import Command
from typing import Literal
from core.models.phi_mlx import PhiMLX
from core.graph.state import GraphState

logger = logging.getLogger(__name__)
phi_model = PhiMLX()

VALID_INTENTS = {"chat", "code", "research"}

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


def compute_state_hash(state: GraphState) -> str:
    payload = f"{state.get('intent', '')}|{json.dumps(state.get('conscious_state', {}), sort_keys=True)}"
    return hashlib.sha256(payload.encode()).hexdigest()


def llm_classify(text: str) -> str:
    prompt = (
        "Task: classify user message into ONE category: chat, code, research.\n"
        "Examples:\n"
        '  "Привет" -> {"intent":"chat"}\n'
        '  "Как дела?" -> {"intent":"chat"}\n'
        '  "Напиши функцию сортировки" -> {"intent":"code"}\n'
        '  "Отрефактори этот код" -> {"intent":"code"}\n'
        '  "Найди курс доллара сегодня" -> {"intent":"research"}\n'
        '  "Какая инфляция в Беларуси за 2025" -> {"intent":"research"}\n'
        f'Message: "{text}"\n'
        "Respond with JSON only. No explanation. First char must be {."
    )
    result = phi_model.generate_guided_json(prompt, schema={"intent": "string"})
    raw = str(result.get("intent", "")).strip().lower()
    aliases = {
        "greeting": "chat", "small_talk": "chat", "conversation": "chat",
        "programming": "code", "coding": "code", "development": "code",
        "search": "research", "lookup": "research", "information": "research",
    }
    raw = aliases.get(raw, raw)
    if raw not in VALID_INTENTS:
        logger.warning(f"LLM вернула мусор {raw!r} -> fallback 'chat'")
        return "chat"
    return raw


def supervisor_node(state: GraphState) -> Command[Literal["local_phi", "escalation", "finalize"]]:
    user_msg = state["messages"][-1]["content"]
    intent = rule_based_intent(user_msg)
    source = "rule"
    if intent is None:
        intent = llm_classify(user_msg[:300])
        source = "llm"

    logger.info(f"supervisor [{source}]: intent={intent!r}")

    state_hash = compute_state_hash(state)
    update = {"intent": intent, "state_hash": state_hash}

    if intent in ("chat", "code"):
        goto = "local_phi"
    elif intent == "research":
        goto = "escalation"
    else:
        goto = "local_phi"

    return Command(update=update, goto=goto)
