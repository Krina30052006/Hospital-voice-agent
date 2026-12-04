from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_PRICING_PATH = Path(__file__).resolve().parent.parent.parent.parent / "config" / "pricing.yaml"

DEFAULT_PRICING = {
    "stt_per_minute_usd": 0.0043,
    "llm_input_per_1m_usd": 0.15,
    "llm_cached_per_1m_usd": 0.0375,
    "llm_output_per_1m_usd": 0.60,
    "tts_per_1k_chars_usd": 0.015,
    "transport_per_minute_usd": 0.004,
    "allocated_infra_per_call_usd": 0.001,
}


def load_pricing(path: Path = DEFAULT_PRICING_PATH) -> dict[str, float]:
    pricing = dict(DEFAULT_PRICING)
    if not path.exists():
        return pricing
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        try:
            pricing[k.strip()] = float(v.strip())
        except ValueError:
            pass
    return pricing


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def compute_call_cost(
    turns: list[dict[str, Any]],
    duration_minutes: float = 1.0,
    pricing: dict[str, float] | None = None,
) -> float:
    rates = pricing or load_pricing()
    tokens_in = sum(int(t.get("tokens_in", 0)) for t in turns)
    tokens_cached = sum(int(t.get("tokens_cached", 0)) for t in turns)
    tokens_out = sum(int(t.get("tokens_out", 0)) for t in turns)
    tts_chars = sum(int(t.get("tts_chars", 0)) for t in turns)
    uncached_in = max(0, tokens_in - tokens_cached)

    cost = (
        duration_minutes * rates["stt_per_minute_usd"]
        + (uncached_in / 1_000_000) * rates["llm_input_per_1m_usd"]
        + (tokens_cached / 1_000_000) * rates["llm_cached_per_1m_usd"]
        + (tokens_out / 1_000_000) * rates["llm_output_per_1m_usd"]
        + (tts_chars / 1_000) * rates["tts_per_1k_chars_usd"]
        + duration_minutes * rates["transport_per_minute_usd"]
        + rates["allocated_infra_per_call_usd"]
    )
    return round(cost, 6)


async def ingest_event(db: Any, call_id: str, turn_record: dict[str, Any]) -> None:
    await db.call_logs.update_one(
        {"_id": call_id},
        {
            "$setOnInsert": {
                "_id": call_id,
                "call_id": call_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            "$push": {"turns": turn_record},
        },
        upsert=True,
    )


async def finalize_call(
    db: Any,
    call_id: str,
    outcome: str,
    resolved: bool,
    is_emergency: bool = False,
    duration_minutes: float = 1.0,
    pricing: dict[str, float] | None = None,
) -> dict[str, Any]:
    doc = await db.call_logs.find_one({"_id": call_id}) or {}
    turns = doc.get("turns", [])
    cost = compute_call_cost(turns, duration_minutes=duration_minutes, pricing=pricing)
    latencies = [float(t["turn_latency_ms"]) for t in turns if "turn_latency_ms" in t]

    update_fields = {
        "outcome": outcome,
        "resolved": resolved,
        "is_emergency": is_emergency,
        "duration_minutes": duration_minutes,
        "cost_usd": cost,
        "p50_latency_ms": round(percentile(latencies, 50), 2),
        "p95_latency_ms": round(percentile(latencies, 95), 2),
        "finalized_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.call_logs.update_one({"_id": call_id}, {"$set": update_fields}, upsert=True)
    return {"call_id": call_id, **update_fields}


async def compute_metrics(db: Any) -> dict[str, Any]:
    cursor = db.call_logs.find({})
    calls = await cursor.to_list(length=5000)

    total_calls = len(calls)
    all_latencies: list[float] = []
    total_cost = 0.0
    resolved_all = 0
    non_emergency_calls = 0
    resolved_non_emergency = 0

    for c in calls:
        total_cost += float(c.get("cost_usd", 0.0))
        if c.get("resolved"):
            resolved_all += 1
        if not c.get("is_emergency"):
            non_emergency_calls += 1
            if c.get("resolved"):
                resolved_non_emergency += 1
        for t in c.get("turns", []):
            if "turn_latency_ms" in t:
                all_latencies.append(float(t["turn_latency_ms"]))

    cpr = round(total_cost / resolved_all, 6) if resolved_all > 0 else 0.0
    return {
        "total_calls": total_calls,
        "resolved_calls": resolved_all,
        "resolved_rate_with_emergency": round(resolved_all / total_calls, 4) if total_calls else 0.0,
        "resolved_rate_without_emergency": (
            round(resolved_non_emergency / non_emergency_calls, 4) if non_emergency_calls else 0.0
        ),
        "total_cost_usd": round(total_cost, 6),
        "cost_per_resolved_call_usd": cpr,
        "p50_latency_ms": round(percentile(all_latencies, 50), 2),
        "p95_latency_ms": round(percentile(all_latencies, 95), 2),
    }
