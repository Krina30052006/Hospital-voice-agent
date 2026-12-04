from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient

from app.config import settings
from app.deps import get_database
from app.main import app
from app.services.auth import _attempts_by_call, hash_dob, issue_session_token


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
    def __init__(self, docs: list[dict[str, Any]] | None = None):
        self.docs = list(docs or [])

    async def find_one(self, query: dict[str, Any]):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return d
        return None

    def find(self, query: dict[str, Any]):
        return _FakeCursor([d for d in self.docs if all(d.get(k) == v for k, v in query.items())])

    async def insert_one(self, doc: dict[str, Any]):
        self.docs.append(doc)

    async def update_one(self, filt: dict[str, Any], update: dict[str, Any], upsert: bool = False):
        doc = await self.find_one(filt)
        if doc is None and upsert:
            doc = dict(filt)
            if "$setOnInsert" in update:
                doc.update(update["$setOnInsert"])
            self.docs.append(doc)
        if doc is not None:
            if "$set" in update:
                doc.update(update["$set"])
            if "$push" in update:
                for k, v in update["$push"].items():
                    doc.setdefault(k, []).append(v)
            return SimpleNamespace(modified_count=1)
        return SimpleNamespace(modified_count=0)

    def aggregate(self, pipeline: list[dict[str, Any]]):
        raise RuntimeError("No Atlas in test")


class _FakeDB:
    def __init__(self):
        self.departments = _FakeCollection(
            [{"_id": "dept_cardiology", "name": "Cardiology", "aliases": [], "bookable": True, "is_24x7": False}]
        )
        self.doctors = _FakeCollection(
            [{"_id": "doc_sneha", "name": "Dr. Sneha", "department_id": "dept_cardiology", "specialization": "Cardiology", "slot_minutes": 30}]
        )
        self.slots = _FakeCollection(
            [
                {"_id": "s1", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T10:00:00+05:30", "end": "2026-12-06T10:30:00+05:30", "status": "available"},
                {"_id": "s2", "doctor_id": "doc_sneha", "department_id": "dept_cardiology", "start": "2026-12-06T10:30:00+05:30", "end": "2026-12-06T11:00:00+05:30", "status": "available"},
            ]
        )
        self.patients = _FakeCollection(
            [{"_id": "pat_001", "name": "Aarav", "phone": "9820100001", "dob_hash": hash_dob("1988-04-12")}]
        )
        self.appointments = _FakeCollection()
        self.kb_chunks = _FakeCollection()
        self.escalations = _FakeCollection()
        self.audit_logs = _FakeCollection()
        self.call_logs = _FakeCollection()


def test_rest_api_endpoints_and_auth():
    _attempts_by_call.clear()
    fake_db = _FakeDB()
    app.dependency_overrides[get_database] = lambda: fake_db
    client = TestClient(app)
    agent_headers = {"X-Agent-Key": settings.AGENT_API_KEY, "X-Call-Id": "api-call-1"}

    # Missing agent key -> 401
    assert client.get("/departments").status_code == 401

    # Catalog & availability
    assert client.get("/departments", headers=agent_headers).status_code == 200
    assert client.get("/doctors?department_id=dept_cardiology", headers=agent_headers).status_code == 200
    assert client.get("/availability?department_id=dept_cardiology", headers=agent_headers).status_code == 200

    # Verify patient
    ver = client.post("/auth/verify", json={"phone": "9820100001", "dob": "1988-04-12"}, headers=agent_headers)
    assert ver.status_code == 200
    token = ver.json()["data"]["session_token"]
    pat_headers = {**agent_headers, "X-Session-Token": token}

    # Book appointment
    booked = client.post(
        "/appointments",
        json={"patient_id": "pat_001", "slot_id": "s1", "service_id": "svc_new", "idempotency_key": "k1"},
        headers=pat_headers,
    )
    assert booked.status_code == 200
    assert booked.json()["data"]["readback_verified"] is True
    appt_id = booked.json()["data"]["appointment"]["id"]

    # Ownership refusal: pat_002 token cannot cancel pat_001's appointment
    other_headers = {**agent_headers, "X-Session-Token": issue_session_token("pat_002")}
    refused = client.post(f"/appointments/{appt_id}/cancel", json={"confirmed": True}, headers=other_headers)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "NOT_OWNER"

    # Dashboard metrics auth
    assert client.get("/metrics/summary").status_code == 401
    metrics = client.get("/metrics/summary", headers={"X-Dashboard-Password": settings.DASHBOARD_PASSWORD})
    assert metrics.status_code == 200

    app.dependency_overrides.clear()
