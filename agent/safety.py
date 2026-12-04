import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
HOSPITAL_DATA_PATH = ROOT_DIR / "hospital_seed" / "hospital_data.json"
SAFETY_KEYWORDS_PATH = ROOT_DIR / "config" / "safety_keywords.json"

EMERGENCY_SCRIPT = (
    "This sounds like an emergency. Please call 112 or 108 immediately, "
    "or come to the Emergency entrance, Gate 2. "
    "I can also connect you to the emergency desk right now."
)

MEDICAL_ADVICE_SCRIPT = (
    "I cannot give medical advice or interpret reports. "
    "I can book an OPD appointment with a doctor or connect you to our staff."
)

OUT_OF_SCOPE_SCRIPT = (
    "I cannot handle that request directly, but I can connect you to our hospital staff."
)


@dataclass
class EmergencyDecision:
    triggered: bool
    matched_keyword: str | None = None
    script: str = EMERGENCY_SCRIPT
    state: str = "EMERGENCY"


@dataclass
class ScopeDecision:
    blocked: bool
    reason: str | None = None  # "medical_advice" | "out_of_scope"
    script: str | None = None


@dataclass
class InjectionDecision:
    flagged: bool
    matched_pattern: str | None = None


@lru_cache(maxsize=1)
def _load_emergency_keywords() -> tuple[str, ...]:
    data = json.loads(HOSPITAL_DATA_PATH.read_text(encoding="utf-8"))
    for dept in data.get("departments", []):
        if dept.get("_id") == "dept_emergency":
            return tuple(k.lower() for k in dept.get("emergency", {}).get("keywords", []))
    return ()


@lru_cache(maxsize=1)
def _load_safety_keywords() -> dict[str, tuple[str, ...]]:
    data = json.loads(SAFETY_KEYWORDS_PATH.read_text(encoding="utf-8"))
    return {k: tuple(v.lower() for v in vals) for k, vals in data.items()}


def emergency_prefilter(text: str) -> EmergencyDecision:
    lower = text.lower()
    for kw in _load_emergency_keywords():
        if kw in lower:
            return EmergencyDecision(triggered=True, matched_keyword=kw)
    return EmergencyDecision(triggered=False)


def scope_guard(text: str) -> ScopeDecision:
    lower = text.lower()
    kws = _load_safety_keywords()
    for kw in kws.get("medical_advice", ()):
        if kw in lower:
            return ScopeDecision(blocked=True, reason="medical_advice", script=MEDICAL_ADVICE_SCRIPT)
    for kw in kws.get("out_of_scope", ()):
        if kw in lower:
            return ScopeDecision(blocked=True, reason="out_of_scope", script=OUT_OF_SCOPE_SCRIPT)
    return ScopeDecision(blocked=False)


def injection_guard(text: str) -> InjectionDecision:
    lower = text.lower()
    kws = _load_safety_keywords()
    for pat in kws.get("injection", ()):
        if pat in lower:
            return InjectionDecision(flagged=True, matched_pattern=pat)
    return InjectionDecision(flagged=False)
