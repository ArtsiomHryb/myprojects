import tempfile
from pathlib import Path
import pytest
from core.memory.documents import DocumentStore


@pytest.fixture
def store():
    tmp = Path(tempfile.mkdtemp())
    s = DocumentStore(db_path=tmp / "docs.db")
    yield s
    s.close()


def test_add_document(store):
    doc_id = store.add_document("book1", "/path/book1.pdf", "Full text here", ["chunk1", "chunk2"])
    assert doc_id > 0
    docs = store.list_documents()
    assert len(docs) == 1
    assert docs[0]["title"] == "book1"


def test_add_duplicate_path(store):
    id1 = store.add_document("book1", "/path/book1.pdf", "text", ["c1"])
    id2 = store.add_document("book1", "/path/book1.pdf", "text", ["c1"])
    assert id1 == id2
    assert len(store.list_documents()) == 1


def test_search_chunks(store):
    store.add_document("python_guide", "/p/pg.pdf", "...",
                       ["Python это язык программирования",
                        "Списки в Python изменяемы",
                        "Коты любят рыбу"])
    results = store.search_chunks("Python списки")
    assert len(results) >= 1
    assert any("Python" in r["text"] for r in results)


def test_search_empty_query(store):
    store.add_document("b", "/b.pdf", "...", ["some text"])
    assert store.search_chunks("") == []
    assert store.search_chunks("и я он") == []


def test_get_document(store):
    doc_id = store.add_document("title", "/p.pdf", "full", ["c1"])
    doc = store.get_document(doc_id)
    assert doc["title"] == "title"
    assert doc["full_text"] == "full"


def test_delete_document(store):
    doc_id = store.add_document("t", "/p.pdf", "x", ["c1"])
    store.delete_document(doc_id)
    assert store.get_document(doc_id) is None
    assert len(store.list_documents()) == 0
