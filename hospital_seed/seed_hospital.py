import asyncio
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

# Allow running directly as `python hospital_seed/seed_hospital.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.db import ensure_indexes, get_db  # noqa: E402
from app.services.embeddings import get_embedding_provider  # noqa: E402

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "hospital_data.json"


def hash_dob(dob: str) -> str:
    """Hash a YYYY-MM-DD date of birth so raw DOB is never stored."""
    return hashlib.sha256(f"sunrise:{dob.strip()}".encode("utf-8")).hexdigest()


def embed_text(text: str, dimensions: int = settings.EMBEDDING_DIMENSIONS) -> list[float]:
    """Deterministic unit-vector embedding fallback for local/offline seeding."""
    vec = [0.0] * dimensions
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def generate_slots_for_doctor(
    doctor: dict[str, Any],
    days: int = 14,
    tz_name: str = "Asia/Kolkata",
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    tz = ZoneInfo(tz_name)
    base_now = (now or datetime.now(tz)).astimezone(tz)
    start_date = base_now.date() + timedelta(days=1)

    schedule = doctor["schedule"]
    allowed_days = set(schedule["days"])
    start_hour = int(schedule["start_hour"])
    end_hour = int(schedule["end_hour"])
    slot_minutes = int(doctor["slot_minutes"])

    slots: list[dict[str, Any]] = []
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        if day.weekday() not in allowed_days:
            continue
        cursor = datetime(day.year, day.month, day.day, start_hour, 0, tzinfo=tz)
        end_dt = datetime(day.year, day.month, day.day, end_hour, 0, tzinfo=tz)
        while cursor + timedelta(minutes=slot_minutes) <= end_dt:
            slot_end = cursor + timedelta(minutes=slot_minutes)
            slot_id = f"slot_{doctor['_id']}_{cursor.strftime('%Y%m%d_%H%M')}"
            slots.append(
                {
                    "_id": slot_id,
                    "doctor_id": doctor["_id"],
                    "department_id": doctor["department_id"],
                    "start": cursor.isoformat(),
                    "end": slot_end.isoformat(),
                    "status": "available",
                    "appointment_id": None,
                }
            )
            cursor = slot_end
    return slots


async def seed_database(
    db: Any,
    data_path: Path = DEFAULT_DATA_PATH,
    now: datetime | None = None,
) -> dict[str, int]:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    tz_name = data["hospital"].get("timezone", "Asia/Kolkata")

    await db.hospital.update_one(
        {"_id": data["hospital"]["_id"]},
        {"$set": data["hospital"]},
        upsert=True,
    )

    for dept in data["departments"]:
        await db.departments.update_one(
            {"_id": dept["_id"]}, {"$set": dept}, upsert=True
        )

    for doc in data["doctors"]:
        await db.doctors.update_one(
            {"_id": doc["_id"]}, {"$set": doc}, upsert=True
        )

    for svc in data["services"]:
        await db.services.update_one(
            {"_id": svc["_id"]}, {"$set": svc}, upsert=True
        )

    for pat in data["patients"]:
        patient_doc = {
            "_id": pat["_id"],
            "name": pat["name"],
            "phone": pat["phone"],
            "dob_hash": hash_dob(pat["dob"]),
        }
        await db.patients.update_one(
            {"phone": pat["phone"]}, {"$set": patient_doc}, upsert=True
        )

    slot_count = 0
    for doc in data["doctors"]:
        for slot in generate_slots_for_doctor(doc, days=14, tz_name=tz_name, now=now):
            await db.slots.update_one(
                {"doctor_id": slot["doctor_id"], "start": slot["start"]},
                {"$setOnInsert": slot},
                upsert=True,
            )
            slot_count += 1

    embedder = get_embedding_provider()
    for chunk in data["kb_chunks"]:
        chunk_doc = {
            "_id": chunk["_id"],
            "title": chunk["title"],
            "text": chunk["text"],
            "embedding": embedder.embed_chunk(f"{chunk['title']} {chunk['text']}"),
        }
        await db.kb_chunks.update_one(
            {"_id": chunk["_id"]}, {"$set": chunk_doc}, upsert=True
        )

    return {
        "departments": len(data["departments"]),
        "doctors": len(data["doctors"]),
        "services": len(data["services"]),
        "patients": len(data["patients"]),
        "slots_generated": slot_count,
        "kb_chunks": len(data["kb_chunks"]),
    }


async def main() -> None:
    db = get_db()
    await ensure_indexes(db)
    counts = await seed_database(db)
    print(f"Seeded successfully: {counts}")


if __name__ == "__main__":
    asyncio.run(main())
