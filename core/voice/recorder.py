import logging
import threading
import numpy as np

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MAX_DURATION_SEC = 120


def beep(kind: str = "start"):
    import subprocess
    sound = "/System/Library/Sounds/Glass.aiff" if kind == "start" else "/System/Library/Sounds/Pop.aiff"
    try:
        subprocess.run(["afplay", sound], check=False, timeout=2)
    except Exception:
        pass


def record_push_to_talk() -> np.ndarray:
    import sounddevice as sd

    frames = []
    stop = threading.Event()
    start_time = None

    def callback(indata, frames_count, time_info, status):
        if status:
            logger.warning(f"audio status: {status}")
        if not stop.is_set():
            frames.append(indata.copy())

    beep("start")
    print("🎤 Запись... нажми Enter чтобы остановить")

    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        callback=callback,
    )
    with stream:
        input()

    stop.set()
    beep("stop")

    if not frames:
        return np.zeros((0,), dtype="float32")

    audio = np.concatenate(frames, axis=0).flatten()
    duration = len(audio) / SAMPLE_RATE
    if duration > MAX_DURATION_SEC:
        logger.warning(f"запись обрезана до {MAX_DURATION_SEC}с (было {duration:.1f}с)")
        audio = audio[:MAX_DURATION_SEC * SAMPLE_RATE]
    logger.info(f"записано {duration:.2f}с")
    return audio
