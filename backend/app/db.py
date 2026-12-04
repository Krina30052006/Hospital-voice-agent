from typing import Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, IndexModel

from app.config import settings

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
