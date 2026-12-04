from typing import Any

import pytest

from app.services.audit import log_audit
from app.services.calls import compute_metrics, finalize_call, ingest_event, percentile
from app.services.emergency import log_emergency
from app.services.handoff import request_transfer
from app.services.messaging import send_sms


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = docs

    async def to_list(self, length: int = 1000):
        return self._docs[:length]


class _FakeCollection:
    def __init__(self):
        self.docs: list[dict[str, Any]] = []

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


class _FakeDB:
    def __init__(self):
        self.escalations = _FakeCollection()
        self.audit_logs = _FakeCollection()
        self.call_logs = _FakeCollection()


@pytest.mark.asyncio
async def test_handoff_unavailable_saves_escalation_and_emergency():
    db = _FakeDB()
    res = await request_transfer(
        db,
        call_id="c1",
        department="Cardiology",
        summary="Caller needs billing help",
        callback_number="9820100001",
        simulate_unavailable=True,
    )
    assert res.status == "unavailable"
    assert res.escalation_id is not None
    assert len(db.escalations.docs) == 1
    assert db.escalations.docs[0]["priority"] == "normal"

    emg = await log_emergency(db, "c2", "I have chest pain")
    assert emg["priority"] == "high"
    assert len(db.escalations.docs) == 2

    sms = await send_sms(db, "pat_001", "Your appointment is confirmed", call_id="c1")
    assert sms["status"] == "sent_mock"


@pytest.mark.asyncio
async def test_audit_masks_phone_and_strips_dob():
    db = _FakeDB()
    await log_audit(
        db,
        call_id="c1",
        tool="verify_patient",
        raw_input={"phone": "9820100001", "dob": "1988-04-12"},
        result={"verified": True},
    )
    entry = db.audit_logs.docs[0]
    assert entry["input"]["phone"] == "98••••••01"
    assert "dob" not in entry["input"]


@pytest.mark.asyncio
async def test_cpr_and_percentiles():
    db = _FakeDB()
    await ingest_event(db, "c1", {"turn": 1, "turn_latency_ms": 800, "tokens_in": 1000, "tokens_cached": 500, "tokens_out": 50, "tts_chars": 100})
    await ingest_event(db, "c1", {"turn": 2, "turn_latency_ms": 1200, "tokens_in": 1000, "tokens_cached": 500, "tokens_out": 50, "tts_chars": 100})
    await finalize_call(db, "c1", outcome="booked", resolved=True, duration_minutes=1.0)

    await ingest_event(db, "c2", {"turn": 1, "turn_latency_ms": 1600, "tokens_in": 1000, "tokens_cached": 0, "tokens_out": 100, "tts_chars": 200})
    await finalize_call(db, "c2", outcome="handoff", resolved=False, duration_minutes=1.0)

    metrics = await compute_metrics(db)
    assert metrics["total_calls"] == 2
    assert metrics["resolved_calls"] == 1
    assert metrics["resolved_rate_with_emergency"] == 0.5
    assert metrics["cost_per_resolved_call_usd"] == metrics["total_cost_usd"]
    assert metrics["p50_latency_ms"] == 1200.0
    assert metrics["p95_latency_ms"] == pytest.approx(1560.0)
    assert percentile([100, 200, 300, 400], 50) == 250.0
