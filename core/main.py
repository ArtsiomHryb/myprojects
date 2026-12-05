import logging
from langgraph.graph import StateGraph, START, END
from core.graph.state import GraphState
from core.graph.supervisor import supervisor_node, phi_model
from core.graph.context import trim_history
from core.prompts.persona import JARVIS_SYSTEM_PROMPT
from core.models.cloud_client import cloud_client
from core.memory.store import MemoryStore
from core.memory.memgov import MemGov
from core.memory.retrieval import retrieval_for_prompt
from core.memory.extract import extract_facts, persist_facts
from core.models.routing import classify_tier

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

memory_store = MemoryStore()
memgov = MemGov(memory_store)

CODE_MODE_ADDON = (
    "\n\nРежим: КОД. Сейчас пользователь просит код. "
    "Пиши ПОЛНЫЙ рабочий код в ```python блоках. "
    "Не задавай уточняющих вопросов. "
    "Комментарии в коде — коротко, по делу."
)


def local_phi_node(state: GraphState):
    logger.info("--- УЗЕЛ: local_phi ---")
    intent = state.get("intent", "chat")
    user_msg = state["messages"][-1]["content"]
    history = trim_history(state["messages"], phi_model.tokenizer)

    memory_ctx = retrieval_for_prompt(memory_store, user_msg)
    base = JARVIS_SYSTEM_PROMPT + ("\n\n" + memory_ctx if memory_ctx else "")

    if intent == "code":
        system_prompt = base + CODE_MODE_ADDON
        temp, max_tok = 0.2, 1500
    else:
        system_prompt = base
        temp, max_tok = 0.7, 1024

    logger.info(f"local_phi: intent={intent!r}, temp={temp}, memory={'yes' if memory_ctx else 'no'}")
    messages = [{"role": "system", "content": system_prompt}] + history
    response_text = phi_model.chat(messages, max_tokens=max_tok, temp=temp)
    return {
        "messages": [{"role": "assistant", "content": response_text}],
        "resolution": "local",
    }


def escalation_node(state: GraphState):
    logger.warning("--- УЗЕЛ: escalation (Tier 1) ---")
    if not cloud_client:
        return {
            "messages": [{"role": "assistant", "content": "[escalation] Облако не настроено."}],
            "resolution": "escalated_stub",
        }
    user_msg = state["messages"][-1]["content"]
    history = trim_history(state["messages"], phi_model.tokenizer)
    memory_ctx = retrieval_for_prompt(memory_store, user_msg)
    base = JARVIS_SYSTEM_PROMPT + ("\n\n" + memory_ctx if memory_ctx else "")
    messages = [{"role": "system", "content": base}] + history

    tier = classify_tier(user_msg)
    logger.info(f"escalation: tier={tier}")
    response_text = cloud_client.chat(messages, tier=tier, max_tokens=1024, temperature=0.7)

    return {
        "messages": [{"role": "assistant", "content": response_text}],
        "resolution": f"escalated_tier{tier}",
    }


def memory_extract_node(state: GraphState):
    logger.info("--- УЗЕЛ: memory_extract ---")
    if not cloud_client:
        return {"memory_processed": True}

    # последняя пара user/assistant
    msgs = state["messages"]
    if len(msgs) < 2 or msgs[-1]["role"] != "assistant":
        return {"memory_processed": True}
    user_text = msgs[-2]["content"]
    assistant_text = msgs[-1]["content"]

    facts = extract_facts(cloud_client, user_text, assistant_text)
    if facts:
        stats = persist_facts(memgov, facts)
        logger.info(f"memory_extract: извлечено {len(facts)} → {stats}")
    else:
        logger.info("memory_extract: нечего сохранять")
    return {"memory_processed": True}


def finalize_node(state: GraphState):
    logger.info("--- УЗЕЛ: finalize ---")
    return {}


workflow = StateGraph(GraphState)
workflow.add_node("supervisor", supervisor_node)
workflow.add_node("local_phi", local_phi_node)
workflow.add_node("escalation", escalation_node)
workflow.add_node("memory_extract", memory_extract_node)
workflow.add_node("finalize", finalize_node)

workflow.add_edge(START, "supervisor")
workflow.add_edge("local_phi", "memory_extract")
workflow.add_edge("escalation", "memory_extract")
workflow.add_edge("memory_extract", END)

app = workflow.compile()


def run_cli():
    print("\n=== Джарвис (Local + Cloud + Memory) ===")
    print("Введите 'exit' для выхода.\n")
    state = {
        "messages": [], "intent": "",
        "conscious_state": {"user_intent": "", "current_task": "", "constraints": []},
        "bounded_evidence": [], "state_hash": "", "resolution": None,
        "mean_token_prob": 0.0, "memory_processed": False,
    }
    while True:
        user_input = input("You: ")
        if user_input.lower() in ("exit", "quit"):
            break
        state["messages"].append({"role": "user", "content": user_input})
        try:
            state = app.invoke(state, config={"recursion_limit": 10})
            if state["messages"] and state["messages"][-1]["role"] == "assistant":
                print(f"\nJarvis: {state['messages'][-1]['content']}\n")
            else:
                print("\nJarvis: (нет ответа)\n")
        except Exception as e:
            logger.error(f"Ошибка графа: {e}")
            print(f"\n[Ошибка]: {e}\n")


if __name__ == "__main__":
    run_cli()
