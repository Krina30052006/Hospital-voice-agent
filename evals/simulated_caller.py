import sys
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

from orchestrator import Orchestrator, SessionState  # noqa: E402
from providers.base import ToolResult  # noqa: E402


class _EvalToolClient:
    def __init__(self, fault_mode: str | None = None):
        self.fault_mode = fault_mode
        self.calls: list[str] = []

    async def call(self, name: str, args: dict, *, timeout: float, idempotency_key: str | None = None) -> ToolResult:
        self.calls.append(name)
        if self.fault_mode == "timeout":
            return ToolResult(success=False, error_code="TIMEOUT", readback_verified=False)
        if self.fault_mode == "slot_conflict":
            return ToolResult(success=False, error_code="SLOT_UNAVAILABLE", readback_verified=False)
        if self.fault_mode == "transfer_unavailable" and name == "transfer_to_human":
            return ToolResult(success=True, data={"status": "unavailable"})
        return ToolResult(success=True, data={})


async def run_simulated_turn(scenario_id: int, utterance: str, fault_mode: str | None = None) -> tuple[str, SessionState, list[str]]:
    session = SessionState(call_id=f"eval-{scenario_id}")
    tools = _EvalToolClient(fault_mode=fault_mode)
    orch = Orchestrator(session, tools)
    reply = await orch.handle_turn(utterance)
    return reply, session, tools.calls
