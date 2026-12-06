import tempfile
from pathlib import Path
import numpy as np
import pytest
from unittest.mock import patch
from core.memory.documents import DocumentStore
from core.memory import embeddings as emb_mod


def _fake_embed_passages(texts, model_name=None, batch_size=16):
    return np.random.rand(len(texts), emb_mod.EMBED_DIM).astype(np.float32)


def _fake_embed_query(text, model_name=None):
    return np.random.rand(emb_mod.EMBED_DIM).astype(np.float32)


@pytest.fixture
def store():
    tmp = Path(tempfile.mkdtemp())
    s = DocumentStore(db_path=tmp / "docs.db")
    yield s
    s.close()


def test_add_document_indexes_embeddings(store):
    with patch("core.memory.documents.embed_passages", _fake_embed_passages):
        store.add_document("t", "/t.pdf", "full", ["chunk 1", "chunk 2"])
    cur = store._conn.cursor()
    cur.execute("SELECT COUNT(*) FROM document_chunks WHERE embedding IS NOT NULL")
    count = cur.fetchone()[0]
    assert count == 2


def test_search_returns_rrf_score(store):
    with patch("core.memory.documents.embed_passages", _fake_embed_passages), \
         patch("core.memory.documents.embed_query", _fake_embed_query):
        store.add_document("t", "/t.pdf", "full", ["Python GIL блокировка", "Другое"])
        results = store.search_chunks("GIL")
    assert len(results) >= 1
    assert "rrf_score" in results[0]


def test_search_doc_id_filter(store):
    with patch("core.memory.documents.embed_passages", _fake_embed_passages), \
         patch("core.memory.documents.embed_query", _fake_embed_query):
        id1 = store.add_document("a", "/a.pdf", "t", ["python text", "more python"])
        id2 = store.add_document("b", "/b.pdf", "t", ["python other"])
        results = store.search_chunks("python", doc_id=id2)
    assert all(r["document_id"] == id2 for r in results)


def test_search_empty_query(store):
    with patch("core.memory.documents.embed_passages", _fake_embed_passages):
        store.add_document("t", "/t.pdf", "f", ["text"])
    assert store.search_chunks("") == []
