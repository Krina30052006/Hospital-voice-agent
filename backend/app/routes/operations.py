from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.deps import get_call_id, get_database, require_agent_key, require_dashboard_auth
from app.schemas import ok
from app.services.calls import compute_metrics, ingest_event
from app.services.emergency import log_emergency
from app.services.handoff import request_transfer
from app.services.kb import search_kb
from app.services.messaging import send_sms

agent_router = APIRouter(tags=["Operations"], dependencies=[Depends(require_agent_key)])
dashboard_router = APIRouter(tags=["Metrics"], dependencies=[Depends(require_dashboard_auth)])


class KBSearchRequest(BaseModel):
    query: str = Field(..., examples=["What are the OPD timings?"])
    k: int = Field(default=3, ge=1, le=10)


class HandoffRequest(BaseModel):
    call_id: str = Field(..., examples=["call-123"])
    department: str = Field(..., examples=["Cardiology"])
    summary: str = Field(..., examples=["Caller asked to speak with reception."])
    callback_number: str | None = Field(default=None, examples=["9820100001"])
    simulate_unavailable: bool = False


class EmergencyLogRequest(BaseModel):
    call_id: str = Field(..., examples=["call-123"])
    transcript_snippet: str = Field(..., examples=["I have chest pain"])


class SMSRequest(BaseModel):
    patient_id: str = Field(..., examples=["pat_001"])
    text: str = Field(..., examples=["Your appointment with Dr. Sneha is confirmed."])


@agent_router.post("/kb/search")
async def post_kb_search(body: KBSearchRequest, db=Depends(get_database)):
    res = await search_kb(db, query=body.query, k=body.k)
    return ok(res.model_dump())


@agent_router.post("/handoff")
async def post_handoff(body: HandoffRequest, db=Depends(get_database)):
    res = await request_transfer(
        db,
        call_id=body.call_id,
        department=body.department,
        summary=body.summary,
        callback_number=body.callback_number,
        simulate_unavailable=body.simulate_unavailable,
    )
    return ok(res.model_dump())


@agent_router.post("/emergency/log")
async def post_emergency_log(body: EmergencyLogRequest, db=Depends(get_database)):
    res = await log_emergency(db, call_id=body.call_id, transcript_snippet=body.transcript_snippet)
    return ok(res)


@agent_router.post("/messages/sms")
async def post_sms(
    body: SMSRequest,
    call_id: str = Depends(get_call_id),
    db=Depends(get_database),
):
    res = await send_sms(db, patient_id=body.patient_id, text=body.text, call_id=call_id)
    return ok(res)


@agent_router.post("/calls/{call_id}/events")
async def post_call_event(
    call_id: str,
    turn_record: dict[str, Any],
    db=Depends(get_database),
):
    await ingest_event(db, call_id=call_id, turn_record=turn_record)
    return ok({"ingested": True})


@dashboard_router.get("/metrics/summary")
async def get_metrics_summary(db=Depends(get_database)):
    metrics = await compute_metrics(db)
    return ok(metrics)
