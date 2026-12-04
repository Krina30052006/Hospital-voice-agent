from fastapi.testclient import TestClient

from app.config import settings
from app.deps import get_database
from app.main import app
from tests.test_api import _FakeDB


def test_dashboard_endpoints():
    fake_db = _FakeDB()
    fake_db.call_logs.docs.append(
        {"_id": "call-1", "call_id": "call-1", "outcome": "booked", "resolved": True, "turns": []}
    )
    fake_db.audit_logs.docs.append(
        {"call_id": "call-1", "tool": "verify_patient", "input": {"phone": "98••••••01"}}
    )
    fake_db.escalations.docs.extend(
        [
            {"_id": "esc-1", "type": "handoff", "status": "new", "created_at": "2026-12-05T00:00:00+05:30"},
            {"_id": "emg-1", "type": "emergency", "status": "new", "created_at": "2026-12-05T00:01:00+05:30"},
        ]
    )

    app.dependency_overrides[get_database] = lambda: fake_db
    client = TestClient(app)
    headers = {"X-Dashboard-Password": settings.DASHBOARD_PASSWORD}

    assert client.get("/calls").status_code == 401
    calls = client.get("/calls", headers=headers)
    assert calls.status_code == 200
    assert calls.json()["data"]["total"] == 1

    detail = client.get("/calls/call-1", headers=headers)
    assert detail.status_code == 200

    audit = client.get("/calls/call-1/audit", headers=headers)
    assert audit.status_code == 200
    assert audit.json()["data"]["items"][0]["input"]["phone"] == "98••••••01"

    escs = client.get("/escalations", headers=headers)
    assert escs.status_code == 200
    assert escs.json()["data"]["items"][0]["type"] == "emergency"

    patched = client.patch("/escalations/esc-1", json={"status": "closed"}, headers=headers)
    assert patched.status_code == 200
    assert patched.json()["data"]["status"] == "closed"

    evals = client.get("/evals/runs/latest", headers=headers)
    assert evals.status_code == 200

    app.dependency_overrides.clear()
