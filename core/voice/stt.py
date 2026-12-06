import logging
import os
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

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

    tmp = Path(tempfile.mkstemp(suffix=".wav")[1])
    try:
        sf.write(str(tmp), audio, 16000)
        result = mlx_whisper.transcribe(
            str(tmp),
            path_or_hf_repo=model,
            language=language,
            condition_on_previous_text=False,
            verbose=False,
        )
        text = (result.get("text") or "").strip()
        logger.info(f"STT: {len(text)} символов")
        return text
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass
