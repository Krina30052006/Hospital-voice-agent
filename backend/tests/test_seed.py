import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from hospital_seed.seed_hospital import (  # noqa: E402
    DEFAULT_DATA_PATH,
    generate_slots_for_doctor,
    hash_dob,
    seed_database,
)


class _FakeCollection:
    def __init__(self, key_fields: tuple[str, ...]):
        self.key_fields = key_fields
        self.docs: dict[tuple, dict] = {}

    async def update_one(self, filt: dict, update: dict, upsert: bool = False):
        key = tuple(filt.get(k) for k in self.key_fields)
        if key in self.docs:
            if "$set" in update:
                self.docs[key].update(update["$set"])
        elif upsert:
            doc = dict(filt)
            if "$set" in update:
                doc.update(update["$set"])
            if "$setOnInsert" in update:
                doc.update(update["$setOnInsert"])
            self.docs[key] = doc


class _FakeDB:
    def __init__(self):
        self.hospital = _FakeCollection(("_id",))
        self.departments = _FakeCollection(("_id",))
        self.doctors = _FakeCollection(("_id",))
        self.services = _FakeCollection(("_id",))
        self.patients = _FakeCollection(("phone",))
        self.slots = _FakeCollection(("doctor_id", "start"))
        self.kb_chunks = _FakeCollection(("_id",))


@pytest.mark.asyncio
async def test_seed_idempotent_and_emergency_not_bookable():
    db = _FakeDB()
    fixed_now = datetime(2026, 12, 5, 8, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

    first = await seed_database(db, DEFAULT_DATA_PATH, now=fixed_now)
    second = await seed_database(db, DEFAULT_DATA_PATH, now=fixed_now)

    assert first == second
    assert len(db.departments.docs) == 4
    assert len(db.doctors.docs) == 3
    assert len(db.patients.docs) == 6
    assert len(db.kb_chunks.docs) == 12
    assert len(db.slots.docs) > 0

    emergency = db.departments.docs[("dept_emergency",)]
    assert emergency["bookable"] is False
    assert emergency["is_24x7"] is True

    for pat in db.patients.docs.values():
        assert "dob" not in pat
        assert "dob_hash" in pat
        assert len(pat["dob_hash"]) == 64


def test_hash_dob_deterministic():
    assert hash_dob("1990-01-01") == hash_dob("1990-01-01")
    assert hash_dob("1990-01-01") != "1990-01-01"
