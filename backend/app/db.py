import logging
from typing import Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, IndexModel

from app.config import settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient | None = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(settings.MONGODB_URI)
    return _client


def get_db(client: AsyncIOMotorClient | None = None) -> AsyncIOMotorDatabase:
    c = client or get_client()
    return c[settings.MONGODB_DB]


def get_vector_index_definition() -> dict[str, Any]:
    return {
        "name": "kb_vector_index",
        "type": "vectorSearch",
        "definition": {
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": settings.EMBEDDING_DIMENSIONS,
                    "similarity": "cosine",
                }
            ]
        },
    }


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.slots.create_indexes(
        [
            IndexModel([("doctor_id", ASCENDING), ("start", ASCENDING)], unique=True),
            IndexModel(
                [("department_id", ASCENDING), ("status", ASCENDING), ("start", ASCENDING)]
            ),
        ]
    )
    await db.patients.create_indexes(
        [IndexModel([("phone", ASCENDING)], unique=True)]
    )
    await db.appointments.create_indexes(
        [
            IndexModel(
                [("idempotency_key", ASCENDING)],
                unique=True,
                partialFilterExpression={"idempotency_key": {"$type": "string"}},
            ),
            IndexModel([("patient_id", ASCENDING), ("status", ASCENDING)]),
        ]
    )
    await db.audit_logs.create_indexes(
        [IndexModel([("call_id", ASCENDING), ("timestamp", ASCENDING)])]
    )
    await db.users.create_indexes(
        [IndexModel([("email", ASCENDING)], unique=True)]
    )
    await db.sessions.create_indexes(
        [
            IndexModel([("jti", ASCENDING)], unique=True),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )


async def check_embedding_dimensions(db: AsyncIOMotorDatabase) -> None:
    """Verify stored KB embeddings match the configured EMBEDDING_DIMENSIONS."""
    sample = await db.kb_chunks.find_one({}, {"embedding": 1})
    if not sample or "embedding" not in sample:
        return
    actual = len(sample["embedding"])
    expected = settings.EMBEDDING_DIMENSIONS
    if actual != expected:
        msg = (
            f"KB embedding dimension mismatch: stored={actual}, configured={expected}. "
            "Drop and recreate kb_vector_index in Atlas, then re-run hospital_seed/seed_hospital.py."
        )
        logger.error(msg)
        raise ValueError(msg)
