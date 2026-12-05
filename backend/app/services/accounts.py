import hashlib
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.config import settings

_ph = PasswordHasher()
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")
_DOB_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_COMMON_PASSWORDS = {"password123", "1234567890", "qwerty1234", "sunrise123"}

# In-memory login rate limiter (demo only; replace with Redis in multi-instance prod)
_LOGIN_ATTEMPTS: dict[str, list[float]] = {}
_RATE_WINDOW_SECONDS = 60.0
_RATE_MAX_ATTEMPTS = 20

_DUMMY_HASH = _ph.hash("dummy-constant-time-password")


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        return f"**@{domain}"
    return f"{local[:2]}***@{domain}"


def _check_rate_limit(key: str) -> None:
    now = time.monotonic()
    hits = [t for t in _LOGIN_ATTEMPTS.get(key, []) if now - t < _RATE_WINDOW_SECONDS]
    if len(hits) >= _RATE_MAX_ATTEMPTS:
        raise ValueError("RATE_LIMITED")
    hits.append(now)
    _LOGIN_ATTEMPTS[key] = hits


def validate_password(password: str, email: str) -> None:
    if len(password) < 10:
        raise ValueError("Password must be at least 10 characters.")
    if password.lower() in _COMMON_PASSWORDS:
        raise ValueError("Password is too common.")
    if password.lower() == email.lower():
        raise ValueError("Password cannot be the same as your email.")


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False


async def register_patient(
    db: Any,
    name: str,
    email: str,
    phone: str,
    dob: str,
    password: str,
) -> dict[str, Any]:
    clean_email = email.strip().lower()
    clean_phone = re.sub(r"[\s-]", "", phone.strip())
    clean_dob = dob.strip()
    clean_name = name.strip()

    if not clean_name:
        raise ValueError("Name is required.")
    if not _EMAIL_RE.match(clean_email):
        raise ValueError("Invalid email format.")
    if not _PHONE_RE.match(clean_phone):
        raise ValueError("Invalid phone format.")
    if not _DOB_RE.match(clean_dob):
        raise ValueError("Invalid date of birth format (YYYY-MM-DD).")
    validate_password(password, clean_email)

    existing = await db.users.find_one({"email": clean_email})
    if existing:
        raise ValueError("Registration failed.")

    dob_hash = hashlib.sha256(f"sunrise:{clean_dob}".encode("utf-8")).hexdigest()
    patient = await db.patients.find_one({"phone": clean_phone})
    if patient:
        if patient.get("dob_hash") != dob_hash:
            raise ValueError("Registration failed.")
        linked_user = await db.users.find_one({"patient_id": patient["_id"]})
        if linked_user:
            raise ValueError("Registration failed.")
        patient_id = patient["_id"]
    else:
        patient_id = f"pat_{uuid.uuid4().hex[:12]}"
        await db.patients.insert_one(
            {
                "_id": patient_id,
                "name": clean_name,
                "phone": clean_phone,
                "dob_hash": dob_hash,
            }
        )

    now = datetime.now(timezone.utc)
    user_doc = {
        "_id": f"usr_{uuid.uuid4().hex[:12]}",
        "email": clean_email,
        "password_hash": hash_password(password),
        "role": "patient",
        "patient_id": patient_id,
        "name": clean_name,
        "phone": clean_phone,
        "status": "active",
        "failed_login_count": 0,
        "locked_until": None,
        "created_at": now,
        "last_login_at": None,
    }
    await db.users.insert_one(user_doc)
    return user_doc


async def authenticate(
    db: Any,
    email: str,
    password: str,
    expected_role: str,
    ip_hash: str = "unknown",
) -> dict[str, Any]:
    clean_email = email.strip().lower()
    _check_rate_limit(f"ip:{ip_hash}")
    _check_rate_limit(f"email:{clean_email}")

    now = datetime.now(timezone.utc)
    user = await db.users.find_one({"email": clean_email})

    # Constant-time path even when user does not exist
    pw_hash = user["password_hash"] if user else _DUMMY_HASH
    ok = verify_password(pw_hash, password)

    if user and user.get("locked_until"):
        locked_until = user["locked_until"]
        if isinstance(locked_until, datetime) and locked_until > now:
            await _log_auth_attempt(db, clean_email, expected_role, False, "locked", ip_hash)
            raise ValueError("Invalid email or password.")

    if not user or not ok or user.get("role") != expected_role or user.get("status") == "disabled":
        if user:
            fails = int(user.get("failed_login_count", 0)) + 1
            update: dict[str, Any] = {"failed_login_count": fails}
            if fails >= 5:
                update["locked_until"] = now + timedelta(minutes=15)
                update["status"] = "locked"
            await db.users.update_one({"_id": user["_id"]}, {"$set": update})
        await _log_auth_attempt(db, clean_email, expected_role, False, "invalid_credentials", ip_hash)
        raise ValueError("Invalid email or password.")

    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"failed_login_count": 0, "locked_until": None, "status": "active", "last_login_at": now}},
    )
    await _log_auth_attempt(db, clean_email, expected_role, True, "ok", ip_hash)
    return user


async def _log_auth_attempt(
    db: Any,
    email: str,
    role: str,
    success: bool,
    reason: str,
    ip_hash: str,
) -> None:
    await db.audit_logs.insert_one(
        {
            "call_id": "auth",
            "action": "login_attempt",
            "email_masked": _mask_email(email),
            "role": role,
            "success": success,
            "reason": reason,
            "ip_hash": ip_hash,
            "timestamp": datetime.now(timezone.utc),
        }
    )


async def create_session(
    db: Any,
    user: dict[str, Any],
    ip_hash: str = "unknown",
) -> tuple[str, dict[str, Any]]:
    now = datetime.now(timezone.utc)
    hours = (
        settings.SESSION_HOURS_ADMIN
        if user["role"] == "admin"
        else settings.SESSION_HOURS_PATIENT
    )
    expires_at = now + timedelta(hours=hours)
    jti = f"jti_{uuid.uuid4().hex}"
    session_doc = {
        "jti": jti,
        "user_id": user["_id"],
        "role": user["role"],
        "created_at": now,
        "expires_at": expires_at,
        "revoked": False,
        "ip_hash": ip_hash,
    }
    await db.sessions.insert_one(session_doc)
    token = jwt.encode(
        {
            "sub": user["_id"],
            "role": user["role"],
            "jti": jti,
            "exp": int(expires_at.timestamp()),
        },
        settings.JWT_SECRET,
        algorithm="HS256",
    )
    return token, session_doc


async def revoke_session(db: Any, jti: str) -> None:
    await db.sessions.update_one({"jti": jti}, {"$set": {"revoked": True}})


async def get_user_from_token(db: Any, token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    jti = payload.get("jti")
    sub = payload.get("sub")
    if not jti or not sub:
        return None
    sess = await db.sessions.find_one({"jti": jti, "revoked": False})
    if not sess:
        return None
    user = await db.users.find_one({"_id": sub})
    if not user or user.get("status") == "disabled":
        return None
    user["_jti"] = jti
    return user


def hash_ip(ip: str) -> str:
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:16]
