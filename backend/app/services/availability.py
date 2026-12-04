from datetime import datetime
from typing import Any

from app.services.catalog import Slot


class EmergencyNotBookableError(ValueError):
    """Raised when attempting to list or book Emergency slots."""


async def _ensure_bookable_department(db: Any, department_id: str) -> None:
    dept = await db.departments.find_one({"_id": department_id})
    if dept and not dept.get("bookable", True):
        raise EmergencyNotBookableError("Emergency department is walk-in only and not bookable.")


async def check_availability(
    db: Any,
    department_id: str,
    doctor_id: str | None = None,
    date: str | None = None,
    limit: int = 3,
) -> list[Slot]:
    await _ensure_bookable_department(db, department_id)

    query: dict[str, Any] = {
        "department_id": department_id,
        "status": "available",
    }
    if doctor_id:
        query["doctor_id"] = doctor_id
    if date:
        query["start"] = {"$regex": f"^{date}"}

    cursor = db.slots.find(query).sort("start", 1).limit(limit)
    docs = await cursor.to_list(length=limit)
    return [Slot.model_validate(d) for d in docs]


async def find_nearest_alternatives(
    db: Any,
    slot_id: str,
    limit: int = 3,
) -> list[Slot]:
    taken = await db.slots.find_one({"_id": slot_id})
    if not taken:
        return []

    await _ensure_bookable_department(db, taken["department_id"])

    query: dict[str, Any] = {
        "department_id": taken["department_id"],
        "status": "available",
        "_id": {"$ne": slot_id},
    }
    if taken.get("doctor_id"):
        query["doctor_id"] = taken["doctor_id"]

    cursor = db.slots.find(query).sort("start", 1)
    docs = await cursor.to_list(length=100)

    taken_dt = datetime.fromisoformat(taken["start"])
    docs.sort(key=lambda d: abs((datetime.fromisoformat(d["start"]) - taken_dt).total_seconds()))
    return [Slot.model_validate(d) for d in docs[:limit]]
