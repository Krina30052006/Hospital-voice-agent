from typing import Any


def state_event(state: str, intent: str | None = None) -> dict[str, Any]:
    ev: dict[str, Any] = {"type": "state", "state": state, "language": "en"}
    if intent:
        ev["intent"] = intent
    return ev


def verification_event(verified: bool, attempts: int, max_attempts: int = 3) -> dict[str, Any]:
    return {"type": "verification", "verified": verified, "attempts": attempts, "max": max_attempts}


def options_event(slots: list[dict[str, Any]]) -> dict[str, Any]:
    return {"type": "options", "kind": "slots", "items": slots[:3]}


def confirm_request_event(
    action: str, readback: dict[str, Any], confirm_id: str
) -> dict[str, Any]:
    return {
        "type": "confirm_request",
        "action": action,
        "readback": readback,
        "confirm_id": confirm_id,
    }


def result_event(
    action: str,
    success: bool,
    readback_verified: bool,
    appointment: dict[str, Any] | None = None,
    error_code: str | None = None,
) -> dict[str, Any]:
    ev: dict[str, Any] = {
        "type": "result",
        "action": action,
        "success": success,
        "readback_verified": readback_verified,
    }
    if appointment:
        ev["appointment"] = appointment
    if error_code:
        ev["error_code"] = error_code
    return ev


def handoff_event(status: str, summary: str) -> dict[str, Any]:
    return {"type": "handoff", "status": status, "summary": summary}


def emergency_event(script_id: str = "emergency_en") -> dict[str, Any]:
    return {"type": "emergency", "script_id": script_id}
