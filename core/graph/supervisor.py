import logging
from langgraph.types import Command
from typing import Literal
from core.models.phi_mlx import PhiMLX
from core.graph.state import GraphState
from core.graph.rules import rule_based_intent
from core.graph.hashing import compute_state_hash

logger = logging.getLogger(__name__)
phi_model = PhiMLX()

VALID_INTENTS = {"chat", "code", "research"}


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
