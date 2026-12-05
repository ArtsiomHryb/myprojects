import hashlib
import json
import logging
from langgraph.types import Command
from typing import Literal
from core.models.phi_mlx import PhiMLX
from core.graph.state import GraphState

logger = logging.getLogger(__name__)
phi_model = PhiMLX()

VALID_INTENTS = {"chat", "code", "research"}


def compute_state_hash(state: GraphState) -> str:
    payload = f"{state.get('intent', '')}|{json.dumps(state.get('conscious_state', {}), sort_keys=True)}"
    return hashlib.sha256(payload.encode()).hexdigest()


def supervisor_node(state: GraphState) -> Command[Literal["local_phi", "escalation", "finalize"]]:
    user_msg = state['messages'][-1]['content'][:200]
    intent_prompt = (
        f"Classify the user message into EXACTLY one of: chat, code, research.\n"
        f"Message: {user_msg!r}\n"
        f"Output JSON: {{\"intent\": \"chat\" | \"code\" | \"research\"}}"
    )

    result = phi_model.generate_guided_json(intent_prompt, schema={"intent": "string"})
    raw_intent = result.get("intent", "")

    # Нормализация: нижний регистр, обрезка, маппинг синонимов
    normalized = str(raw_intent).strip().lower()
    aliases = {
        "greeting": "chat", "small_talk": "chat", "chatting": "chat",
        "conversation": "chat", "general": "chat",
        "programming": "code", "coding": "code", "development": "code",
        "search": "research", "lookup": "research", "factual": "research",
        "information": "research", "web": "research",
    }
    normalized = aliases.get(normalized, normalized)

    if normalized not in VALID_INTENTS:
        logger.warning(f"Недопустимый intent {raw_intent!r} → fallback 'chat'")
        normalized = "chat"

    logger.info(f"supervisor: raw={raw_intent!r} → final={normalized!r}")

    state_hash = compute_state_hash(state)
    update = {"intent": normalized, "state_hash": state_hash}

    if normalized in ["chat", "code"]:
        goto = "local_phi"
    elif normalized == "research":
        goto = "escalation"
    else:
        goto = "local_phi"  # на всякий случай — лучше ответить, чем молчать

    return Command(update=update, goto=goto)
