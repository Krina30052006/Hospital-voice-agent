from typing import Any

import pytest

from orchestrator import Orchestrator, SessionState, pick_model_route
from providers.base import Delta, ToolResult
from providers.llm import FakeLLM


class _FakeToolClient:
    def __init__(self):
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call(self, name: str, args: dict[str, Any], *, timeout: float, idempotency_key: str | None = None) -> ToolResult:
        self.calls.append((name, args))
        if name == "book_appointment":
            return ToolResult(success=True, data={"appointment": {"id": "appt_1"}}, readback_verified=True)
        if name == "reschedule_appointment":
            return ToolResult(success=True, data={"appointment": {"id": "appt_1"}}, readback_verified=True)
        if name == "cancel_appointment":
            return ToolResult(success=True, data={"appointment": {"id": "appt_1"}}, readback_verified=True)
        return ToolResult(success=True, data={})


@pytest.mark.asyncio
async def test_emergency_interrupt_from_any_state():
    session = SessionState(call_id="c1", state="COLLECT", intent="book")
    tools = _FakeToolClient()
    orch = Orchestrator(session, tools)

    reply = await orch.handle_turn("I have severe chest pain")
    assert session.state == "EMERGENCY"
    assert session.escalated is True
    assert "112" in reply and "108" in reply
    assert any(c[0] == "log_emergency_escalation" for c in tools.calls)


@pytest.mark.asyncio
async def test_book_reschedule_cancel_flows_with_fake_llm():
    session = SessionState(call_id="c2", verified_patient_id="pat_001")
    tools = _FakeToolClient()
    llm = FakeLLM(
        responses=[
            [Delta(text="Booking your slot.", tool_calls=[{"name": "book_appointment", "args": {"slot_id": "s1"}}])],
            [Delta(text="Rescheduling your slot.", tool_calls=[{"name": "reschedule_appointment", "args": {"appointment_id": "appt_1", "new_slot_id": "s2"}}])],
            [Delta(text="Cancelling your slot.", tool_calls=[{"name": "cancel_appointment", "args": {"appointment_id": "appt_1"}}])],
        ]
    )
    orch = Orchestrator(session, tools, fast_llm=llm)

    await orch.handle_turn("Book Dr. Sneha tomorrow")
    await orch.handle_turn("Move it to 11 AM")
    await orch.handle_turn("Cancel it")

    called_names = [c[0] for c in tools.calls]
    assert called_names == ["book_appointment", "reschedule_appointment", "cancel_appointment"]


def test_model_routing_decisions():
    s = SessionState(call_id="c3")
    assert pick_model_route("Yes, book it", s) == "fast"
    assert pick_model_route("Actually I want to reschedule and also check fees", s) == "strong"
    s.failure_count = 2
    assert pick_model_route("Yes", s) == "strong"


@pytest.mark.asyncio
async def test_handoff_summary_content():
    session = SessionState(call_id="c4", intent="faq", verified_patient_id="pat_001")
    tools = _FakeToolClient()
    orch = Orchestrator(session, tools)

    await orch.handle_turn("Let me talk to a human")
    assert session.state == "HANDOFF"
    assert session.escalated is True
    transfer_calls = [c for c in tools.calls if c[0] == "transfer_to_human"]
    assert len(transfer_calls) == 1
    summary = transfer_calls[0][1]["summary"]
    assert "pat_001" in summary
    assert "verified" in summary
    assert "faq" in summary


@pytest.mark.asyncio
async def test_verification_gate_blocks_unverified_reschedule():
    session = SessionState(call_id="c5")
    tools = _FakeToolClient()
    llm = FakeLLM(
        responses=[
            [Delta(tool_calls=[{"name": "reschedule_appointment", "args": {"appointment_id": "a1"}}])],
        ]
    )
    orch = Orchestrator(session, tools, fast_llm=llm)
    reply = await orch.handle_turn("Reschedule my appointment")
    assert session.state == "VERIFY"
    assert "phone number" in reply.lower()
    assert not any(c[0] == "reschedule_appointment" for c in tools.calls)


