from typing import List, Dict

MAX_CONTEXT_TOKENS = 16384
GENERATION_RESERVE = 2048
SYSTEM_RESERVE = 512
HISTORY_BUDGET = MAX_CONTEXT_TOKENS - GENERATION_RESERVE - SYSTEM_RESERVE


def trim_history(messages: List[Dict[str, str]], tokenizer, budget: int = HISTORY_BUDGET) -> List[Dict[str, str]]:
    """
    Оставляет самые новые сообщения, влезающие в budget токенов.
    Всегда сохраняет system-сообщения и хотя бы одно последнее сообщение.
    """
    if not messages:
        return messages

    system_msgs = [m for m in messages if m.get("role") == "system"]
    other_msgs = [m for m in messages if m.get("role") != "system"]

    system_tokens = sum(len(tokenizer.encode(m["content"])) for m in system_msgs)
    remaining = budget - system_tokens

    kept = []
    for msg in reversed(other_msgs):
        tokens = len(tokenizer.encode(msg["content"]))
        if tokens > remaining and kept:
            break
        kept.insert(0, msg)
        remaining -= tokens

    return system_msgs + kept
