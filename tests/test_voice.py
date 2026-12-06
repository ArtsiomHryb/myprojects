import numpy as np
import pytest
from unittest.mock import MagicMock, patch
from core.voice.tts import _clean_for_speech


def test_clean_for_speech_removes_code_blocks():
    text = "Вот код:\n```python\nprint('hi')\n```\nГотово."
    clean = _clean_for_speech(text)
    assert "print" not in clean
    assert "[код]" in clean
    assert "Готово" in clean


def test_clean_for_speech_removes_links():
    text = "Смотри [документацию](https://example.com) тут"
    clean = _clean_for_speech(text)
    assert "https" not in clean
    assert "документацию" in clean


def test_clean_for_speech_removes_markdown():
    text = "**Важно**: _тест_ с `кодом` и #заголовок"
    clean = _clean_for_speech(text)
    assert "*" not in clean
    assert "#" not in clean
    assert "Важно" in clean


def test_clean_for_speech_empty():
    assert _clean_for_speech("") == ""
    assert _clean_for_speech("   ") == ""


def test_transcribe_empty_audio():
    from core.voice.stt import transcribe
    assert transcribe(np.zeros((0,), dtype="float32")) == ""


def test_transcribe_mocked_mlx_whisper():
    """Транскрипция без реальной загрузки модели — через мок."""
    from core.voice.stt import transcribe

    fake_result = {"text": "  привет мир  "}
    fake_module = MagicMock()
    fake_module.transcribe.return_value = fake_result

    with patch.dict("sys.modules", {"mlx_whisper": fake_module}):
        audio = np.zeros((16000,), dtype="float32")  # 1 сек тишины
        result = transcribe(audio, model="fake", language="ru")
        assert result == "привет мир"
        fake_module.transcribe.assert_called_once()


def test_transcribe_strips_whitespace():
    from core.voice.stt import transcribe
    fake_module = MagicMock()
    fake_module.transcribe.return_value = {"text": "\n\n  тест  \n\n"}
    with patch.dict("sys.modules", {"mlx_whisper": fake_module}):
        result = transcribe(np.zeros((16000,), dtype="float32"), model="fake", language="ru")
        assert result == "тест"


def test_transcribe_handles_missing_text_field():
    from core.voice.stt import transcribe
    fake_module = MagicMock()
    fake_module.transcribe.return_value = {}
    with patch.dict("sys.modules", {"mlx_whisper": fake_module}):
        result = transcribe(np.zeros((16000,), dtype="float32"), model="fake", language="ru")
        assert result == ""
