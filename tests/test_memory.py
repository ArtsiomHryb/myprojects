import tempfile
from pathlib import Path
import pytest
from core.memory.store import MemoryStore
from core.memory.memgov import MemGov, _jaccard


@pytest.fixture
def store():
    tmpdir = tempfile.mkdtemp()
    s = MemoryStore(db_path=Path(tmpdir) / "test.db")
    yield s
    s.close()


@pytest.fixture
def memgov(store):
    return MemGov(store)


def test_add_and_search(store):
    store.add_fact("Пользователь любит тёмную тему", topic="preferences")
    results = store.search_facts("тёмную тему")
    assert len(results) == 1
    assert "тёмную" in results[0]["text"]


def test_duplicate_seen_count(store):
    store.add_fact("любит кофе", topic="food")
    store.add_fact("любит кофе", topic="food")
    facts = store.all_facts()
    assert len(facts) == 1
    assert facts[0]["seen_count"] == 2


def test_search_empty_query(store):
    store.add_fact("факт про беларусь", topic="geo")
    assert store.search_facts("") == []
    assert store.search_facts("и я он") == []


def test_jaccard_identity():
    assert _jaccard("привет мир", "привет мир") == 1.0


def test_jaccard_disjoint():
    assert _jaccard("привет мир", "совсем другое") == 0.0


def test_jaccard_partial():
    s = _jaccard("я люблю кофе утром", "я люблю чай утром")
    assert 0.3 < s < 0.9


def test_memgov_inserts_new(memgov, store):
    r = memgov.propose("Пользователя зовут Артём", topic="identity")
    assert r["action"] == "inserted"
    assert r["id"] is not None


def test_memgov_rejects_short(memgov):
    assert memgov.propose("ok")["action"] == "rejected"
    assert memgov.propose("")["action"] == "rejected"


def test_memgov_duplicate(memgov):
    memgov.propose("Пользователь любит тёмную тему", topic="preferences")
    r = memgov.propose("Пользователь любит тёмную тему", topic="preferences")
    assert r["action"] == "duplicate"


def test_memgov_conflict_same_topic(memgov, store):
    memgov.propose("Пользователь любит кофе утром каждый день", topic="drink")
    r = memgov.propose("Пользователь любит чай утром каждый день", topic="drink")
    assert r["action"] == "conflict"
    logs = store._conn.execute(
        "SELECT * FROM merge_log WHERE action='conflict'"
    ).fetchall()
    assert len(logs) >= 1


def test_memgov_different_topic_no_conflict(memgov):
    memgov.propose("Любит кофе утром каждый день", topic="drink")
    r = memgov.propose("Любит чай вечером каждый день", topic="sleep")
    assert r["action"] == "inserted"


def test_merge_log_records_all_actions(memgov, store):
    memgov.propose("a b c", topic="t1")
    memgov.propose("a b c", topic="t1")
    memgov.propose("ok", topic="t2")
    actions = [r[0] for r in store._conn.execute(
        "SELECT action FROM merge_log"
    ).fetchall()]
    assert "insert" in actions
    assert "skip_duplicate" in actions
    assert "rejected" not in actions
