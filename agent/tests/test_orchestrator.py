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
