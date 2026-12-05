import uuid
from datetime import datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict

from app.deps import get_database, require_role
from app.schemas import ok
from app.services.accounts import hash_password, validate_password, verify_password
from app.services.appointments import cancel as cancel_appointment
from app.services.embeddings import get_embedding_provider

_IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_role("admin"))])


def _now_ist() -> datetime:
    return datetime.now(_IST)


def _mask_phone(phone: str) -> str:
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) <= 4:
        return "•" * len(digits)
    return f"{digits[:2]}{'•' * (len(digits) - 4)}{digits[-2:]}"


async def _audit(db: Any, actor_id: str, action: str, target: str, summary: dict[str, Any]) -> None:
    await db.audit_logs.insert_one(
        {
            "call_id": "admin",
            "actor_user_id": actor_id,
            "action": action,
            "target": target,
            "summary": summary,
            "timestamp": _now_ist().isoformat(),
        }
    )


class AdminCancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str


class DoctorCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    department_id: str
    slot_minutes: int = 15


class SlotPatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["available", "blocked"]


class KBChunkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str
    text: str


class UserStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["active", "locked", "disabled"]


class CreateAdminRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    email: str
    password: str
    admin_password: str


@router.get("/appointments")
async def admin_list_appointments(
    department_id: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, le=200),
    db=Depends(get_database),
):
    query: dict[str, Any] = {}
    if department_id:
        query["department_id"] = department_id
    if status_filter:
        query["status"] = status_filter
    docs = await db.appointments.find(query).to_list(length=limit)
    return ok({"appointments": [{**d, "_id": str(d["_id"])} for d in docs]})


@router.post("/appointments/{appointment_id}/cancel")
async def admin_cancel_appointment(
    appointment_id: str,
    body: AdminCancelRequest,
    admin=Depends(require_role("admin")),
    db=Depends(get_database),
):
    if not body.reason.strip():
        raise HTTPException(status_code=400, detail={"code": "REASON_REQUIRED", "message": "Cancellation reason is required."})
    appt = await db.appointments.find_one({"_id": appointment_id})
    if not appt:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    res = await cancel_appointment(
        db,
        appointment_id=appointment_id,
        patient_id=appt["patient_id"],
        confirmed=True,
    )
    await _audit(db, admin["_id"], "admin_cancel_appointment", appointment_id, {"reason": body.reason.strip()})
    return ok(res)


@router.get("/patients")
async def admin_list_patients(limit: int = Query(default=50, le=200), db=Depends(get_database)):
    docs = await db.patients.find({}).to_list(length=limit)
    return ok(
        {
            "patients": [
                {"id": str(p["_id"]), "name": p.get("name", ""), "phone_masked": _mask_phone(p.get("phone", ""))}
                for p in docs
            ]
        }
    )


@router.get("/patients/{patient_id}")
async def admin_get_patient(patient_id: str, db=Depends(get_database)):
    p = await db.patients.find_one({"_id": patient_id})
    if not p:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient not found."})
    appts = await db.appointments.find({"patient_id": patient_id}).to_list(length=50)
    calls = await db.call_logs.find({"patient_id": patient_id}).to_list(length=50)
    return ok(
        {
            "patient": {"id": str(p["_id"]), "name": p.get("name", ""), "phone_masked": _mask_phone(p.get("phone", ""))},
            "appointments": [{**a, "_id": str(a["_id"])} for a in appts],
            "calls": [{**c, "_id": str(c.get("_id", ""))} for c in calls],
        }
    )


@router.post("/patients/{patient_id}/reveal-phone")
async def admin_reveal_phone(patient_id: str, admin=Depends(require_role("admin")), db=Depends(get_database)):
    p = await db.patients.find_one({"_id": patient_id})
    if not p:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient not found."})
    await _audit(db, admin["_id"], "reveal_phone", patient_id, {"patient_id": patient_id})
    return ok({"phone": p.get("phone", "")})


@router.get("/departments")
async def admin_list_departments(db=Depends(get_database)):
    docs = await db.departments.find({}).to_list(length=50)
    return ok({"departments": docs})


@router.get("/doctors")
async def admin_list_doctors(db=Depends(get_database)):
    docs = await db.doctors.find({}).to_list(length=100)
    return ok({"doctors": docs})


@router.post("/doctors")
async def admin_create_doctor(body: DoctorCreateRequest, admin=Depends(require_role("admin")), db=Depends(get_database)):
    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    doc = {"_id": doc_id, "name": body.name.strip(), "department_id": body.department_id, "slot_minutes": body.slot_minutes}
    await db.doctors.insert_one(doc)
    await _audit(db, admin["_id"], "create_doctor", doc_id, {"name": doc["name"]})
    return ok({"doctor": doc})


