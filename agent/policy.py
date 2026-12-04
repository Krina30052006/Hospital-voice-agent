import re
from typing import Any

from providers.base import ToolResult
from templates.scripts import render

_SUCCESS_WORDS_RE = re.compile(r"\b(booked|confirmed|cancelled|canceled|rescheduled)\b", re.IGNORECASE)
_YES_WORDS = {"yes", "yeah", "yep", "sure", "confirm", "confirmed", "please do", "go ahead", "ok", "okay"}


def requires_verification(action: str) -> bool:
    return action in {"view", "reschedule", "cancel"}


def is_explicit_yes(text: str) -> bool:
    clean = re.sub(r"[^\w\s]", "", text.lower()).strip()
    return clean in _YES_WORDS or any(clean.startswith(w + " ") for w in ("yes", "yeah", "sure", "confirm"))


def check_verify_lockout(attempts: int, max_attempts: int = 3) -> bool:
    return attempts >= max_attempts


def minimum_disclosure_appointment(appt: dict[str, Any]) -> dict[str, Any]:
    start = str(appt.get("start", ""))
    date_part, time_part = (start.split("T", 1) + [""])[:2]
    return {
        "doctor": appt.get("doctor", ""),
        "department": appt.get("department", ""),
        "date": appt.get("date", date_part),
        "time": appt.get("time", time_part[:5]),
    }


def response_gate(
    action: str | None,
    llm_text: str,
    tool_result: ToolResult | None = None,
) -> str:
    """Enforce no false confirmations: success is rendered only from verified backend read-back."""
    if tool_result is not None:
        if tool_result.success and tool_result.readback_verified:
            appt = (tool_result.data or {}).get("appointment", {})
            if action == "book":
                return render("booking_confirmed", **appt)
            if action == "reschedule":
                return render("reschedule_confirmed", **appt)
            if action == "cancel":
                return render("cancel_confirmed", **appt)
        if not tool_result.success:
            if tool_result.error_code == "SLOT_UNAVAILABLE":
                alts = (tool_result.data or {}).get("alternatives", [])
                alt_str = ", ".join(a.get("start", "") for a in alts[:3]) or "none available"
                return render("slot_taken_with_alternatives", alternatives=alt_str)
            if tool_result.error_code == "TIMEOUT":
                return render("timeout_not_confirmed")
            return render("booking_not_confirmed")

    # Output filter: block LLM success wording when no verified tool result exists
    if _SUCCESS_WORDS_RE.search(llm_text):
        return render("booking_not_confirmed")
    return llm_text
