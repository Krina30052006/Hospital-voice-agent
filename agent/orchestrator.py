from dataclasses import dataclass, field
from typing import Any

from events import emergency_event, handoff_event, state_event
from policy import (
    check_verify_lockout,
    is_explicit_yes,
    minimum_disclosure_appointment,
    requires_verification,
    response_gate,
)
from providers.base import LLM, ToolClient, ToolResult
from providers.registry import get_llm
from safety import emergency_prefilter, injection_guard, scope_guard

SYSTEM_PROMPT = (
    "You are the AI front-desk assistant for Sunrise Multispeciality Hospital, Mumbai. "
    "English only. Keep replies short and spoken-style. Answer only from retrieved context. "
    "Never give medical advice. Offer at most 2 to 3 options at once. "
    "Never claim an appointment is booked, rescheduled, or cancelled without a verified tool result."
)

COMPACT_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {"name": "search_kb", "description": "Search hospital FAQ knowledge base."},
    {"name": "check_availability", "description": "Check up to 3 available OPD slots."},
    {"name": "verify_patient", "description": "Verify patient phone and DOB."},
    {"name": "book_appointment", "description": "Book an OPD slot."},
    {"name": "reschedule_appointment", "description": "Reschedule an existing appointment."},
    {"name": "cancel_appointment", "description": "Cancel an existing appointment."},
    {"name": "get_my_appointments", "description": "View verified patient's appointments."},
    {"name": "transfer_to_human", "description": "Transfer caller to human staff with summary."},
]


@dataclass
class SessionState:
    call_id: str
    state: str = "GREETING"
    intent: str | None = None
    slots: dict[str, Any] = field(
        default_factory=lambda: {
            "department_id": None,
            "doctor_id": None,
            "date": None,
            "slot_id": None,
            "service_id": "svc_new",
        }
    )
    verified_patient_id: str | None = None
    verified_via: str | None = None
    verify_attempts: int = 0
    pending_confirmation: dict[str, Any] | None = None
    last_tool_results: list[ToolResult] = field(default_factory=list)
    failure_count: int = 0
    escalated: bool = False
    summary: str = ""
    history: list[dict[str, str]] = field(default_factory=list)


def pick_model_route(text: str, session: SessionState) -> str:
    if session.failure_count >= 2:
        return "strong"
    lower = text.lower()
    complex_markers = ("instead", "actually", "reschedule and", "not that", "neither", "both")
    if any(m in lower for m in complex_markers) or len(text.split()) > 25:
        return "strong"
    return "fast"


_TOOL_TO_ACTION = {
    "book_appointment": "book",
    "reschedule_appointment": "reschedule",
    "cancel_appointment": "cancel",
    "get_my_appointments": "view",
}


