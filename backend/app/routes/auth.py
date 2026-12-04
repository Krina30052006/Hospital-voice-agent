from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.deps import get_call_id, get_database, require_agent_key
from app.schemas import err, ok
from app.services.auth import PatientExistsError, ValidationError, create_patient, verify_patient

router = APIRouter(tags=["Identity & Patients"], dependencies=[Depends(require_agent_key)])


class VerifyRequest(BaseModel):
    phone: str = Field(..., examples=["9820100001"])
    dob: str = Field(..., examples=["1988-04-12"])


class CreatePatientRequest(BaseModel):
    name: str = Field(..., examples=["Aarav Sharma"])
    phone: str = Field(..., examples=["9820100099"])
    dob: str = Field(..., examples=["1990-01-15"])


@router.post("/auth/verify")
async def post_verify(
    body: VerifyRequest,
    call_id: str = Depends(get_call_id),
    db=Depends(get_database),
):
    res = await verify_patient(db, phone=body.phone, dob=body.dob, call_id=call_id)
    if not res.verified:
        status_code = 429 if res.error_code == "LOCKED_OUT" else 401
        return JSONResponse(
            status_code=status_code,
            content=err(res.error_code or "VERIFICATION_FAILED", "Verification failed."),
        )
    return ok(res.model_dump())


@router.post("/patients")
async def post_patient(
    body: CreatePatientRequest,
    call_id: str = Depends(get_call_id),
    db=Depends(get_database),
):
    try:
        created = await create_patient(
            db, name=body.name, phone=body.phone, dob=body.dob, call_id=call_id
        )
        return ok(created)
    except ValidationError as exc:
        return JSONResponse(status_code=400, content=err("VALIDATION_ERROR", str(exc)))
    except PatientExistsError as exc:
        return JSONResponse(status_code=409, content=err("PATIENT_EXISTS", str(exc)))
