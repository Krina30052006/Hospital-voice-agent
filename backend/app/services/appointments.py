import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel

from app.services.auth import InvalidTokenError, validate_session_token
from app.services.availability import find_nearest_alternatives


class AppointmentResult(BaseModel):
    success: bool
    appointment: dict[str, Any] | None = None
    appointments: list[dict[str, Any]] | None = None
    alternatives: list[dict[str, Any]] | None = None
    readback_verified: bool = False
    error_code: str | None = None
    message: str | None = None


async def _audit(db: Any, call_id: str, tool: str, inp: dict[str, Any], res: dict[str, Any]) -> None:
    await db.audit_logs.insert_one(
        {
            "call_id": call_id,
            "tool": tool,
            "input": inp,
            "result": res,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


def _check_token(token: str | None, expected_patient_id: str | None = None) -> tuple[str | None, AppointmentResult | None]:
    try:
        token_patient_id = validate_session_token(token)
    except InvalidTokenError:
        return None, AppointmentResult(
            success=False, error_code="INVALID_TOKEN", message="Invalid or expired session token."
        )
    if expected_patient_id and token_patient_id != expected_patient_id:
        return None, AppointmentResult(
            success=False, error_code="NOT_OWNER", message="Token does not match patient."
        )
    return token_patient_id, None


async def _enrich_appointment(db: Any, appt: dict[str, Any]) -> dict[str, Any]:
    doc = await db.doctors.find_one({"_id": appt.get("doctor_id")})
    dept = await db.departments.find_one({"_id": doc["department_id"]}) if doc else None
    slot = await db.slots.find_one({"_id": appt.get("slot_id")})
    start_iso = slot["start"] if slot else appt.get("start", "")
    return {
        "id": appt["_id"],
        "patient_id": appt["patient_id"],
        "doctor": doc["name"] if doc else appt.get("doctor_id"),
        "department": dept["name"] if dept else "",
        "start": start_iso,
        "status": appt["status"],
    }


async def book(
    db: Any,
    patient_id: str,
    slot_id: str,
    service_id: str,
    idempotency_key: str,
    token: str | None,
    call_id: str = "system",
) -> AppointmentResult:
    _, err_res = _check_token(token, patient_id)
    if err_res:
        return err_res

    existing = await db.appointments.find_one({"idempotency_key": idempotency_key})
    if existing:
        enriched = await _enrich_appointment(db, existing)
        return AppointmentResult(success=True, appointment=enriched, readback_verified=True)

    claim = await db.slots.update_one(
        {"_id": slot_id, "status": "available"},
        {"$set": {"status": "booked"}},
    )
    if getattr(claim, "modified_count", 0) != 1:
        alts = await find_nearest_alternatives(db, slot_id, limit=3)
        return AppointmentResult(
            success=False,
            error_code="SLOT_UNAVAILABLE",
            message="The requested slot is no longer available.",
            alternatives=[a.model_dump(by_alias=True) for a in alts],
        )

    slot = await db.slots.find_one({"_id": slot_id})
    appt_id = f"appt_{uuid.uuid4().hex[:10]}"
    appt_doc = {
        "_id": appt_id,
        "patient_id": patient_id,
        "doctor_id": slot["doctor_id"] if slot else None,
        "slot_id": slot_id,
        "service_id": service_id,
        "status": "confirmed",
        "idempotency_key": idempotency_key,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        await db.appointments.insert_one(appt_doc)
    except Exception:
        await db.slots.update_one({"_id": slot_id}, {"$set": {"status": "available", "appointment_id": None}})
        return AppointmentResult(
            success=False,
            error_code="INTERNAL_ERROR",
            message="Failed to save appointment; slot released.",
        )

    await db.slots.update_one({"_id": slot_id}, {"$set": {"appointment_id": appt_id}})
    readback = await db.appointments.find_one({"_id": appt_id})
    if not readback:
        await db.slots.update_one({"_id": slot_id}, {"$set": {"status": "available", "appointment_id": None}})
        return AppointmentResult(
            success=False,
            error_code="INTERNAL_ERROR",
            message="Appointment read-back failed.",
        )

    await _audit(db, call_id, "book_appointment", {"patient_id": patient_id, "slot_id": slot_id}, {"appointment_id": appt_id})
    enriched = await _enrich_appointment(db, readback)
    return AppointmentResult(success=True, appointment=enriched, readback_verified=True)


async def reschedule(
    db: Any,
    appointment_id: str,
    new_slot_id: str,
    confirmed: bool,
    idempotency_key: str,
    token: str | None,
    call_id: str = "system",
) -> AppointmentResult:
    if not confirmed:
        return AppointmentResult(
            success=False, error_code="NOT_CONFIRMED", message="Explicit confirmation is required."
        )

    token_patient_id, err_res = _check_token(token)
    if err_res:
        return err_res

    appt = await db.appointments.find_one({"_id": appointment_id})
    if not appt:
        return AppointmentResult(success=False, error_code="NOT_FOUND", message="Appointment not found.")
    if appt["patient_id"] != token_patient_id:
        return AppointmentResult(success=False, error_code="NOT_OWNER", message="You do not own this appointment.")

    old_slot_id = appt["slot_id"]
    claim = await db.slots.update_one(
        {"_id": new_slot_id, "status": "available"},
        {"$set": {"status": "booked", "appointment_id": appointment_id}},
    )
    if getattr(claim, "modified_count", 0) != 1:
        alts = await find_nearest_alternatives(db, new_slot_id, limit=3)
        return AppointmentResult(
            success=False,
            error_code="SLOT_UNAVAILABLE",
            message="The new slot is not available.",
            alternatives=[a.model_dump(by_alias=True) for a in alts],
        )

    try:
        new_slot = await db.slots.find_one({"_id": new_slot_id})
        await db.appointments.update_one(
            {"_id": appointment_id},
            {
                "$set": {
                    "slot_id": new_slot_id,
                    "doctor_id": new_slot["doctor_id"] if new_slot else appt["doctor_id"],
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            },
        )
        await db.slots.update_one(
            {"_id": old_slot_id},
            {"$set": {"status": "available", "appointment_id": None}},
        )
    except Exception:
        await db.slots.update_one(
            {"_id": new_slot_id},
            {"$set": {"status": "available", "appointment_id": None}},
        )
        return AppointmentResult(
            success=False, error_code="INTERNAL_ERROR", message="Failed to reschedule appointment."
        )

    readback = await db.appointments.find_one({"_id": appointment_id})
    await _audit(
        db,
        call_id,
        "reschedule_appointment",
        {"appointment_id": appointment_id, "new_slot_id": new_slot_id},
        {"success": True},
    )
    enriched = await _enrich_appointment(db, readback)
    return AppointmentResult(success=True, appointment=enriched, readback_verified=True)


async def cancel(
    db: Any,
    appointment_id: str,
    confirmed: bool,
    token: str | None = None,
    call_id: str = "system",
    patient_id: str | None = None,
) -> AppointmentResult:
    if not confirmed:
        return AppointmentResult(
            success=False, error_code="NOT_CONFIRMED", message="Explicit confirmation is required."
        )

    if patient_id is not None:
        token_patient_id = patient_id
    else:
        token_patient_id, err_res = _check_token(token)
        if err_res:
            return err_res

    appt = await db.appointments.find_one({"_id": appointment_id})
    if not appt:
        return AppointmentResult(success=False, error_code="NOT_FOUND", message="Appointment not found.")
    if appt["patient_id"] != token_patient_id:
        return AppointmentResult(success=False, error_code="NOT_OWNER", message="You do not own this appointment.")

    await db.appointments.update_one(
        {"_id": appointment_id},
        {"$set": {"status": "cancelled", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    await db.slots.update_one(
        {"_id": appt["slot_id"]},
        {"$set": {"status": "available", "appointment_id": None}},
    )
    readback = await db.appointments.find_one({"_id": appointment_id})
    await _audit(db, call_id, "cancel_appointment", {"appointment_id": appointment_id}, {"status": "cancelled"})
    enriched = await _enrich_appointment(db, readback)
    return AppointmentResult(success=True, appointment=enriched, readback_verified=True)


async def get_my_appointments(
    db: Any,
    patient_id: str,
    token: str | None,
) -> AppointmentResult:
    _, err_res = _check_token(token, patient_id)
    if err_res:
        return err_res

    cursor = db.appointments.find({"patient_id": patient_id, "status": "confirmed"})
    docs = await cursor.to_list(length=50)
    items: list[dict[str, Any]] = []
    for appt in docs:
        enriched = await _enrich_appointment(db, appt)
        start_str = enriched.get("start", "")
        date_part, time_part = (start_str.split("T", 1) + [""])[:2]
        items.append(
            {
                "id": enriched["id"],
                "date": date_part,
                "time": time_part[:5],
                "doctor": enriched["doctor"],
                "department": enriched["department"],
            }
        )
    return AppointmentResult(success=True, appointments=items, readback_verified=True)