@router.patch("/slots/{slot_id}")
async def admin_patch_slot(slot_id: str, body: SlotPatchRequest, admin=Depends(require_role("admin")), db=Depends(get_database)):
    slot = await db.slots.find_one({"_id": slot_id})
    if not slot:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Slot not found."})
    if slot.get("status") == "booked" and body.status == "blocked":
        raise HTTPException(status_code=409, detail={"code": "SLOT_BOOKED", "message": "Cannot block a booked slot."})
    await db.slots.update_one({"_id": slot_id}, {"$set": {"status": body.status}})
    await _audit(db, admin["_id"], "patch_slot", slot_id, {"status": body.status})
    return ok({"slot_id": slot_id, "status": body.status})


@router.get("/kb")
async def admin_list_kb(db=Depends(get_database)):
    docs = await db.kb_chunks.find({}, {"embedding": 0}).to_list(length=200)
    return ok({"chunks": docs})


@router.post("/kb")
async def admin_create_kb(body: KBChunkRequest, admin=Depends(require_role("admin")), db=Depends(get_database)):
    chunk_id = f"kb_{uuid.uuid4().hex[:8]}"
    emb = get_embedding_provider().embed_chunk(f"{body.title} {body.text}")
    doc = {"_id": chunk_id, "title": body.title.strip(), "text": body.text.strip(), "embedding": emb, "updated_at": _now_ist().isoformat()}
    await db.kb_chunks.insert_one(doc)
    await _audit(db, admin["_id"], "create_kb", chunk_id, {"title": doc["title"]})
    return ok({"id": chunk_id, "title": doc["title"]})


@router.patch("/kb/{chunk_id}")
async def admin_update_kb(chunk_id: str, body: KBChunkRequest, admin=Depends(require_role("admin")), db=Depends(get_database)):
    emb = get_embedding_provider().embed_chunk(f"{body.title} {body.text}")
    await db.kb_chunks.update_one(
        {"_id": chunk_id},
        {"$set": {"title": body.title.strip(), "text": body.text.strip(), "embedding": emb, "updated_at": _now_ist().isoformat()}},
    )
    await _audit(db, admin["_id"], "update_kb", chunk_id, {"title": body.title.strip()})
    return ok({"id": chunk_id})


@router.delete("/kb/{chunk_id}")
async def admin_delete_kb(chunk_id: str, admin=Depends(require_role("admin")), db=Depends(get_database)):
    await db.kb_chunks.delete_one({"_id": chunk_id})
    await _audit(db, admin["_id"], "delete_kb", chunk_id, {})
    return ok({"deleted": True})


@router.get("/users")
async def admin_list_users(limit: int = Query(default=50, le=200), db=Depends(get_database)):
    docs = await db.users.find({}, {"password_hash": 0}).to_list(length=limit)
    return ok({"users": docs})


@router.patch("/users/{user_id}")
async def admin_patch_user(user_id: str, body: UserStatusRequest, admin=Depends(require_role("admin")), db=Depends(get_database)):
    await db.users.update_one({"_id": user_id}, {"$set": {"status": body.status}})
    await _audit(db, admin["_id"], "patch_user_status", user_id, {"status": body.status})
    return ok({"user_id": user_id, "status": body.status})


@router.post("/users")
async def admin_create_admin(body: CreateAdminRequest, admin=Depends(require_role("admin")), db=Depends(get_database)):
    if not verify_password(admin["password_hash"], body.admin_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"code": "INVALID_PASSWORD", "message": "Admin password incorrect."})
    clean_email = body.email.strip().lower()
    validate_password(body.password, clean_email)
    uid = f"adm_{uuid.uuid4().hex[:12]}"
    await db.users.insert_one(
        {
            "_id": uid,
            "email": clean_email,
            "password_hash": hash_password(body.password),
            "role": "admin",
            "patient_id": None,
            "name": body.name.strip(),
            "status": "active",
            "failed_login_count": 0,
            "locked_until": None,
            "created_at": _now_ist().isoformat(),
        }
    )
    await _audit(db, admin["_id"], "create_admin", uid, {"email": clean_email})
    return ok({"id": uid, "email": clean_email})


@router.get("/audit")
async def admin_list_audit(
    action: str | None = None,
    limit: int = Query(default=50, le=200),
    db=Depends(get_database),
):
    query: dict[str, Any] = {}
    if action:
        query["action"] = action
    docs = await db.audit_logs.find(query).to_list(length=limit)
    return ok({"audit_logs": [{**d, "_id": str(d.get("_id", ""))} for d in docs]})
