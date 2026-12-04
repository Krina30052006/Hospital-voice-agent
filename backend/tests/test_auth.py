import logging
from typing import Any

import pytest

from app.services.auth import (
    InvalidTokenError,
    _attempts_by_call,
    create_patient,
    hash_dob,
    issue_session_token,
    mask_phone,
    validate_session_token,
    verify_patient,
)


class _FakeCollection:
    def __init__(self, docs: list[dict[str, Any]] | None = None):
        self.docs = list(docs or [])

    async def find_one(self, query: dict[str, Any]):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return d
        return None

    async def insert_one(self, doc: dict[str, Any]):
        self.docs.append(doc)


class _FakeDB:
    def __init__(self):
        self.patients = _FakeCollection(
            [
                {
                    "_id": "pat_001",
                    "name": "Aarav Sharma",
                    "phone": "9820100001",
                    "dob_hash": hash_dob("1988-04-12"),
                }
            ]
        )
        self.audit_logs = _FakeCollection()


@pytest.mark.asyncio
async def test_verify_success_and_token_validation(caplog):
    _attempts_by_call.clear()
    db = _FakeDB()
    with caplog.at_level(logging.INFO):
        res = await verify_patient(db, "9820100001", "1988-04-12", call_id="call-1")

    assert res.verified is True
    assert res.patient_id == "pat_001"
    assert res.session_token is not None
    assert validate_session_token(res.session_token) == "pat_001"
    assert len(db.audit_logs.docs) == 1
    assert "9820100001" not in caplog.text
    assert "1988-04-12" not in caplog.text
    assert mask_phone("9820100001") in caplog.text


@pytest.mark.asyncio
async def test_verify_lockout_after_three_attempts():
    _attempts_by_call.clear()
    db = _FakeDB()
    for i in range(2):
        r = await verify_patient(db, "9820100001", "1999-01-01", call_id="call-lock")
        assert r.verified is False
        assert r.error_code == "VERIFICATION_FAILED"

    r3 = await verify_patient(db, "9820100001", "1999-01-01", call_id="call-lock")
    assert r3.verified is False
    assert r3.error_code == "LOCKED_OUT"

    # Even with correct DOB after lockout, still locked out
    r4 = await verify_patient(db, "9820100001", "1988-04-12", call_id="call-lock")
    assert r4.verified is False
    assert r4.error_code == "LOCKED_OUT"


def test_expired_token_and_ownership():
    expired = issue_session_token("pat_001", ttl_seconds=-10)
    with pytest.raises(InvalidTokenError):
        validate_session_token(expired)

    tok_a = issue_session_token("pat_A")
    assert validate_session_token(tok_a) == "pat_A"
    assert validate_session_token(tok_a) != "pat_B"


@pytest.mark.asyncio
async def test_create_patient_hashes_dob():
    db = _FakeDB()
    created = await create_patient(db, "New Caller", "9820199999", "1991-05-20", call_id="c2")
    assert created["phone"] == "98••••••99"
    stored = await db.patients.find_one({"phone": "9820199999"})
    assert stored is not None
    assert "dob" not in stored
    assert stored["dob_hash"] == hash_dob("1991-05-20")
