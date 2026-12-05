import pytest

from app.services.accounts import (
    authenticate,
    create_session,
    get_user_from_token,
    hash_password,
    register_patient,
    revoke_session,
)


class _InMemoryCol:
    def __init__(self):
        self.docs = []

    async def find_one(self, query):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return dict(d)
        return None

    async def insert_one(self, doc):
        self.docs.append(dict(doc))

    async def update_one(self, query, update):
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                d.update(update.get("$set", {}))
                return


class _FakeDB:
    def __init__(self):
        self.users = _InMemoryCol()
        self.sessions = _InMemoryCol()
        self.audit_logs = _InMemoryCol()


@pytest.mark.asyncio
async def test_register_login_session_and_logout():
    db = _FakeDB()
    user = await register_patient(
        db,
        name="Asha Rao",
        email="Asha@Example.com",
        phone="+919876543210",
        dob="1990-05-12",
        password="StrongPassword!99",
    )
    assert user["email"] == "asha@example.com"
    assert user["role"] == "patient"

    authed = await authenticate(db, "asha@example.com", "StrongPassword!99", "patient")
    token, sess = await create_session(db, authed)
    loaded = await get_user_from_token(db, token)
    assert loaded is not None and loaded["email"] == "asha@example.com"

    await revoke_session(db, sess["jti"])
    assert await get_user_from_token(db, token) is None


@pytest.mark.asyncio
async def test_lockout_after_five_failures_and_role_isolation():
    db = _FakeDB()
    await db.users.insert_one(
        {
            "_id": "adm_1",
            "email": "admin@sunrise.local",
            "password_hash": hash_password("AdminSecret!99"),
            "role": "admin",
            "status": "active",
            "failed_login_count": 0,
            "locked_until": None,
        }
    )

    # Patient login on admin account fails
    with pytest.raises(ValueError, match="Invalid email or password"):
        await authenticate(db, "admin@sunrise.local", "AdminSecret!99", "patient")

    for _ in range(4):
        with pytest.raises(ValueError, match="Invalid email or password"):
            await authenticate(db, "admin@sunrise.local", "wrong-pass", "admin")

    # 6th attempt even with right password is locked
    with pytest.raises(ValueError, match="Invalid email or password"):
        await authenticate(db, "admin@sunrise.local", "AdminSecret!99", "admin")
