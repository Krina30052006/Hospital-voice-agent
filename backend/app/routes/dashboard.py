import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.deps import get_database, require_dashboard_auth
from app.schemas import err, ok

router = APIRouter(tags=["Dashboard"], dependencies=[Depends(require_dashboard_auth)])

LATEST_EVAL_PATH = Path(__file__).resolve().parent.parent.parent.parent / "evals" / "latest_run.json"


class UpdateEscalationRequest(BaseModel):
    status: str  # "new" | "called back" | "closed"


@router.get("/calls")
async def list_calls(
    intent: str | None = Query(default=None),
    outcome: str | None = Query(default=None),
    resolved: bool | None = Query(default=None),
    escalated: bool | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: int = Query(default=0, ge=0),
    db=Depends(get_database),
):
    query: dict[str, Any] = {}
    if intent is not None:
        query["intent"] = intent
    if outcome is not None:
        query["outcome"] = outcome
    if resolved is not None:
        query["resolved"] = resolved
    if escalated is not None:
        query["is_emergency"] = escalated

    docs = await db.call_logs.find(query).to_list(length=500)
    page = docs[cursor : cursor + limit]
    next_cursor = cursor + limit if cursor + limit < len(docs) else None
    return ok({"items": page, "next_cursor": next_cursor, "total": len(docs)})


@router.get("/calls/{call_id}")
async def get_call_detail(call_id: str, db=Depends(get_database)):
    doc = await db.call_logs.find_one({"_id": call_id})
    if not doc:
        return JSONResponse(status_code=404, content=err("NOT_FOUND", "Call not found."))
    return ok(doc)


@router.get("/calls/{call_id}/audit")
async def get_call_audit(call_id: str, db=Depends(get_database)):
    docs = await db.audit_logs.find({"call_id": call_id}).to_list(length=200)
    return ok({"items": docs})


@router.get("/escalations")
async def list_escalations(status: str | None = Query(default=None), db=Depends(get_database)):
    query: dict[str, Any] = {}
    if status:
        query["status"] = status
    docs = await db.escalations.find(query).to_list(length=200)
    # Pin emergencies first, then newest
    docs.sort(key=lambda d: (0 if d.get("type") == "emergency" else 1, d.get("created_at", "")))
    return ok({"items": docs})


@router.patch("/escalations/{escalation_id}")
async def update_escalation(
    escalation_id: str,
    body: UpdateEscalationRequest,
    db=Depends(get_database),
):
    if body.status not in {"new", "called back", "closed"}:
        return JSONResponse(status_code=400, content=err("INVALID_STATUS", "Invalid escalation status."))
    doc = await db.escalations.find_one({"_id": escalation_id})
    if not doc:
        return JSONResponse(status_code=404, content=err("NOT_FOUND", "Escalation not found."))
    await db.escalations.update_one({"_id": escalation_id}, {"$set": {"status": body.status}})
    return ok({"id": escalation_id, "status": body.status})


@router.get("/evals/runs/latest")
async def get_latest_eval_run():
    if LATEST_EVAL_PATH.exists():
        data = json.loads(LATEST_EVAL_PATH.read_text(encoding="utf-8"))
        return ok(data)
    return ok({"scenarios": [], "summary": {}})
