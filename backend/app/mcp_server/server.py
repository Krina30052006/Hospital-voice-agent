from typing import Any

from mcp.server.fastmcp import FastMCP

from app.db import get_db
from app.schemas import err, ok
from app.services.appointments import book, cancel, reschedule
from app.services.appointments import get_my_appointments as svc_get_my_appointments
from app.services.auth import verify_patient as svc_verify_patient
from app.services.availability import EmergencyNotBookableError
from app.services.availability import check_availability as svc_check_availability
from app.services.catalog import list_departments, list_doctors
from app.services.emergency import log_emergency
from app.services.handoff import request_transfer
from app.services.kb import search_kb as svc_search_kb

mcp = FastMCP("sunrise-hospital-mcp")


def _db(db: Any = None) -> Any:
    return db if db is not None else get_db()


@mcp.tool()
async def search_kb(query: str, k: int = 3, db: Any = None) -> dict[str, Any]:
    """Search the hospital knowledge base for approved answers."""
    res = await svc_search_kb(_db(db), query=query, k=k)
    return ok(res.model_dump())


@mcp.tool()
async def list_departments_and_doctors(
    department_id: str | None = None, db: Any = None
) -> dict[str, Any]:
    """List hospital departments and doctors."""
    database = _db(db)
    depts = await list_departments(database)
    docs = await list_doctors(database, department_id=department_id)
    return ok(
        {
            "departments": [d.model_dump(by_alias=True) for d in depts],
            "doctors": [d.model_dump(by_alias=True) for d in docs],
        }
    )


@mcp.tool()
async def check_availability(
    department_id: str,
    doctor_id: str | None = None,
    date: str | None = None,
    limit: int = 3,
    db: Any = None,
) -> dict[str, Any]:
    """Check next available OPD slots for a bookable department."""
    try:
        slots = await svc_check_availability(
            _db(db), department_id=department_id, doctor_id=doctor_id, date=date, limit=limit
        )
        return ok([s.model_dump(by_alias=True) for s in slots])
    except EmergencyNotBookableError as exc:
        return err("EMERGENCY_NOT_BOOKABLE", str(exc))


@mcp.tool()
async def verify_patient(
    phone: str, dob: str, call_id: str, db: Any = None
) -> dict[str, Any]:
    """Verify patient identity using registered phone and date of birth."""
    res = await svc_verify_patient(_db(db), phone=phone, dob=dob, call_id=call_id)
    if not res.verified:
        return err(res.error_code or "VERIFICATION_FAILED", "Verification failed.")
    return ok(res.model_dump())


@mcp.tool()
async def book_appointment(
    patient_id: str,
    slot_id: str,
    service_id: str,
    idempotency_key: str,
    token: str,
    call_id: str = "system",
    db: Any = None,
) -> dict[str, Any]:
    """Book an OPD appointment atomically with read-back verification."""
    res = await book(
        _db(db),
        patient_id=patient_id,
        slot_id=slot_id,
        service_id=service_id,
        idempotency_key=idempotency_key,
        token=token,
        call_id=call_id,
    )
    if not res.success:
        return {
            "success": False,
            "data": {"alternatives": res.alternatives} if res.alternatives else None,
            "error": {"code": res.error_code or "ERROR", "message": res.message or "Failed"},
        }
    return ok({"appointment": res.appointment, "readback_verified": res.readback_verified})


@mcp.tool()
async def reschedule_appointment(
    appointment_id: str,
    new_slot_id: str,
    confirmed: bool,
    idempotency_key: str,
    token: str,
    call_id: str = "system",
    db: Any = None,
) -> dict[str, Any]:
    """Reschedule an existing appointment after explicit confirmation."""
    res = await reschedule(
        _db(db),
        appointment_id=appointment_id,
        new_slot_id=new_slot_id,
        confirmed=confirmed,
        idempotency_key=idempotency_key,
        token=token,
        call_id=call_id,
    )
    if not res.success:
        return err(res.error_code or "ERROR", res.message or "Failed")
    return ok({"appointment": res.appointment, "readback_verified": res.readback_verified})


@mcp.tool()
async def cancel_appointment(
    appointment_id: str,
    confirmed: bool,
    token: str,
    call_id: str = "system",
    db: Any = None,
) -> dict[str, Any]:
    """Cancel an existing appointment after explicit confirmation."""
    res = await cancel(
        _db(db),
        appointment_id=appointment_id,
        confirmed=confirmed,
        token=token,
        call_id=call_id,
    )
    if not res.success:
        return err(res.error_code or "ERROR", res.message or "Failed")
    return ok({"appointment": res.appointment, "readback_verified": res.readback_verified})


@mcp.tool()
async def get_my_appointments(
    patient_id: str, token: str, db: Any = None
) -> dict[str, Any]:
    """Get upcoming appointments for the verified patient."""
    res = await svc_get_my_appointments(_db(db), patient_id=patient_id, token=token)
    if not res.success:
        return err(res.error_code or "ERROR", res.message or "Failed")
    return ok({"appointments": res.appointments})


@mcp.tool()
async def transfer_to_human(
    call_id: str,
    department: str,
    summary: str,
    callback_number: str | None = None,
    db: Any = None,
) -> dict[str, Any]:
    """Transfer the caller to a human operator with a concise summary."""
    res = await request_transfer(
        _db(db),
        call_id=call_id,
        department=department,
        summary=summary,
        callback_number=callback_number,
    )
    return ok(res.model_dump())


@mcp.tool()
async def log_emergency_escalation(
    call_id: str, transcript_snippet: str, db: Any = None
) -> dict[str, Any]:
    """Log a high-priority emergency escalation."""
    res = await log_emergency(_db(db), call_id=call_id, transcript_snippet=transcript_snippet)
    return ok(res)


if __name__ == "__main__":
    mcp.run()
