from typing import Optional


def get_fault_mode(scenario_id: int) -> Optional[str]:
    mapping = {
        4: "slot_conflict",
        8: "transfer_unavailable",
        9: "timeout",
    }
    return mapping.get(scenario_id)
