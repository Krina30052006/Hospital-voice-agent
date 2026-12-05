import hashlib
import pytest
from fastapi import HTTPException

from app.routes.me import get_my_call_detail
from app.services.accounts import register_patient


class _Col:
    def __init__(self, docs=None):
        self.docs = docs or []

    async def find_one(self, query):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return dict(d)
        return None

    async def insert_one(self, doc):
        self.docs.append(dict(doc))


class _FakeDB:
    def __init__(self):
        dob_hash = hashlib.sha256(b"sunrise:1990-05-12").hexdigest()
        self.patients = _Col([{"_id": "pat_existing", "name": "Asha", "phone": "+919876543210", "dob_hash": dob_hash}])
        self.users = _Col()
        self.call_logs = _Col([{"call_id": "call_b", "patient_id": "pat_b", "turns": []}])


@pytest.mark.asyncio
async def test_registration_links_existing_patient_and_blocks_wrong_dob():
    db = _FakeDB()
    with pytest.raises(ValueError, match="Registration failed"):
        await register_patient(db, "Asha", "a@b.com", "+919876543210", "1999-01-01", "StrongPassword!99")

    user = await register_patient(db, "Asha", "a@b.com", "+919876543210", "1990-05-12", "StrongPassword!99")
    assert user["patient_id"] == "pat_existing"

    # Second registration for same phone is refused
    with pytest.raises(ValueError, match="Registration failed"):
        await register_patient(db, "Asha2", "a2@b.com", "+919876543210", "1990-05-12", "StrongPassword!99")


@pytest.mark.asyncio
async def test_patient_a_cannot_read_patient_b_call():
    db = _FakeDB()
    user_a = {"_id": "usr_a", "role": "patient", "patient_id": "pat_a"}
    with pytest.raises(HTTPException) as exc:
        await get_my_call_detail("call_b", user=user_a, db=db)
    assert exc.value.status_code == 404
