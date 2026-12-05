"""CLI script to create an admin account (never exposed via public sign-up)."""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import ensure_indexes, get_db  # noqa: E402
from app.services.accounts import hash_password, validate_password  # noqa: E402


async def create_admin(email: str, password: str, name: str = "Hospital Admin") -> None:
    clean_email = email.strip().lower()
    validate_password(password, clean_email)
    db = get_db()
    await ensure_indexes(db)
    existing = await db.users.find_one({"email": clean_email})
    if existing:
        print(f"User {clean_email} already exists.")
        return
    await db.users.insert_one(
        {
            "_id": f"adm_{uuid.uuid4().hex[:12]}",
            "email": clean_email,
            "password_hash": hash_password(password),
            "role": "admin",
            "patient_id": None,
            "name": name,
            "status": "active",
            "failed_login_count": 0,
            "locked_until": None,
            "created_at": datetime.now(timezone.utc),
            "last_login_at": None,
        }
    )
    print(f"Created admin account: {clean_email}")


if __name__ == "__main__":
    email_arg = sys.argv[1] if len(sys.argv) > 1 else os.getenv("ADMIN_SEED_EMAIL", "")
    pw_arg = sys.argv[2] if len(sys.argv) > 2 else os.getenv("ADMIN_SEED_PASSWORD", "")
    if not email_arg or not pw_arg:
        raise SystemExit("Usage: python backend/scripts/create_admin.py <email> <password>")
    asyncio.run(create_admin(email_arg, pw_arg))
