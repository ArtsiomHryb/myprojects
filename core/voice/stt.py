import logging
import os

import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv("STT_MODEL", "mlx-community/whisper-small-mlx")
DEFAULT_LANG = os.getenv("STT_LANG", "ru") or None


def transcribe(audio: np.ndarray, model: str = DEFAULT_MODEL,
               language: str = DEFAULT_LANG) -> str:
    if audio is None or len(audio) == 0:
        return ""

    try:
        import mlx_whisper
    except ImportError:
        raise ValueError("mlx-whisper не установлен: pip install mlx-whisper")

    if audio.dtype != np.float32:
        audio = audio.astype(np.float32)

    try:
        result = mlx_whisper.transcribe(
            audio,
            path_or_hf_repo=model,
            language=language,
            condition_on_previous_text=False,
            verbose=False,
        )
    except FileNotFoundError as e:
        if "ffmpeg" in str(e).lower():
            raise RuntimeError(
                "mlx_whisper требует ffmpeg для декодирования аудио. "
                "Установи: brew install ffmpeg"
            ) from e
        raise

    text = (result.get("text") or "").strip()
    logger.info(f"STT: {len(text)} символов")
    return text
