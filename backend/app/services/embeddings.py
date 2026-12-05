import hashlib
import math
import re
from typing import Protocol

from app.config import settings

_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for", "from",
    "has", "have", "i", "in", "is", "it", "me", "my", "of", "on", "or", "tell",
    "that", "the", "this", "to", "what", "where", "which", "who", "you", "your",
}

_MODEL_CACHE: dict[str, object] = {}


class EmbeddingProvider(Protocol):
    def embed_chunk(self, text: str) -> list[float]: ...
    def embed_query(self, text: str) -> list[float]: ...


class SentenceTransformerEmbedder:
    """Real local embeddings using sentence-transformers (e.g. BAAI/bge-small-en-v1.5)."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL

    def _get_model(self):
        if self.model_name not in _MODEL_CACHE:
            from sentence_transformers import SentenceTransformer

            _MODEL_CACHE[self.model_name] = SentenceTransformer(self.model_name)
        return _MODEL_CACHE[self.model_name]

    def embed_chunk(self, text: str) -> list[float]:
        model = self._get_model()
        vec = model.encode(text, normalize_embeddings=True)
        return vec.tolist()

    def embed_query(self, text: str) -> list[float]:
        model = self._get_model()
        vec = model.encode(f"{_QUERY_PREFIX}{text}", normalize_embeddings=True)
        return vec.tolist()


class FakeEmbedder:
    """Deterministic unit-vector embedding provider for offline tests and CI."""

    def __init__(self, dimensions: int | None = None):
        self.dimensions = dimensions or settings.EMBEDDING_DIMENSIONS

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        tokens = [
            t
            for t in re.findall(r"[a-z0-9]+", text.lower())
            if t not in _STOP_WORDS and len(t) > 1
        ]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]

    def embed_chunk(self, text: str) -> list[float]:
        return self._embed(text)

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def get_embedding_provider(
    provider: str | None = None,
    model_name: str | None = None,
) -> EmbeddingProvider:
    selected = (provider or settings.EMBEDDINGS_PROVIDER).strip().lower()
    if selected == "fake":
        return FakeEmbedder(dimensions=settings.EMBEDDING_DIMENSIONS)
    if selected in ("sentence-transformers", "bge", "local"):
        return SentenceTransformerEmbedder(model_name=model_name)
    raise ValueError(f"Unknown EMBEDDINGS_PROVIDER: {selected!r}")
