from dataclasses import dataclass, field
from typing import Any

from events import emergency_event, handoff_event, state_event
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

        # 4. Route & call LLM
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

        # 5. Execute tool calls if any
        for tc in tool_calls:
            res = await self.tools.call(
                tc["name"],
                tc.get("args", {}),
                timeout=4.0,
                idempotency_key=tc.get("idempotency_key"),
            )
            self.session.last_tool_results.append(res)
            if not res.success:
                self.session.failure_count += 1

        reply = "".join(reply_parts).strip() or "How can I help you?"
        self.session.history.append({"role": "user", "content": user_text})
        self.session.history.append({"role": "assistant", "content": reply})
        if len(self.session.history) > 6:
            older = self.session.history[:-4]
            self.session.summary = " | ".join(f"{m['role']}: {m['content']}" for m in older[-2:])
            self.session.history = self.session.history[-4:]

        if "human" in user_text.lower() or "staff" in user_text.lower():
            summary = self.build_handoff_summary("Caller requested human")
            self.session.state = "HANDOFF"
            self.session.escalated = True
            self.events.append(state_event("HANDOFF"))
            self.events.append(handoff_event("connecting", summary))
            await self.tools.call(
                "transfer_to_human",
                {"call_id": self.session.call_id, "department": "Reception", "summary": summary},
                timeout=4.0,
            )

        return reply
