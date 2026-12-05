from core.graph.context import trim_history


class FakeTokenizer:
    def encode(self, text):
        return list(range(len(text)))


def test_empty_history():
    assert trim_history([], FakeTokenizer()) == []


def test_short_history_unchanged():
    msgs = [{"role": "user", "content": "hi"}]
    assert trim_history(msgs, FakeTokenizer()) == msgs


def test_long_history_trimmed():
    msgs = [
        {"role": "user", "content": "a" * 10000},
        {"role": "assistant", "content": "b" * 10000},
        {"role": "user", "content": "c" * 100},
    ]
    result = trim_history(msgs, FakeTokenizer(), budget=500)
    assert len(result) < len(msgs)
    assert result[-1] == msgs[-1], "последнее сообщение должно сохраняться"


def test_preserves_system_message():
    msgs = [
        {"role": "system", "content": "persona"},
        {"role": "user", "content": "a" * 10000},
        {"role": "assistant", "content": "b" * 10000},
    ]
    result = trim_history(msgs, FakeTokenizer(), budget=200)
    assert any(m["role"] == "system" for m in result)
