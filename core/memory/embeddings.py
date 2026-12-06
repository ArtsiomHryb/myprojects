import logging
import os
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv(
    "EMBED_MODEL", "intfloat/multilingual-e5-small"
)
EMBED_DIM = 384

_model = None
_model_name = None


def _get_model(model_name: Optional[str] = None):
    global _model, _model_name
    name = model_name or DEFAULT_MODEL
    if _model is not None and _model_name == name:
        return _model
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        raise ValueError(
            "sentence-transformers не установлен: pip install sentence-transformers"
        )
    logger.info(f"Загрузка embedder: {name}")
    _model = SentenceTransformer(name, device="cpu")
    _model_name = name
    dim = _model.get_embedding_dimension() if hasattr(_model, 'get_embedding_dimension') else _model.get_sentence_embedding_dimension()
    logger.info(f"Embedder загружен (dim={dim})")
    return _model


def _normalize(vec: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(vec, axis=-1, keepdims=True)
    n = np.where(n == 0, 1, n)
    return vec / n


def embed_passages(texts: list, model_name: Optional[str] = None,
                   batch_size: int = 16) -> np.ndarray:
    """Для индексации документов. Префикс 'passage:' — требование e5."""
    if not texts:
        return np.zeros((0, EMBED_DIM), dtype=np.float32)
    model = _get_model(model_name)
    prefixed = [f"passage: {t}" for t in texts]
    vectors = model.encode(
        prefixed,
        batch_size=batch_size,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=False,
    )
    return _normalize(vectors.astype(np.float32))


def embed_query(text: str, model_name: Optional[str] = None) -> np.ndarray:
    """Для поискового запроса. Префикс 'query:' — требование e5."""
    if not text:
        return np.zeros(EMBED_DIM, dtype=np.float32)
    model = _get_model(model_name)
    vec = model.encode(
        [f"query: {text}"],
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=False,
    )[0]
    return _normalize(vec.astype(np.float32))


def vec_to_blob(vec: np.ndarray) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def blob_to_vec(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)