@pytest.mark.asyncio
async def test_verify_lockout_after_three_failures():
    session = SessionState(call_id="c6")

    class _FailVerifyTools(_FakeToolClient):
        async def call(self, name, args, *, timeout=4.0, idempotency_key=None):
            self.calls.append((name, args))
            if name == "verify_patient":
                return ToolResult(success=False, error_code="INVALID_CREDENTIALS")
            return ToolResult(success=True, data={})

    tools = _FailVerifyTools()
    llm = FakeLLM(
        responses=[
            [Delta(tool_calls=[{"name": "verify_patient", "args": {"phone": "1", "dob": "1"}}])],
            [Delta(tool_calls=[{"name": "verify_patient", "args": {"phone": "1", "dob": "2"}}])],
            [Delta(tool_calls=[{"name": "verify_patient", "args": {"phone": "1", "dob": "3"}}])],
            [Delta(tool_calls=[{"name": "verify_patient", "args": {"phone": "1", "dob": "4"}}])],
        ]
    )
    orch = Orchestrator(session, tools, fast_llm=llm)
    await orch.handle_turn("1")
    await orch.handle_turn("2")
    await orch.handle_turn("3")
    assert session.state == "HANDOFF"
    assert session.escalated is True
    assert any(c[0] == "transfer_to_human" for c in tools.calls)

    # Fourth attempt is refused without calling verify_patient
    calls_before = len(tools.calls)
    await orch.handle_turn("4")
    assert not any(c[0] == "verify_patient" for c in tools.calls[calls_before:])


@pytest.mark.asyncio
async def test_explicit_confirmation_gate_and_response_gate():
    session = SessionState(call_id="c7")

    class _VerifiedBookTools(_FakeToolClient):
        async def call(self, name, args, *, timeout=4.0, idempotency_key=None):
            self.calls.append((name, args))
            return ToolResult(
                success=True,
                readback_verified=True,
                data={
                    "appointment": {
                        "id": "apt_1",
                        "doctor": "Dr. Mehta",
                        "department": "Cardiology",
                        "start": "2026-12-06T10:00",
                    }
                },
            )

    tools = _VerifiedBookTools()
    llm = FakeLLM(
        responses=[
            [Delta(tool_calls=[{"name": "book_appointment", "args": {"slot_id": "s1", "confirmed": True}}])],
        ]
    )
    orch = Orchestrator(session, tools, fast_llm=llm)

    # First turn: LLM tries to book with confirmed=True, but gate holds it for explicit yes
    reply1 = await orch.handle_turn("Book slot s1")
    assert session.state == "CONFIRM"
    assert session.pending_confirmation is not None
    assert "confirm" in reply1.lower()
    assert len(tools.calls) == 0

    # Non-yes clears pending confirmation
    reply_no = await orch.handle_turn("maybe")
    assert session.pending_confirmation is None
    assert "change" in reply_no.lower()
    assert len(tools.calls) == 0

    # Re-trigger and confirm with "yes please"
    llm.responses.append([Delta(tool_calls=[{"name": "book_appointment", "args": {"slot_id": "s1"}}])])
    await orch.handle_turn("Book slot s1")
    reply_yes = await orch.handle_turn("yes please")
    assert len(tools.calls) == 1
    assert tools.calls[0][1]["confirmed"] is True
    assert "Dr. Mehta" in reply_yes


@pytest.mark.asyncio
async def test_response_gate_blocks_unverified_llm_success_claim():
    session = SessionState(call_id="c8")
    tools = _FakeToolClient()
    llm = FakeLLM(responses=[[Delta(text="Your appointment is booked and confirmed!")]])
    orch = Orchestrator(session, tools, fast_llm=llm)
    reply = await orch.handle_turn("Book it")
    assert "not confirmed" in reply.lower()
