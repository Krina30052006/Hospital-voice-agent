from datetime import datetime, timezone
from typing import Any

from app.services.auth import mask_phone


def mask_sensitive_fields(data: dict[str, Any]) -> dict[str, Any]:
    masked: dict[str, Any] = {}
    for k, v in data.items():
        if k in ("dob", "dob_hash", "password", "token", "session_token"):
            continue
        if k in ("phone", "callback_number") and isinstance(v, str):
            masked[k] = mask_phone(v)
        else:
            masked[k] = v
    return masked


async def log_audit(
    db: Any,
    call_id: str,
    tool: str,
    raw_input: dict[str, Any],
    result: dict[str, Any],
) -> None:
    await db.audit_logs.insert_one(
        {
            "call_id": call_id,
            "tool": tool,
            "input": mask_sensitive_fields(raw_input),
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
