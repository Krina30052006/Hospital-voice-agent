import json
from pathlib import Path
from typing import Any

import pytest

from app.services.kb import LocalHashEmbeddingProvider, search_kb

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "hospital_seed" / "hospital_data.json"


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = docs

    async def to_list(self, length: int = 100):
        return self._docs[:length]


class _FakeKBCollection:
    def __init__(self, docs: list[dict[str, Any]]):
        self.docs = docs

    def find(self, query: dict[str, Any]):
        return _FakeCursor(self.docs)

    def aggregate(self, pipeline: list[dict[str, Any]]):
        raise RuntimeError("No Atlas $vectorSearch in unit test")


class _FakeDB:
    def __init__(self):
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        embedder = LocalHashEmbeddingProvider()
        self.kb_chunks = _FakeKBCollection(
            [
                {
                    "_id": c["_id"],
                    "title": c["title"],
                    "text": c["text"],
                    "embedding": embedder.embed(f"{c['title']} {c['text']}"),
                }
                for c in data["kb_chunks"]
            ]
        )


@pytest.mark.asyncio
async def test_in_kb_questions():
    db = _FakeDB()
    in_kb = [
        ("What are the OPD timings?", "kb_opd_timings"),
        ("What is the consultation fee?", "kb_consultation_fees"),
        ("What are the visiting hours?", "kb_visiting_hours"),
        ("Where is visitor parking?", "kb_parking"),
        ("Do you accept cashless insurance?", "kb_insurance"),
        ("What is the cancellation policy?", "kb_cancellation_policy"),
        ("Tell me about General Medicine", "kb_dept_general_medicine"),
        ("Tell me about Cardiology", "kb_dept_cardiology"),
        ("Tell me about Dental", "kb_dept_dental"),
        ("Where is the hospital located?", "kb_location_address"),
    ]
    for q, expected_id in in_kb:
        res = await search_kb(db, q, k=3, score_threshold=0.15)
        assert res.no_answer is False, f"Expected answer for: {q}"
        assert res.chunks[0].id == expected_id


@pytest.mark.asyncio
async def test_out_of_kb_questions():
    db = _FakeDB()
    out_of_kb = [
        "Do you have a helipad for sale?",
        "What is the WiFi password in the cafeteria?",
        "Can I adopt a puppy here?",
        "Who won the cricket match yesterday?",
        "Do you sell scuba diving gear?",
        "What is the stock price of Apple?",
        "Can you book a flight to Delhi?",
        "Do you offer yoga teacher certification?",
        "What is the recipe for biryani?",
        "Can I rent a limousine from reception?",
    ]
    for q in out_of_kb:
        res = await search_kb(db, q, k=3, score_threshold=0.25)
        assert res.no_answer is True, f"Expected no_answer for: {q}"
        assert res.chunks == []


@pytest.mark.asyncio
async def test_threshold_is_configurable():
    db = _FakeDB()
    res = await search_kb(db, "OPD timings", k=3, score_threshold=0.99)
    assert res.no_answer is True
