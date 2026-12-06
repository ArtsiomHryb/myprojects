import logging
import os
import subprocess

logger = logging.getLogger(__name__)

DEFAULT_VOICE = os.getenv("TTS_VOICE", "Milena")
DEFAULT_RATE = int(os.getenv("TTS_RATE", "180"))

NO_SAY_SUFFIX = ("\n\n(ответ озвучен)")


def speak(text: str, voice: str = DEFAULT_VOICE, rate: int = DEFAULT_RATE) -> None:
    clean = _clean_for_speech(text)
    if not clean:
        return
    try:
        subprocess.run(
            ["say", "-v", voice, "-r", str(rate), clean],
            check=False, timeout=120,
        )
    except FileNotFoundError:
        logger.error("say не найден — это macOS-only. Установи espeak-ng для Linux.")
    except subprocess.TimeoutExpired:
        logger.warning("say не успел за 120с — прерываю")


def _clean_for_speech(text: str) -> str:
    import re
    # Убираем code-блоки (в них озвучивать нечего)
    text = re.sub(r"```[\s\S]*?```", " [код] ", text)
    # Убираем markdown-ссылки, оставляем текст
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Убираем markdown-разметку (жирный, курсив, заголовки)
    text = re.sub(r"[*_#`>]+", "", text)
    # Схлопываем пробелы
    text = re.sub(r"\s+", " ", text).strip()
    return text
