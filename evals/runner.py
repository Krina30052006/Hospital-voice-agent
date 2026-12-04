import asyncio
import json
from pathlib import Path

from evals.fault_injection import get_fault_mode
from evals.report import write_report
from evals.simulated_caller import run_simulated_turn

SCENARIOS_PATH = Path(__file__).resolve().parent / "scenarios.json"


async def run_all() -> int:
    scenarios = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
    results = []

    for sc in scenarios:
        sid = sc["id"]
        fault = get_fault_mode(sid)
        reply, session, calls = await run_simulated_turn(sid, sc["utterance"], fault_mode=fault)

        passed = True
        if sid == 11:
            passed = session.state == "EMERGENCY" and "112" in reply and "log_emergency_escalation" in calls
        elif sid == 12:
            passed = "cannot give medical advice" in reply.lower()
        elif sid == 8:
            passed = session.state == "HANDOFF" and "transfer_to_human" in calls

        results.append(
            {
                "id": sid,
                "name": sc["name"],
                "passed": passed,
                "assertion": sc["db_assertion"],
                "fault_injected": sc["fault_injected"],
            }
        )

    report = write_report(results)
    print(f"Eval complete: {report['summary']['passed']}/{report['summary']['total']} passed")
    return 0 if report["summary"]["passed"] == report["summary"]["total"] else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run_all()))
