from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.deps import get_call_id, get_database, require_agent_key
from app.schemas import err, ok
from app.services.appointments import book, cancel, get_my_appointments, reschedule

router = APIRouter(tags=["Appointments"], dependencies=[Depends(require_agent_key)])


class BookRequest(BaseModel):
    patient_id: str = Field(..., examples=["pat_001"])
    slot_id: str = Field(..., examples=["slot_doc_sneha_20261206_1000"])
    service_id: str = Field(default="svc_new", examples=["svc_new"])
    idempotency_key: str = Field(..., examples=["idem-12345"])


class RescheduleRequest(BaseModel):
    new_slot_id: str = Field(..., examples=["slot_doc_sneha_20261206_1030"])
    confirmed: bool = Field(..., examples=[True])
    idempotency_key: str = Field(..., examples=["idem-r-12345"])


class CancelRequest(BaseModel):
    confirmed: bool = Field(..., examples=[True])


def _error_status(code: str | None) -> int:
    mapping = {
        "INVALID_TOKEN": 401,
        "NOT_OWNER": 403,
        "NOT_FOUND": 404,
        "SLOT_UNAVAILABLE": 409,
        "NOT_CONFIRMED": 400,
    }
    return mapping.get(code or "", 500)


@router.post("/appointments")
async def post_appointment(
    body: BookRequest,
    x_session_token: str | None = Header(default=None),
    call_id: str = Depends(get_call_id),
    db=Depends(get_database),
):
    res = await book(
        db,
        patient_id=body.patient_id,
        slot_id=body.slot_id,
        service_id=body.service_id,
        idempotency_key=body.idempotency_key,
        token=x_session_token,
        call_id=call_id,
    )
    if not res.success:
        return JSONResponse(
            status_code=_error_status(res.error_code),
            content={
                "success": False,
                "data": {"alternatives": res.alternatives} if res.alternatives else None,
                "error": {"code": res.error_code or "ERROR", "message": res.message or "Failed"},
            },
        )
    return ok({"appointment": res.appointment, "readback_verified": res.readback_verified})


@router.get("/appointments")
async def get_appointments(
    patient_id: str = Query(..., examples=["pat_001"]),
    x_session_token: str | None = Header(default=None),
    db=Depends(get_database),
):
    res = await get_my_appointments(db, patient_id=patient_id, token=x_session_token)
    if not res.success:
        return JSONResponse(
            status_code=_error_status(res.error_code),
            content=err(res.error_code or "ERROR", res.message or "Failed"),
        )
    return ok({"appointments": res.appointments})


@router.post("/appointments/{appointment_id}/reschedule")
async def post_reschedule(
    appointment_id: str,
    body: RescheduleRequest,
    x_session_token: str | None = Header(default=None),
    call_id: str = Depends(get_call_id),
    db=Depends(get_database),
):
    res = await reschedule(
        db,
        appointment_id=appointment_id,
        new_slot_id=body.new_slot_id,
        confirmed=body.confirmed,
        idempotency_key=body.idempotency_key,
        token=x_session_token,
        call_id=call_id,
    )
    if not res.success:
        return JSONResponse(
            status_code=_error_status(res.error_code),
            content=err(res.error_code or "ERROR", res.message or "Failed"),
        )
    return ok({"appointment": res.appointment, "readback_verified": res.readback_verified})


@router.post("/appointments/{appointment_id}/cancel")
async def post_cancel(
    appointment_id: str,
    body: CancelRequest,
    x_session_token: str | None = Header(default=None),
    call_id: str = Depends(get_call_id),
    db=Depends(get_database),
):
    res = await cancel(
        db,
        appointment_id=appointment_id,
        confirmed=body.confirmed,
        token=x_session_token,
        call_id=call_id,
    )
    if not res.success:
        return JSONResponse(
            status_code=_error_status(res.error_code),
            content=err(res.error_code or "ERROR", res.message or "Failed"),
        )
    return ok({"appointment": res.appointment, "readback_verified": res.readback_verified})
