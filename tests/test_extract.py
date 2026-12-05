import tempfile
from pathlib import Path
import pytest
from core.memory.store import MemoryStore
from core.memory.memgov import MemGov
from core.memory.extract import should_try_extract, extract_facts, persist_facts


class FakeCloud:
    def __init__(self, response: str):
        self.response = response
        self.calls = 0

    def chat(self, messages, max_tokens=300, temperature=0.0):
        self.calls += 1
        return self.response


@pytest.fixture
def store():
    tmp = tempfile.mkdtemp()
    s = MemoryStore(db_path=Path(tmp) / "t.db")
    yield s
    s.close()


def test_should_try_extract_positive():
    assert should_try_extract("Меня зовут Артём")
    assert should_try_extract("Я люблю Python")
    assert should_try_extract("Запомни: я живу в Минске")
    assert should_try_extract("Мой проект — Джарвис")


def test_should_try_extract_negative():
    assert not should_try_extract("Привет")
    assert not should_try_extract("Как дела?")
    assert not should_try_extract("Напиши функцию сортировки")


def test_extract_skips_when_no_trigger():
    cloud = FakeCloud('{"facts": []}')
    facts = extract_facts(cloud, "Привет", "Здравствуй")
    assert facts == []
    assert cloud.calls == 0, "Groq не должен вызываться без триггера"


def test_extract_calls_groq_when_trigger():
    cloud = FakeCloud('{"facts": [{"text": "Зовут Артём", "topic": "identity"}]}')
    facts = extract_facts(cloud, "Меня зовут Артём", "Приятно познакомиться")
    assert len(facts) == 1
    assert facts[0]["text"] == "Зовут Артём"
    assert cloud.calls == 1


def test_extract_handles_malformed_json():
    cloud = FakeCloud("not json at all")
    facts = extract_facts(cloud, "Меня зовут Артём", "...")
    assert facts == []


def test_persist_facts_inserts(store):
    memgov = MemGov(store)
    stats = persist_facts(memgov, [{"text": "Зовут Артём", "topic": "identity"}])
    assert stats["inserted"] == 1
    assert len(store.all_facts()) == 1


def test_persist_facts_dedup(store):
    memgov = MemGov(store)
    facts = [{"text": "Зовут Артём", "topic": "identity"}]
    persist_facts(memgov, facts)
    stats = persist_facts(memgov, facts)
    assert stats["duplicate"] == 1
    assert len(store.all_facts()) == 1