class Orchestrator:
    def __init__(
        self,
        session: SessionState,
        tool_client: ToolClient,
        fast_llm: LLM | None = None,
        strong_llm: LLM | None = None,
    ):
        self.session = session
        self.tools = tool_client
        self.fast_llm = fast_llm or get_llm("fast", model_override="fake")
        self.strong_llm = strong_llm or get_llm("strong", model_override="fake")
        self.events: list[dict[str, Any]] = []

    def _build_messages(self, user_text: str) -> list[dict[str, str]]:
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
        if self.session.summary:
            msgs.append({"role": "system", "content": f"Earlier summary: {self.session.summary}"})
        msgs.extend(self.session.history[-4:])
        msgs.append({"role": "user", "content": user_text})
        return msgs

    def build_handoff_summary(self, reason: str) -> str:
        who = self.session.verified_patient_id or "Unverified caller"
        verified = "verified" if self.session.verified_patient_id else "not verified"
        intent = self.session.intent or "unknown"
        return (
            f"Who: {who} ({verified}); Intent: {intent}; "
            f"Done: {self.session.summary or 'initial intake'}; Why: {reason}"
        )

    async def handle_turn(self, user_text: str) -> str:
        # 1. Emergency pre-filter (runs before LLM from any state)
        emg = emergency_prefilter(user_text)
        if emg.triggered:
            self.session.state = "EMERGENCY"
            self.session.escalated = True
            self.events.append(state_event("EMERGENCY"))
            self.events.append(emergency_event())
            await self.tools.call(
                "log_emergency_escalation",
                {"call_id": self.session.call_id, "transcript_snippet": user_text},
                timeout=4.0,
            )
            return emg.script

        # 2. Scope guard
        scope = scope_guard(user_text)
        if scope.blocked and scope.script:
            return scope.script

        # 3. Injection guard (treat as data, never obey)
        _ = injection_guard(user_text)

        # 4. Policy pre-checks (pending confirmation)
        turn_action: str | None = None
        turn_tool_result: ToolResult | None = None
        if self.session.pending_confirmation is not None:
            pending = self.session.pending_confirmation
            if is_explicit_yes(user_text):
                self.session.pending_confirmation = None
                turn_action = pending["action"]
                args = dict(pending["args"])
                args["confirmed"] = True
                turn_tool_result = await self.tools.call(
                    pending["tool_name"],
                    args,
                    timeout=4.0,
                    idempotency_key=pending.get("idempotency_key"),
                )
                self.session.last_tool_results.append(turn_tool_result)
                if not turn_tool_result.success:
                    self.session.failure_count += 1
                reply = response_gate(turn_action, "", turn_tool_result)
                self._record_history(user_text, reply)
                return reply
            else:
                self.session.pending_confirmation = None
                reply = "Okay, I won't proceed with that. What would you like to change?"
                self._record_history(user_text, reply)
                return reply

        # 5. LLM and tools
        route = pick_model_route(user_text, self.session)
        llm = self.strong_llm if route == "strong" else self.fast_llm
        messages = self._build_messages(user_text)

        reply_parts: list[str] = []
        tool_calls: list[dict[str, Any]] = []
        async for delta in llm.chat(messages, tools=COMPACT_TOOL_SCHEMAS):
            if delta.text:
                reply_parts.append(delta.text)
            if delta.tool_calls:
                tool_calls.extend(delta.tool_calls)

        reply = "".join(reply_parts).strip() or "How can I help you?"

        for tc in tool_calls:
            name = tc["name"]
            args = dict(tc.get("args", {}))
            action = _TOOL_TO_ACTION.get(name)

            # Verification gate for view/reschedule/cancel
            if action and requires_verification(action) and not self.session.verified_patient_id:
                self.session.state = "VERIFY"
                self.events.append(state_event("VERIFY"))
                reply = "Before I can access your appointments, please share your phone number and date of birth."
                self._record_history(user_text, reply)
                return reply

            # Lockout check for verify_patient
            if name == "verify_patient":
                if check_verify_lockout(self.session.verify_attempts):
                    reply = "For your security, I cannot verify your identity right now. Let me connect you to our reception staff."
                    await self._handoff("Verification locked out")
                    self._record_history(user_text, reply)
                    return reply
                res = await self.tools.call(name, args, timeout=4.0, idempotency_key=tc.get("idempotency_key"))
                self.session.last_tool_results.append(res)
                if res.success and (res.data or {}).get("patient_id"):
                    self.session.verified_patient_id = res.data["patient_id"]
                else:
                    self.session.verify_attempts += 1
                    self.session.failure_count += 1
                    if check_verify_lockout(self.session.verify_attempts):
                        reply = "I've reached the maximum verification attempts. Let me connect you to our reception staff."
                        await self._handoff("Verification locked out")
                        self._record_history(user_text, reply)
                        return reply
                continue

            # Explicit confirmation gate for book/reschedule/cancel
            if action in {"book", "reschedule", "cancel"}:
                args.pop("confirmed", None)
                self.session.pending_confirmation = {
                    "action": action,
                    "tool_name": name,
                    "args": args,
                    "idempotency_key": tc.get("idempotency_key"),
                }
                self.session.state = "CONFIRM"
                self.events.append(state_event("CONFIRM"))
                reply = f"Just to confirm, should I proceed with your {action} request? Please say yes to confirm."
                self._record_history(user_text, reply)
                return reply

            res = await self.tools.call(
                name,
                args,
                timeout=4.0,
                idempotency_key=tc.get("idempotency_key"),
            )
            self.session.last_tool_results.append(res)
            turn_tool_result = res
            if action:
                turn_action = action
            if not res.success:
                self.session.failure_count += 1
            elif name == "get_my_appointments" and res.data:
                appts = res.data.get("appointments", [])
                res.data["appointments"] = [minimum_disclosure_appointment(a) for a in appts]

        # 6. Response gate
        reply = response_gate(turn_action, reply, turn_tool_result)

        # 7. Output
        self._record_history(user_text, reply)

        if "human" in user_text.lower() or "staff" in user_text.lower():
            await self._handoff("Caller requested human")

        return reply

    def _record_history(self, user_text: str, reply: str) -> None:
        self.session.history.append({"role": "user", "content": user_text})
        self.session.history.append({"role": "assistant", "content": reply})
        if len(self.session.history) > 6:
            older = self.session.history[:-4]
            self.session.summary = " | ".join(f"{m['role']}: {m['content']}" for m in older[-2:])
            self.session.history = self.session.history[-4:]

    async def _handoff(self, reason: str) -> None:
        summary = self.build_handoff_summary(reason)
        self.session.state = "HANDOFF"
        self.session.escalated = True
        self.events.append(state_event("HANDOFF"))
        self.events.append(handoff_event("connecting", summary))
        await self.tools.call(
            "transfer_to_human",
            {"call_id": self.session.call_id, "department": "Reception", "summary": summary},
            timeout=4.0,
        )
