import base64
import hashlib
import hmac
import json
import logging
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)

_attempts_by_call: dict[str, int] = {}


class InvalidTokenError(ValueError):
    """Raised when a session token is missing, malformed, or expired."""


class PatientExistsError(ValueError):
    """Raised when creating a patient with a phone number that already exists."""


class ValidationError(ValueError):
    """Raised when phone or DOB format is invalid."""


class VerifyResult(BaseModel):
    verified: bool
    patient_id: str | None = None
    session_token: str | None = None
    attempts: int
    max_attempts: int = 3
    error_code: str | None = None


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if len(digits) <= 4:
        return "•" * len(digits)
    return f"{digits[:2]}{'•' * (len(digits) - 4)}{digits[-2:]}"


def hash_dob(dob: str) -> str:
    return hashlib.sha256(f"sunrise:{dob.strip()}".encode("utf-8")).hexdigest()


def issue_session_token(patient_id: str, ttl_seconds: int = 900) -> str:
    payload = {
        "patient_id": patient_id,
        "exp": int(time.time()) + ttl_seconds,
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(
        settings.AGENT_API_KEY.encode("utf-8"),
        b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{b64}.{sig}"


def validate_session_token(token: str | None) -> str:
    if not token or "." not in token:
        raise InvalidTokenError("INVALID_TOKEN")
    b64, sig = token.split(".", 1)
    expected_sig = hmac.new(
        settings.AGENT_API_KEY.encode("utf-8"),
        b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        raise InvalidTokenError("INVALID_TOKEN")
    padded = b64 + "=" * (-len(b64) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
    except Exception as exc:
        raise InvalidTokenError("INVALID_TOKEN") from exc
    if int(payload.get("exp", 0)) < int(time.time()):
        raise InvalidTokenError("TOKEN_EXPIRED")
    patient_id = payload.get("patient_id")
    if not patient_id:
        raise InvalidTokenError("INVALID_TOKEN")
    return str(patient_id)


async def _write_audit(
    db: Any, call_id: str, tool: str, masked_input: dict[str, Any], result: dict[str, Any]
) -> None:
    await db.audit_logs.insert_one(
        {
            "call_id": call_id,
            "tool": tool,
            "input": masked_input,
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


async def verify_patient(
    db: Any,
    phone: str,
    dob: str,
    call_id: str,
    max_attempts: int = 3,
) -> VerifyResult:
    attempts = _attempts_by_call.get(call_id, 0)
    masked = mask_phone(phone)

    if attempts >= max_attempts:
        res = VerifyResult(
            verified=False,
            attempts=attempts,
            max_attempts=max_attempts,
            error_code="LOCKED_OUT",
        )
        await _write_audit(
            db, call_id, "verify_patient", {"phone": masked}, {"verified": False, "error_code": "LOCKED_OUT"}
        )
        logger.warning("Verification locked out for phone=%s", masked)
        return res

    attempts += 1
    _attempts_by_call[call_id] = attempts

    patient = await db.patients.find_one({"phone": phone.strip()})
    if patient and hmac.compare_digest(patient.get("dob_hash", ""), hash_dob(dob)):
        token = issue_session_token(patient["_id"])
        res = VerifyResult(
            verified=True,
            patient_id=patient["_id"],
            session_token=token,
            attempts=attempts,
            max_attempts=max_attempts,
        )
        await _write_audit(
            db,
            call_id,
            "verify_patient",
            {"phone": masked},
            {"verified": True, "patient_id": patient["_id"]},
        )
        logger.info("Verification succeeded for phone=%s", masked)
        return res

    error_code = "LOCKED_OUT" if attempts >= max_attempts else "VERIFICATION_FAILED"
    res = VerifyResult(
        verified=False,
        attempts=attempts,
        max_attempts=max_attempts,
        error_code=error_code,
    )
    await _write_audit(
        db,
        call_id,
        "verify_patient",
        {"phone": masked},
        {"verified": False, "error_code": error_code},
    )
    logger.info("Verification failed for phone=%s attempt=%d", masked, attempts)
    return res


async def create_patient(
    db: Any,
    name: str,
    phone: str,
    dob: str,
    call_id: str = "system",
) -> dict[str, Any]:
    clean_phone = re.sub(r"\D", "", phone)
    if len(clean_phone) < 10:
        raise ValidationError("Invalid phone number format")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", dob.strip()):
        raise ValidationError("DOB must be YYYY-MM-DD")

    existing = await db.patients.find_one({"phone": clean_phone})
    if existing:
        raise PatientExistsError("Patient with this phone already exists")

    patient_doc = {
        "_id": f"pat_{uuid.uuid4().hex[:8]}",
        "name": name.strip(),
        "phone": clean_phone,
        "dob_hash": hash_dob(dob),
    }
    await db.patients.insert_one(patient_doc)
    await _write_audit(
        db,
        call_id,
        "create_patient",
        {"phone": mask_phone(clean_phone)},
        {"patient_id": patient_doc["_id"]},
    )
    return {"patient_id": patient_doc["_id"], "name": patient_doc["name"], "phone": mask_phone(clean_phone)}
