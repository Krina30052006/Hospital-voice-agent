import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel

from app.services.audit import log_audit


class HandoffResult(BaseModel):
    status: str  # "connected" | "unavailable"
    escalation_id: str | None = None
    summary: str


async def request_transfer(
    db: Any,
    call_id: str,
    department: str,
    summary: str,
    callback_number: str | None = None,
    simulate_unavailable: bool = False,
) -> HandoffResult:
    if not simulate_unavailable:
        await log_audit(
            db,
            call_id,
            "request_transfer",
            {"department": department, "callback_number": callback_number or ""},
            {"status": "connected"},
        )
        return HandoffResult(status="connected", summary=summary)

    esc_id = f"esc_{uuid.uuid4().hex[:10]}"
    await db.escalations.insert_one(
        {
            "_id": esc_id,
            "call_id": call_id,
            "type": "handoff",
            "priority": "normal",
            "department": department,
            "summary": summary,
            "callback_number": callback_number,
            "status": "new",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    await log_audit(
        db,
        call_id,
        "request_transfer",
        {"department": department, "callback_number": callback_number or ""},
        {"status": "unavailable", "escalation_id": esc_id},
    )
    return HandoffResult(status="unavailable", escalation_id=esc_id, summary=summary)
