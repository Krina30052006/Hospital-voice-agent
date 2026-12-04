import re
from typing import Any

import pytest

from app.services.availability import (
    EmergencyNotBookableError,
    check_availability,
    find_nearest_alternatives,
)
from app.services.catalog import list_departments, list_doctors


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = list(docs)

    def sort(self, field: str, direction: int = 1):
        self._docs.sort(key=lambda d: d[field], reverse=(direction < 0))
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: int = 100):
        return self._docs[:length]


class _FakeCollection:
    def __init__(self, docs: list[dict[str, Any]]):
        self.docs = docs

    async def find_one(self, query: dict[str, Any]):
        for d in self.docs:
            if _matches(d, query):
                return d
        return None

    def find(self, query: dict[str, Any]):
        return _FakeCursor([d for d in self.docs if _matches(d, query)])


def _matches(doc: dict[str, Any], query: dict[str, Any]) -> bool:
    for k, v in query.items():
        if isinstance(v, dict):
            if "$regex" in v and not re.match(v["$regex"], str(doc.get(k, ""))):
                return False
            if "$ne" in v and doc.get(k) == v["$ne"]:
                return False
        elif doc.get(k) != v:
            return False
    return True


class _FakeDB:
    def __init__(self):
        self.departments = _FakeCollection(
            [
                {"_id": "dept_cardiology", "name": "Cardiology", "aliases": [], "bookable": True, "is_24x7": False},
                {"_id": "dept_emergency", "name": "Emergency", "aliases": [], "bookable": False, "is_24x7": True},
            ]
        )
        self.doctors = _FakeCollection(
            [
                {"_id": "doc_sneha", "name": "Dr. Sneha", "department_id": "dept_cardiology", "specialization": "Cardiology", "slot_minutes": 30},
            ]
        )
        self.slots = _FakeCollection(
            [
                {"_id": "s4", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-07T11:00:00+05:30", "end": "2026-12-07T11:30:00+05:30", "status": "available"},
                {"_id": "s1", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T10:00:00+05:30", "end": "2026-12-06T10:30:00+05:30", "status": "available"},
                {"_id": "s2", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T10:30:00+05:30", "end": "2026-12-06T11:00:00+05:30", "status": "booked"},
                {"_id": "s3", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T11:00:00+05:30", "end": "2026-12-06T11:30:00+05:30", "status": "available"},
                {"_id": "s5", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-08T10:00:00+05:30", "end": "2026-12-08T10:30:00+05:30", "status": "available"},
            ]
        )


@pytest.mark.asyncio
async def test_catalog_and_availability_ordering_and_limit():
    db = _FakeDB()
    depts = await list_departments(db)
    assert len(depts) == 2
    docs = await list_doctors(db, "dept_cardiology")
    assert len(docs) == 1

    slots = await check_availability(db, "dept_cardiology")
    assert [s.id for s in slots] == ["s1", "s3", "s4"]


@pytest.mark.asyncio
async def test_availability_date_filter():
    db = _FakeDB()
    slots = await check_availability(db, "dept_cardiology", date="2026-12-06")
    assert [s.id for s in slots] == ["s1", "s3"]


@pytest.mark.asyncio
async def test_emergency_never_bookable():
    db = _FakeDB()
    with pytest.raises(EmergencyNotBookableError):
        await check_availability(db, "dept_emergency")


@pytest.mark.asyncio
async def test_nearest_alternatives_excludes_taken_slot():
    db = _FakeDB()
    alts = await find_nearest_alternatives(db, "s2", limit=2)
    assert "s2" not in [a.id for a in alts]
    assert [a.id for a in alts] == ["s1", "s3"]
