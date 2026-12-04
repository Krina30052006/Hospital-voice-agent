import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from app.services.appointments import book, cancel, get_my_appointments, reschedule
from app.services.auth import issue_session_token


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = docs

    def sort(self, field: str, direction: int = 1):
        self._docs.sort(key=lambda d: d[field], reverse=(direction < 0))
        return self

    async def to_list(self, length: int = 100):
        return self._docs[:length]


class _FakeCollection:
    def __init__(self, docs: list[dict[str, Any]] | None = None, fail_insert: bool = False):
        self.docs = list(docs or [])
        self.fail_insert = fail_insert

    async def find_one(self, query: dict[str, Any]):
        for d in self.docs:
            if _matches(d, query):
                return d
        return None

    def find(self, query: dict[str, Any]):
        return _FakeCursor([d for d in self.docs if _matches(d, query)])

    async def insert_one(self, doc: dict[str, Any]):
        if self.fail_insert:
            raise RuntimeError("Simulated DB insert failure")
        self.docs.append(doc)

    async def update_one(self, filt: dict[str, Any], update: dict[str, Any]):
        for d in self.docs:
            if _matches(d, filt):
                if "$set" in update:
                    d.update(update["$set"])
                return SimpleNamespace(modified_count=1)
        return SimpleNamespace(modified_count=0)


def _matches(doc: dict[str, Any], query: dict[str, Any]) -> bool:
    for k, v in query.items():
        if isinstance(v, dict):
            if "$ne" in v and doc.get(k) == v["$ne"]:
                return False
        elif doc.get(k) != v:
            return False
    return True


class _FakeDB:
    def __init__(self, fail_insert: bool = False):
        self.departments = _FakeCollection(
            [{"_id": "dept_cardiology", "name": "Cardiology", "bookable": True}]
        )
        self.doctors = _FakeCollection(
            [{"_id": "doc_sneha", "name": "Dr. Sneha", "department_id": "dept_cardiology"}]
        )
        self.slots = _FakeCollection(
            [
                {"_id": "s1", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T10:00:00+05:30", "end": "2026-12-06T10:30:00+05:30", "status": "available"},
                {"_id": "s2", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T10:30:00+05:30", "end": "2026-12-06T11:00:00+05:30", "status": "available"},
            ]
        )
        self.appointments = _FakeCollection(fail_insert=fail_insert)
        self.audit_logs = _FakeCollection()


@pytest.mark.asyncio
async def test_concurrent_booking_only_one_succeeds():
    db = _FakeDB()
    tok_a = issue_session_token("pat_A")
    tok_b = issue_session_token("pat_B")

    r1, r2 = await asyncio.gather(
        book(db, "pat_A", "s1", "svc_new", "idem-1", tok_a),
        book(db, "pat_B", "s1", "svc_new", "idem-2", tok_b),
    )
    successes = [r for r in (r1, r2) if r.success]
    failures = [r for r in (r1, r2) if not r.success]
    assert len(successes) == 1
    assert successes[0].readback_verified is True
    assert len(failures) == 1
    assert failures[0].error_code == "SLOT_UNAVAILABLE"


@pytest.mark.asyncio
async def test_idempotent_booking():
    db = _FakeDB()
    tok = issue_session_token("pat_A")
    r1 = await book(db, "pat_A", "s1", "svc_new", "idem-same", tok)
    r2 = await book(db, "pat_A", "s1", "svc_new", "idem-same", tok)
    assert r1.success and r2.success
    assert r1.appointment["id"] == r2.appointment["id"]
    assert len(db.appointments.docs) == 1


@pytest.mark.asyncio
async def test_reschedule_and_cancel_and_ownership():
    db = _FakeDB()
    tok_a = issue_session_token("pat_A")
    tok_b = issue_session_token("pat_B")

    booked = await book(db, "pat_A", "s1", "svc_new", "idem-1", tok_a)
    appt_id = booked.appointment["id"]

    # Patient B cannot touch Patient A's appointment
    denied = await cancel(db, appt_id, True, tok_b)
    assert denied.success is False
    assert denied.error_code == "NOT_OWNER"

    # confirmed=False is refused
    unconfirmed = await reschedule(db, appt_id, "s2", False, "idem-r1", tok_a)
    assert unconfirmed.success is False
    assert unconfirmed.error_code == "NOT_CONFIRMED"

    # Reschedule frees s1 and claims s2
    resched = await reschedule(db, appt_id, "s2", True, "idem-r2", tok_a)
    assert resched.success is True
    assert resched.readback_verified is True
    assert (await db.slots.find_one({"_id": "s1"}))["status"] == "available"
    assert (await db.slots.find_one({"_id": "s2"}))["status"] == "booked"

    # View appointments (minimum disclosure)
    mine = await get_my_appointments(db, "pat_A", tok_a)
    assert mine.success is True
    assert len(mine.appointments) == 1
    assert set(mine.appointments[0].keys()) == {"id", "date", "time", "doctor", "department"}

    # Cancel frees s2
    cancelled = await cancel(db, appt_id, True, tok_a)
    assert cancelled.success is True
    assert (await db.slots.find_one({"_id": "s2"}))["status"] == "available"


@pytest.mark.asyncio
async def test_insert_failure_releases_slot():
    db = _FakeDB(fail_insert=True)
    tok = issue_session_token("pat_A")
    res = await book(db, "pat_A", "s1", "svc_new", "idem-fail", tok)
    assert res.success is False
    assert res.error_code == "INTERNAL_ERROR"
    assert (await db.slots.find_one({"_id": "s1"}))["status"] == "available"
