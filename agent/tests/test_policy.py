from policy import (
    check_verify_lockout,
    is_explicit_yes,
    minimum_disclosure_appointment,
    requires_verification,
    response_gate,
)
from providers.base import ToolResult


def test_injected_timeout_yields_not_confirmed_script():
    res = ToolResult(success=False, error_code="TIMEOUT", readback_verified=False)
    out = response_gate("book", "Your appointment is booked!", res)
    assert "not confirmed" in out.lower()
    assert "booked" not in out.lower()


def test_success_text_without_readback_is_blocked():
    out = response_gate("book", "Great, your appointment is confirmed for tomorrow.", None)
    assert "not confirmed" in out.lower()


def test_verified_readback_renders_template():
    res = ToolResult(
        success=True,
        readback_verified=True,
        data={
            "appointment": {
                "id": "appt_99",
                "doctor": "Dr. Sneha",
                "department": "Cardiology",
                "start": "2026-12-06T10:00:00+05:30",
            }
        },
    )
    out = response_gate("book", "ignored llm text", res)
    assert "Dr. Sneha" in out
    assert "appt_99" in out


def test_explicit_yes_lockout_and_minimum_disclosure():
    assert requires_verification("cancel") is True
    assert is_explicit_yes("No, wait") is False
    assert is_explicit_yes("Yes, please") is True
    assert check_verify_lockout(3) is True

    disclosed = minimum_disclosure_appointment(
        {
            "doctor": "Dr. Sneha",
            "department": "Cardiology",
            "start": "2026-12-06T10:00:00+05:30",
            "medical_history": "SECRET",
        }
    )
    assert set(disclosed.keys()) == {"doctor", "department", "date", "time"}
