import tempfile
from pathlib import Path
import pytest
from core.memory.documents import DocumentStore
from core.memory.memgov import MemGov
from core.memory.extract import extract_from_document


class FakeCloud:
    def __init__(self, response):
        self.response = response
        self.calls = 0
    def chat(self, messages, tier=1, max_tokens=2000, temperature=0.0):
        self.calls += 1
        return self.response


@pytest.fixture
def setup():
    tmp = Path(tempfile.mkdtemp())
    store = DocumentStore(db_path=tmp / "docs.db")
    memstore = __import__("core.memory.store", fromlist=["MemoryStore"]).MemoryStore(
        db_path=tmp / "mem.db"
    )
    memgov = MemGov(memstore)
    doc_id = store.add_document(
        "book", "/p.pdf", "Full text",
        ["Python GIL ограничивает параллелизм", "Списки изменяемы"],
        file_type="pdf",
    )
    yield store, memstore, memgov, doc_id
    store.close()
    memstore.close()


def test_extract_basic(setup):
    store, memstore, memgov, doc_id = setup
    cloud = FakeCloud('{"facts": [{"text": "GIL ограничивает параллелизм в CPython", "topic": "python"}]}')
    r = extract_from_document(cloud, store, memgov, doc_id, "GIL")
    assert r["extracted"] == 1
    assert r["inserted"] == 1
    assert len(memstore.all_facts()) == 1


def test_extract_doc_not_found(setup):
    store, _, memgov, _ = setup
    cloud = FakeCloud('{"facts": []}')
    r = extract_from_document(cloud, store, memgov, 99999, "anything")
    assert "error" in r


def test_extract_malformed_json(setup):
    store, _, memgov, doc_id = setup
    cloud = FakeCloud("not json")
    r = extract_from_document(cloud, store, memgov, doc_id, "GIL")
    assert "error" in r
