from typing import Any

from pydantic import BaseModel

from app.config import settings
from app.services.embeddings import EmbeddingProvider, FakeEmbedder, get_embedding_provider


_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for", "from",
    "has", "have", "i", "in", "is", "it", "me", "my", "of", "on", "or", "tell",
    "that", "the", "this", "to", "what", "where", "which", "who", "you", "your",
}


class LocalHashEmbeddingProvider:
    """Deterministic unit-vector embedding provider for local/offline search."""

    def __init__(self, dimensions: int = settings.EMBEDDING_DIMENSIONS):
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        import re
        vec = [0.0] * self.dimensions
        tokens = [
            t for t in re.findall(r"[a-z0-9]+", text.lower())
            if t not in _STOP_WORDS and len(t) > 1
        ]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


def get_embedding_provider(model_name: str | None = None) -> EmbeddingProvider:
    _ = model_name or settings.EMBEDDING_MODEL
    return LocalHashEmbeddingProvider(dimensions=settings.EMBEDDING_DIMENSIONS)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


class KBChunkResult(BaseModel):
    id: str
    title: str
    text: str
    score: float


class KBSearchResult(BaseModel):
    chunks: list[KBChunkResult]
    no_answer: bool


async def search_kb(
    db: Any,
    query: str,
    k: int = 3,
    score_threshold: float | None = None,
    embedder: EmbeddingProvider | None = None,
) -> KBSearchResult:
    threshold = settings.KB_SCORE_THRESHOLD if score_threshold is None else score_threshold
    provider = embedder or get_embedding_provider()
    query_vec = provider.embed_query(query)

    docs: list[dict[str, Any]] = []
    try:
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "kb_vector_index",
                    "path": "embedding",
                    "queryVector": query_vec,
                    "numCandidates": max(k * 10, 20),
                    "limit": k,
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "title": 1,
                    "text": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            },
        ]
        cursor = db.kb_chunks.aggregate(pipeline)
        docs = await cursor.to_list(length=k)
    except Exception:
        # Fallback for local/mock DBs without Atlas $vectorSearch
        cursor = db.kb_chunks.find({})
        all_docs = await cursor.to_list(length=500)
        scored = []
        for d in all_docs:
            score = _cosine_similarity(query_vec, d.get("embedding", []))
            scored.append(
                {
                    "_id": d["_id"],
                    "title": d["title"],
                    "text": d["text"],
                    "score": score,
                }
            )
        scored.sort(key=lambda x: x["score"], reverse=True)
        docs = scored[:k]

    chunks = [
        KBChunkResult(
            id=str(d["_id"]),
            title=d["title"],
            text=d["text"],
            score=float(d.get("score", 0.0)),
        )
        for d in docs
    ]
    if not chunks or chunks[0].score < threshold:
        return KBSearchResult(chunks=[], no_answer=True)
    return KBSearchResult(chunks=chunks, no_answer=False)
