from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict

from app.deps import get_database, require_role
from app.schemas import ok
from app.services.accounts import hash_password, validate_password, verify_password
from app.services.appointments import (
    cancel as cancel_appointment,
    reschedule as reschedule_appointment,
)

router = APIRouter(prefix="/me", tags=["me"], dependencies=[Depends(require_role("patient"))])


class UpdateProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str
    new_password: str


class RescheduleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_slot_id: str
    idempotency_key: str | None = None


class CancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: str | None = None


def _mask_phone(phone: str) -> str:
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) <= 4:
        return "•" * len(digits)
    return f"{digits[:2]}{'•' * (len(digits) - 4)}{digits[-2:]}"


@router.get("/profile")
async def get_profile(user=Depends(require_role("patient"))):
    return ok(
        {
            "id": user["_id"],
            "name": user["name"],
            "email": user["email"],
            "phone_masked": _mask_phone(user.get("phone", "")),
        }
    )


@router.patch("/profile")
async def update_profile(body: UpdateProfileRequest, user=Depends(require_role("patient")), db=Depends(get_database)):
    clean_name = body.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail={"code": "INVALID_NAME", "message": "Name cannot be empty."})
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"name": clean_name}})
    return ok({"name": clean_name})


@router.post("/change-password")
async def change_password(body: ChangePasswordRequest, user=Depends(require_role("patient")), db=Depends(get_database)):
    if not verify_password(user["password_hash"], body.current_password):
        raise HTTPException(status_code=400, detail={"code": "INVALID_PASSWORD", "message": "Current password is incorrect."})
    try:
        validate_password(body.new_password, user["email"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"code": "WEAK_PASSWORD", "message": str(exc)})
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": hash_password(body.new_password)}})
    # Revoke all other active sessions for this user
    current_jti = user.get("_jti")
    await db.sessions.update_many(
        {"user_id": user["_id"], "jti": {"$ne": current_jti}},
        {"$set": {"revoked": True}},
    )
    return ok({"changed": True})


@router.get("/appointments")
async def list_my_appointments(
    status_filter: Literal["upcoming", "past", "cancelled"] = Query(default="upcoming", alias="status"),
    user=Depends(require_role("patient")),
    db=Depends(get_database),
):
    patient_id = user.get("patient_id")
    if not patient_id:
        return ok({"appointments": []})
    now_iso = datetime.now(timezone.utc).isoformat()
    docs = await db.appointments.find({"patient_id": patient_id}).to_list(length=100)
    out = []
    for a in docs:
        st = a.get("status", "confirmed")
        start = str(a.get("start", ""))
        if status_filter == "cancelled" and st != "cancelled":
            continue
        if status_filter == "upcoming" and (st == "cancelled" or start < now_iso):
            continue
        if status_filter == "past" and (st == "cancelled" or start >= now_iso):
            continue
        out.append(
            {
                "id": str(a["_id"]),
                "doctor": a.get("doctor_name", a.get("doctor_id", "")),
                "department": a.get("department_name", a.get("department_id", "")),
                "start": start,
                "status": st,
            }
        )
    return ok({"appointments": out})


@router.post("/appointments/{appointment_id}/cancel")
async def cancel_my_appointment(
    appointment_id: str,
    body: CancelRequest,
    user=Depends(require_role("patient")),
    db=Depends(get_database),
):
    patient_id = user.get("patient_id")
    appt = await db.appointments.find_one({"_id": appointment_id, "patient_id": patient_id})
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    res = await cancel_appointment(
        db,
        appointment_id=appointment_id,
        patient_id=patient_id,
        confirmed=True,
        idempotency_key=body.idempotency_key,
    )
    return ok(res)


@router.post("/appointments/{appointment_id}/reschedule")
async def reschedule_my_appointment(
    appointment_id: str,
    body: RescheduleRequest,
    user=Depends(require_role("patient")),
    db=Depends(get_database),
):
    patient_id = user.get("patient_id")
    appt = await db.appointments.find_one({"_id": appointment_id, "patient_id": patient_id})
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    res = await reschedule_appointment(
        db,
        appointment_id=appointment_id,
        patient_id=patient_id,
        new_slot_id=body.new_slot_id,
        confirmed=True,
        idempotency_key=body.idempotency_key,
    )
    return ok(res)


@router.get("/calls")
async def list_my_calls(user=Depends(require_role("patient")), db=Depends(get_database)):
    patient_id = user.get("patient_id")
    if not patient_id:
        return ok({"calls": []})
    docs = await db.call_logs.find({"patient_id": patient_id}).to_list(length=50)
    calls = [
        {
            "call_id": d.get("call_id", str(d.get("_id", ""))),
            "started_at": d.get("started_at"),
            "duration_seconds": d.get("duration_seconds", 0),
            "intent": d.get("intent", "unknown"),
            "outcome": d.get("outcome", "unknown"),
            "summary": d.get("summary", ""),
        }
        for d in docs
    ]
    return ok({"calls": calls})


@router.get("/calls/{call_id}")
async def get_my_call_detail(call_id: str, user=Depends(require_role("patient")), db=Depends(get_database)):
    patient_id = user.get("patient_id")
    doc = await db.call_logs.find_one({"call_id": call_id, "patient_id": patient_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "NOT_FOUND", "message": "Call not found."})
    return ok(
        {
            "call_id": doc.get("call_id"),
            "started_at": doc.get("started_at"),
            "intent": doc.get("intent", "unknown"),
            "outcome": doc.get("outcome", "unknown"),
            "summary": doc.get("summary", ""),
            "turns": [
                {"turn": t.get("turn"), "transcript": t.get("transcript", "")}
                for t in doc.get("turns", [])
            ],
        }
    )


@router.delete("")
async def delete_my_account(user=Depends(require_role("patient")), db=Depends(get_database)):
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"status": "disabled", "deletion_requested_at": datetime.now(timezone.utc)}},
    )
    await db.sessions.update_many({"user_id": user["_id"]}, {"$set": {"revoked": True}})
    return ok({"deleted": True})
