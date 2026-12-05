import logging
from langgraph.graph import StateGraph, START
from core.graph.state import GraphState
from core.graph.supervisor import supervisor_node, phi_model
from core.graph.context import trim_history
from core.prompts.persona import JARVIS_SYSTEM_PROMPT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def local_phi_node(state: GraphState):
    logger.info("--- УЗЕЛ: local_phi ---")
    history = trim_history(state["messages"], phi_model.tokenizer)
    messages = [{"role": "system", "content": JARVIS_SYSTEM_PROMPT}] + history
    response_text = phi_model.chat(messages, max_tokens=1024)
    return {"messages": [{"role": "assistant", "content": response_text}]}


def escalation_node(state: GraphState):
    logger.warning("--- УЗЕЛ: escalation (ЗАГЛУШКА) ---")
    return {
        "messages": [{
            "role": "assistant",
            "content": "[escalation] Облачная эскалация ещё не подключена. Запрос сохранён для будущей настройки Tier 1/Tier 2."
        }],
        "resolution": "escalated_stub"
    }


def finalize_node(state: GraphState):
    logger.info("--- УЗЕЛ: finalize ---")
    return {}  # ФИКС: пустая дельта, не весь state


workflow = StateGraph(GraphState)
workflow.add_node("supervisor", supervisor_node)
workflow.add_node("local_phi", local_phi_node)
workflow.add_node("escalation", escalation_node)
workflow.add_node("finalize", finalize_node)
workflow.add_edge(START, "supervisor")
app = workflow.compile()


def run_cli():
    print("\n=== Джарвис (Local Test) ===")
    print("Введите 'exit' для выхода.\n")
    state = {
        "messages": [], "intent": "",
        "conscious_state": {"user_intent": "", "current_task": "", "constraints": []},
        "bounded_evidence": [], "state_hash": "", "resolution": None, "mean_token_prob": 0.0
    }

    while True:
        user_input = input("You: ")
        if user_input.lower() in ['exit', 'quit']:
            break
        state["messages"].append({"role": "user", "content": user_input})

        try:
            result = app.invoke(state, config={"recursion_limit": 10})
            state = result
            if state["messages"] and state["messages"][-1]["role"] == "assistant":
                print(f"\nJarvis: {state['messages'][-1]['content']}\n")
            else:
                print("\nJarvis: (Нет ответа от графа)\n")
        except Exception as e:
            logger.error(f"Ошибка выполнения графа: {e}")
            print(f"\n[Ошибка]: {e}\n")


if __name__ == "__main__":
    run_cli()
