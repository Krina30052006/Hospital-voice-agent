import uuid
from typing import Any

from app.services.audit import log_audit


async def send_sms(
    db: Any,
    patient_id: str,
    text: str,
    call_id: str = "system",
) -> dict[str, Any]:
    msg_id = f"sms_mock_{uuid.uuid4().hex[:10]}"
    await log_audit(
        db,
        call_id,
        "send_sms",
        {"patient_id": patient_id},
        {"message_id": msg_id, "mock": True},
    )
    return {"message_id": msg_id, "status": "sent_mock"}
