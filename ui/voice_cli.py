import logging
import signal
import sys

from core.main import app as graph_app
from core.voice.recorder import record_push_to_talk
from core.voice.stt import transcribe
from core.voice.tts import speak

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def fresh_state():
    return {
        "messages": [], "intent": "",
        "conscious_state": {"user_intent": "", "current_task": "", "constraints": []},
        "bounded_evidence": [], "state_hash": "", "resolution": None,
        "mean_token_prob": 0.0, "memory_processed": False,
    }


def run():
    print("\n=== Джарвис (голосовой режим) ===")
    print("Enter -> говори -> Enter -> ответ. Ctrl+C — выход.\n")
    state = fresh_state()

    try:
        while True:
            try:
                audio = record_push_to_talk()
            except KeyboardInterrupt:
                break

            if len(audio) < 1600:
                print("⚠ Слишком короткая запись, попробуй ещё раз\n")
                continue

            print("🧠 Распознаю...")
            user_text = transcribe(audio)
            if not user_text:
                print("⚠ Не распознано\n")
                continue
            print(f"✅ Ты: {user_text}\n")

            state["messages"].append({"role": "user", "content": user_text})

            print("🤔 Джарвис думает...")
            try:
                state = graph_app.invoke(state, config={"recursion_limit": 10})
            except Exception as e:
                logger.exception("graph failed")
                print(f"[Ошибка]: {e}\n")
                continue

            last = state["messages"][-1] if state["messages"] else None
            if not last or last["role"] != "assistant":
                print("(нет ответа)\n")
                continue

            print(f"Jarvis: {last['content']}\n")
            print("🔊 Озвучиваю...")
            try:
                speak(last["content"])
            except Exception as e:
                logger.warning(f"TTS не удался: {e}")
            print()
    except KeyboardInterrupt:
        pass
    finally:
        print("\nПока.")


if __name__ == "__main__":
    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))
    run()
