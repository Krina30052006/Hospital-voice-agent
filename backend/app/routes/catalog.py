from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.deps import get_database, require_agent_key
from app.schemas import err, ok
from app.services.availability import EmergencyNotBookableError, check_availability
from app.services.catalog import list_departments, list_doctors

router = APIRouter(tags=["Catalog & Availability"], dependencies=[Depends(require_agent_key)])


@router.get("/public/info")
async def public_info():
    return ok(
        {
            "hospital_name": "Sunrise Multispeciality Hospital",
            "address": "12 MG Road, Bandra West, Mumbai 400050",
            "opd_timings": "Mon–Sat, 9:00 AM – 5:00 PM IST",
            "emergency_numbers": ["112", "108"],
            "departments": ["General Medicine", "Cardiology", "Dental"],
        }
    )


@router.get("/departments")
async def get_departments(db=Depends(get_database)):
    depts = await list_departments(db)
    return ok([d.model_dump(by_alias=True) for d in depts])


@router.get("/doctors")
async def get_doctors(department_id: str | None = Query(default=None), db=Depends(get_database)):
    docs = await list_doctors(db, department_id=department_id)
    return ok([d.model_dump(by_alias=True) for d in docs])


@router.get("/availability")
async def get_availability(
    department_id: str = Query(..., examples=["dept_cardiology"]),
    doctor_id: str | None = Query(default=None, examples=["doc_sneha"]),
    date: str | None = Query(default=None, examples=["2026-12-06"]),
    limit: int = Query(default=3, ge=1, le=10),
    db=Depends(get_database),
):
    try:
        slots = await check_availability(
            db, department_id=department_id, doctor_id=doctor_id, date=date, limit=limit
        )
        return ok([s.model_dump(by_alias=True) for s in slots])
    except EmergencyNotBookableError as exc:
        return JSONResponse(status_code=400, content=err("EMERGENCY_NOT_BOOKABLE", str(exc)))
