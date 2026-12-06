import numpy as np
import pytest
from unittest.mock import MagicMock, patch
from core.memory.embeddings import (
    vec_to_blob, blob_to_vec, _normalize, embed_passages, embed_query, EMBED_DIM,
)


def test_vec_to_blob_roundtrip():
    vec = np.array([1.0, 2.0, 3.0], dtype=np.float32)
    blob = vec_to_blob(vec)
    restored = blob_to_vec(blob)
    assert np.allclose(vec, restored)


def test_normalize_zero_vector():
    vec = np.zeros((1, 3), dtype=np.float32)
    result = _normalize(vec)
    assert np.allclose(result, vec)


def test_normalize_unit_vector():
    vec = np.array([[3.0, 4.0]], dtype=np.float32)
    result = _normalize(vec)
    assert np.allclose(np.linalg.norm(result), 1.0)


def test_embed_passages_empty():
    result = embed_passages([])
    assert result.shape == (0, EMBED_DIM)


def test_embed_passages_mocked():
    fake_model = MagicMock()
    fake_model.encode.return_value = np.random.rand(2, EMBED_DIM).astype(np.float32)
    with patch("core.memory.embeddings._model", fake_model), \
         patch("core.memory.embeddings._model_name", "fake"):
        with patch("core.memory.embeddings._get_model", return_value=fake_model):
            result = embed_passages(["text one", "text two"])
            assert result.shape == (2, EMBED_DIM)
            # проверяем префикс "passage:"
            args = fake_model.encode.call_args[0][0]
            assert all(t.startswith("passage:") for t in args)


def test_embed_query_mocked():
    fake_model = MagicMock()
    fake_model.encode.return_value = np.random.rand(1, EMBED_DIM).astype(np.float32)
    with patch("core.memory.embeddings._get_model", return_value=fake_model):
        result = embed_query("test query")
        assert result.shape == (EMBED_DIM,)
        args = fake_model.encode.call_args[0][0]
        assert args[0].startswith("query:")
