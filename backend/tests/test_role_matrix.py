from fastapi.testclient import TestClient

from app.deps import get_database, require_user
from app.main import app


class _DummyCol:
    async def find_one(self, *a, **kw):
        return None

    def find(self, *a, **kw):
        class _Cur:
            async def to_list(self, length=50):
                return []
        return _Cur()


class _DummyDB:
    appointments = _DummyCol()
    patients = _DummyCol()
    call_logs = _DummyCol()
    users = _DummyCol()
    audit_logs = _DummyCol()


def _override_db():
    return _DummyDB()


def test_role_matrix_logged_out_patient_admin():
    app.dependency_overrides[get_database] = _override_db
    client = TestClient(app)

    # Public
    assert client.get("/public/info").status_code == 200

    # Logged out
    assert client.get("/me/profile").status_code == 401
    assert client.get("/admin/appointments").status_code == 401

    # Patient
    app.dependency_overrides[require_user] = lambda: {"_id": "u1", "role": "patient", "patient_id": "p1", "name": "Asha", "email": "a@b.com"}
    assert client.get("/me/profile").status_code == 200
    assert client.get("/admin/appointments").status_code == 403

    # Admin
    app.dependency_overrides[require_user] = lambda: {"_id": "a1", "role": "admin", "patient_id": None, "name": "Admin", "email": "adm@b.com"}
    assert client.get("/admin/appointments").status_code == 200
    assert client.get("/me/profile").status_code == 403

    app.dependency_overrides.clear()
