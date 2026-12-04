import uuid
from datetime import datetime, timezone
from typing import Any

from app.services.audit import log_audit


async def log_emergency(
    db: Any,
    call_id: str,
    transcript_snippet: str,
) -> dict[str, Any]:
    esc_id = f"emg_{uuid.uuid4().hex[:10]}"
    doc = {
        "_id": esc_id,
        "call_id": call_id,
        "type": "emergency",
        "priority": "high",
        "summary": transcript_snippet,
        "status": "new",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.escalations.insert_one(doc)
    await log_audit(
        db,
        call_id,
        "log_emergency",
        {"transcript_snippet": transcript_snippet[:120]},
        {"escalation_id": esc_id, "priority": "high"},
    )
    return {"escalation_id": esc_id, "priority": "high", "status": "logged"}
